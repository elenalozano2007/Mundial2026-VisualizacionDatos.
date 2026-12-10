# BLOQUE 1 - EVENTOS DEL MUNDIAL 2026
# Limpieza de eventos y exportación del resultado a Excel.

import pandas as pd
from pathlib import Path

# Colocar datasetsWC26 junto a este script.
carpeta = Path(__file__).resolve().parent / "datasetsWC26"

ruta_excel = Path(__file__).resolve().parent / "eventosWC26.xlsx"

# 1. CARGAR Y EXPLORAR LOS DATOS
registro = pd.read_csv(carpeta / "2026match_register.csv", sep=';')
# Estos dos CSV están en Proyecto, junto al script, como en jugadores.py.
carpeta_proyecto = Path(__file__).resolve().parent
plantilla = pd.read_csv(carpeta_proyecto / "2026squads_and_players.csv", sep=';')
selecciones = pd.read_csv(carpeta_proyecto / "2026nationalteams.csv")
partidos_original = pd.read_csv(carpeta / "matches_mundial2026.csv", sep=';')

print('EXPLORACION DEL REGISTRO DE EVENTOS')
print(registro.head())
registro.info()
print(registro.describe())
print(registro.isna().sum())
print(registro['event_type'].value_counts())
print('Filas originales:', len(registro))

# 2. LIMPIEZA DE IDENTIFICADORES Y EVENTOS INCOMPLETOS
# Las filas sin identificador de partido, equipo, jugador o tipo de evento
# no se pueden relacionar de forma fiable. NO se quitan los minutos nulos.
registro = registro.dropna(subset=['event_id', 'match_id',
                                   'event_type', 'team_id', 'player_id']).copy()
registro = registro[(registro['event_id'] > 0) &
                    (registro['match_id'] > 0) &
                    (registro['team_id'] > 0) &
                    (registro['player_id'] > 0)].copy()

# No elegimos una copia antes de revisar minutos y relaciones.
# Por ejemplo, el evento 41 tiene una copia con minuto 301 y otra sin minuto:
# se debe excluir 301 y conservar el nulo para intentar interpolarlo.
registro = registro.drop_duplicates().copy()

# 3. CAMBIAR LOS TIPOS DE EVENTO AL ESPAÑOL
tipos = {
    'Goal': 'gol',
    'Assist': 'asistencia',
    'Yellow Card': 'tarjeta amarilla',
    'Red Card': 'tarjeta roja',
    'Penalty Shootout Goal': 'penalti marcado',
    'Penalty Shootout Miss': 'penalti fallado',
    'VAR Review': 'revision VAR',
    'Review VAR': 'revision VAR'
}
registro['tipo_evento'] = registro['event_type'].map(tipos)
registro = registro.dropna(subset=['tipo_evento']).copy()

# 4. RELACIONES CON PARTIDOS, JUGADORES Y SELECCIONES
# Se eliminan duplicados de las tablas auxiliares antes de hacer merge.
partidos_original = partidos_original.drop_duplicates().copy()
plantilla = plantilla.drop_duplicates().copy()
selecciones = selecciones[['team_id', 'team_name']].dropna(subset=['team_id'])
selecciones = selecciones.drop_duplicates().copy()

registro = registro.merge(
    partidos_original[['match_id', 'home_team_id', 'away_team_id', 'result_type']],
    on='match_id', how='left', validate='many_to_one')
registro = registro.merge(
    plantilla[['player_id', 'player_name', 'team_id']].rename(
        columns={'team_id': 'equipo_jugador'}),
    on='player_id', how='left', validate='many_to_one')
registro = registro.merge(
    selecciones[['team_id', 'team_name']],
    on='team_id', how='left', validate='many_to_one')

# El jugador debe pertenecer a la seleccion indicada, y esa seleccion
# tiene que ser una de las dos que disputan el partido.
registro = registro[(registro['team_id'] == registro['equipo_jugador']) &
                    ((registro['team_id'] == registro['home_team_id']) |
                     (registro['team_id'] == registro['away_team_id']))].copy()
registro = registro.dropna(subset=['player_name', 'team_name', 'result_type'])

# 5. DESCARTAR MINUTOS IMPOSIBLES, PERO CONSERVAR LOS NULOS
# Los eventos normales van de 0 a 120. El 121 identifica una tanda
# de penaltis, nunca un minuto corriente de juego.
registro['es_tanda'] = ((registro['event_type'] == 'Penalty Shootout Goal') |
                        (registro['event_type'] == 'Penalty Shootout Miss'))
minuto_juego = ((registro['minute'] >= 0) & (registro['minute'] <= 120))
minuto_tanda = ((registro['minute'] == 121) &
                (registro['result_type'] == 'Penalties'))
# Una tanda solo es coherente si el partido termina en Penalties,
# incluso cuando su minuto falta.
registro = registro[
    ((~registro['es_tanda']) & (registro['minute'].isna() | minuto_juego))
    | (registro['es_tanda'] & (registro['result_type'] == 'Penalties')
       & (registro['minute'].isna() | minuto_tanda))
].copy()

# Las copias imposibles ya se han excluido: ahora revisamos los duplicados.
registro = registro.drop_duplicates().copy()
conflictos = registro[registro.duplicated('event_id', keep=False)]
print('Identificadores con copias distintas pendientes de revisar:')
print(conflictos[['event_id', 'match_id', 'minute', 'event_type']])

# 6. IMPUTACION POR INTERPOLACION DENTRO DEL MISMO PARTIDO
# Se ordenan los registros por partido y por event_id (orden de registro).
# Se separan tandas de penaltis y eventos normales para no mezclar sus minutos.
# Solo interpolamos si hay un minuto anterior y otro posterior conocidos.
# No usamos bfill/ffill: copiar un vecino no es interpolar entre dos eventos.
registro = registro.sort_values(['match_id', 'event_id'])
print('Minutos nulos antes de imputar:', registro['minute'].isna().sum())
# Recorremos cada partido, separando el juego de la tanda.
for (partido, tanda), grupo in registro.groupby(['match_id', 'es_tanda']):
    minutos = grupo['minute'].interpolate(method='linear', limit_area='inside')
    registro.loc[grupo.index, 'minute'] = minutos
# En los extremos o en un grupo sin minutos conocidos no hay dos vecinos.
# Se informa de lo que no puede imputarse sin inventar valores.
print('Minutos que no se pueden interpolar:', registro['minute'].isna().sum())
print('Eventos conservados sin dos vecinos conocidos:')
print(registro.loc[registro['minute'].isna(),
      ['event_id', 'match_id', 'event_type', 'minute']].to_string(index=False))

# 7. CREAR EL DATAFRAME FINAL CON LAS CINCO COLUMNAS EXIGIDAS
registro = registro.rename(columns={
    'minute': 'minuto_evento',
    'match_id': 'index_partido',
    'player_name': 'nombre_jugador',
    'team_name': 'seleccion_evento'
})
eventos = registro[['minuto_evento', 'index_partido', 'nombre_jugador',
                    'tipo_evento', 'seleccion_evento']].copy()

# Los partidos se identifican mediante numeros enteros.
eventos['index_partido'] = eventos['index_partido'].astype('int64')
# Índice consecutivo: 1, 2, 3...
eventos = eventos.reset_index(drop=True)
eventos.index = eventos.index + 1
eventos.index.name = 'index_evento'

print('\nDATAFRAME FINAL eventos')
print(eventos.head())
eventos.info()
print(eventos.isna().sum())
print('Eventos conservados:', len(eventos))

# 8. EXPORTAR A EXCEL
# index=True conserva index_evento como primera columna del Excel.
# Los nulos que no se pueden interpolar se conservan, como exige el enunciado.
# Las copias contradictorias necesitan revisión antes de exportar.
if conflictos.empty:
    eventos.to_excel(ruta_excel, index=True, sheet_name='eventos')
    print('Excel guardado en:', ruta_excel)
else:
    print('No se exporta: revisar las copias contradictorias mostradas arriba')
# Si aparece ImportError por openpyxl, instalarlo en el interprete seleccionado.
