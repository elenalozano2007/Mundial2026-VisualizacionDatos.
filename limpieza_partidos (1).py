import pandas as pd
from pathlib import Path
import re

# Carpeta de datos situada junto a este script.
carpeta = Path(__file__).resolve().parent / "datasetsWC26"

# Carga de los CSV: algunos usan punto y coma y otros usan coma.
partidos_original = pd.read_csv(carpeta / "matches_mundial2026.csv", sep=";")

selecciones = pd.read_csv(carpeta / "2026nationalteams.csv", sep=",")

rondas = pd.read_csv(carpeta / "tournament_stages.csv", sep=",")

estadios = pd.read_csv(carpeta / "worldcup_venues.csv", sep=";")

arbitros = pd.read_csv(carpeta / "index_referees.csv", sep=";")

# Primera exploración de los datos de partidos.
print("PRIMERAS CINCO FILAS:")
print(partidos_original.head())

print("\nNÚMERO DE FILAS Y COLUMNAS:")
print(partidos_original.shape)

print("\nCOLUMNAS Y TIPOS DE DATOS:")
partidos_original.info()

print("\nVALORES NULOS POR COLUMNA:")
print(partidos_original.isna().sum())

print("\nFILAS DUPLICADAS:")
print(partidos_original.duplicated().sum())

print("\nPARTIDOS CON IDENTIFICADOR REPETIDO:")
print(
    partidos_original[
        partidos_original.duplicated(subset="match_id", keep=False)
    ].to_string(index=False)
)

print("\nFECHAS DE LOS PARTIDOS:")
print(partidos_original["date"].unique())

print("\nTIPOS DE RESULTADO:")
print(partidos_original["result_type"].value_counts(dropna=False))

# Revisamos también las tablas que utilizaremos para unir la información.
for nombre, tabla, identificador in [
    ("Selecciones", selecciones, "team_id"),
    ("Rondas", rondas, "stage_id"),
    ("Estadios", estadios, "venue_id"),
    ("Árbitros", arbitros, "referee_id"),
]:
    print(f"\n--- {nombre} ---")
    print("Tamaño:", tabla.shape)
    print("Identificadores duplicados:", tabla[identificador].duplicated().sum())
    print("Valores nulos:")
    print(tabla.isna().sum())

# Apartado 4: eliminamos copias exactas sin perder información.
partidos_limpios = partidos_original.drop_duplicates().copy()

print("\nTamaño después de eliminar duplicados:")
print(partidos_limpios.shape)

# Apartados 3 y 4: seleccionamos la información necesaria.
selecciones_limpias = selecciones[["team_id", "team_name"]].copy()

print("\nSELECCIONES SIN IDENTIFICADOR:")
print(selecciones_limpias[selecciones_limpias["team_id"].isna()].to_string(index=False))

print("\nSELECCIONES CON IDENTIFICADOR REPETIDO:")
print(
    selecciones_limpias[
        selecciones_limpias.duplicated(subset="team_id", keep=False)
        & selecciones_limpias["team_id"].notna()
    ].sort_values("team_id").to_string(index=False)
)

# Apartado 4: excluimos filas sin identificador porque no permiten
# relacionar la selección con los partidos.
selecciones_limpias = selecciones_limpias.dropna(subset=["team_id"])

# Las parejas identificador-nombre repetidas no aportan información.
selecciones_limpias = selecciones_limpias.drop_duplicates()

# Los identificadores son números enteros.
selecciones_limpias["team_id"] = selecciones_limpias["team_id"].astype(int)

# Apartado 3: relacionamos cada identificador con su selección.
nombres_selecciones = selecciones_limpias.set_index("team_id")["team_name"]

partidos_limpios["seleccion_local"] = (partidos_limpios["home_team_id"].map(nombres_selecciones))

partidos_limpios["seleccion_visitante"] = (
    partidos_limpios["away_team_id"].map(nombres_selecciones)
)

# Apartados 3 y 4: seleccionamos y limpiamos las rondas.
rondas_limpias = rondas[["stage_id", "stage_name"]].copy()

rondas_limpias["stage_name"] = rondas_limpias["stage_name"].str.strip()
rondas_limpias = rondas_limpias.drop_duplicates()

# Traducimos las etiquetas al español.
traduccion_rondas = {
    "Group Stage": "grupos",
    "Round of 32": "dieciseisavos",
    "Round of 16": "octavos",
    "Quarter-finals": "cuartos",
    "Semi-finals": "semifinal",
    "Third-place match": "tercer puesto",
    "Final": "final"
}

rondas_limpias["ronda"] = (rondas_limpias["stage_name"].map(traduccion_rondas))

# Añadimos la ronda correspondiente a cada partido.
nombres_rondas = rondas_limpias.set_index("stage_id")["ronda"]
partidos_limpios["ronda"] = partidos_limpios["stage_id"].map(nombres_rondas)

# Apartados 3 y 4: seleccionamos y limpiamos los datos de estadios.
estadios_limpios = estadios[["venue_id", "stadium_name", "city", "country"]].copy()

estadios_limpios["country"] = (estadios_limpios["country"].str.strip().str.upper())

estadios_limpios = estadios_limpios.drop_duplicates()

# Correspondencias entre identificadores y datos del estadio.
datos_estadios = estadios_limpios.set_index("venue_id")

partidos_limpios["estadio"] = (partidos_limpios["venue_id"].map(datos_estadios["stadium_name"]))

partidos_limpios["ciudad_partido"] = (partidos_limpios["venue_id"].map(datos_estadios["city"]))

partidos_limpios["pais_partido"] = (partidos_limpios["venue_id"].map(datos_estadios["country"]))

# Apartados 3 y 4: conservamos los datos necesarios
# y eliminamos parejas identificador-nombre repetidas.
arbitros_limpios = arbitros[["referee_id", "name"]].copy()
arbitros_limpios = arbitros_limpios.drop_duplicates()

nombres_arbitros = arbitros_limpios.set_index("referee_id")["name"]

partidos_limpios["arbitro_partido"] = (partidos_limpios["referee_id"].map(nombres_arbitros))

# Conservamos el partido cuyo árbitro no está identificado.
# No inventamos un nombre: dejamos constancia del dato faltante.
partidos_limpios["arbitro_partido"] = (partidos_limpios["arbitro_partido"].fillna("No disponible"))

# Apartado 3: creamos los marcadores con los nombres exigidos.
partidos_limpios["marcador_local"] = partidos_limpios["home_score"]
partidos_limpios["marcador_visitante"] = partidos_limpios["away_score"]

# Apartados 3 y 4: donde no hubo tanda, los penaltis valen 0.
sin_tanda = partidos_limpios["result_type"] != "Penalties"

partidos_limpios["penalty_local"] = (
    partidos_limpios["home_penalty_score"].mask(sin_tanda, 0).astype("Int64")
)

partidos_limpios["penalty_visitante"] = (
    partidos_limpios["away_penalty_score"].mask(sin_tanda, 0).astype("Int64")
)

# Apartado 3: indicamos si el partido tuvo prórroga.
equivalencias_prorroga = { "Regular": "NO", "AET": "SI", "Penalties": "SI" }

partidos_limpios["prorroga"] = (partidos_limpios["result_type"].map(equivalencias_prorroga))

# Apartado 6: identificamos fechas con formato numérico y barras.
patron_barras = r"\d{2}/\d{2}/\d{4}" # Reconoce dos dígitos, /, dos dígitos, / y cuatro dígitos (ej.: 11/06/2026)

# Apartado 6: convertimos las fechas con barras.
def convertir_fecha_barras(texto):
    for formato in ["%d/%m/%Y", "%m/%d/%Y"]:
        fecha = pd.to_datetime(texto, format=formato, errors="coerce")

        # Elegimos la interpretación compatible con el periodo del torneo.
        if pd.notna(fecha) and (
            pd.Timestamp("2026-06-11") <= fecha <= pd.Timestamp("2026-07-19")
        ):
            return fecha

    return pd.NaT

# Identificamos las filas cuyo texto coincide con el patrón.
con_barras = partidos_limpios["date"].str.fullmatch(patron_barras)

# Creamos una columna de fechas, inicialmente vacía.
partidos_limpios["fecha_partido"] = pd.Series(
    pd.NaT, index=partidos_limpios.index, dtype="datetime64[ns]"
)

# Convertimos únicamente las fechas con barras.
partidos_limpios.loc[con_barras, "fecha_partido"] = (
    partidos_limpios.loc[con_barras, "date"].apply(convertir_fecha_barras)
)

# Apartado 6: patrones numéricos y sus formatos de conversión.
formatos_numericos = [
    (r"\d{2}\.\d{2}\.\d{4}", "%d.%m.%Y"),
    (r"\d{2}-\d{2}-\d{4}", "%m-%d-%Y"),
    (r"\d{8}", "%Y%m%d")
]

for patron, formato in formatos_numericos:
    coinciden = partidos_limpios["date"].str.fullmatch(patron)

    partidos_limpios.loc[coinciden, "fecha_partido"] = pd.to_datetime(
        partidos_limpios.loc[coinciden, "date"],
        format=formato,
        errors="coerce"
    )

# Apartado 6: reconocemos fechas con hora en formato ISO.
patron_iso = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"  # Reconoce año-mes-día seguido de T, hora:minutos:segundos y Z (UTC).

con_hora = partidos_limpios["date"].str.fullmatch(patron_iso)

partidos_limpios.loc[con_hora, "fecha_partido"] = pd.to_datetime(
    partidos_limpios.loc[con_hora, "date"].str[:10],
    format="%Y-%m-%d",
    errors="coerce"
)

# Apartado 6: meses presentes en estos datos y su número.
meses = { "jun": 6, "june": 6, "jul": 7, "july": 7 }

def convertir_fecha_mes(texto):
    texto = texto.strip().lower()

    # Ejemplos: 12 June 2026 o 13-jun-26.
    coincidencia = re.fullmatch(r"(\d{1,2})[ -]([a-z]+)[ -](\d{4}|\d{2})", texto)

    if coincidencia:
        dia, mes, anio = coincidencia.groups()
    else:
        # Ejemplos: June 13, 2026 o Jun 14 2026.
        coincidencia = re.fullmatch(r"([a-z]+) (\d{1,2}),? (\d{4})", texto)

        if coincidencia:
            mes, dia, anio = coincidencia.groups()
        else:
            return pd.NaT

    if mes not in meses:
        return pd.NaT

    # En este dataset, el año abreviado 26 corresponde a 2026.
    if len(anio) == 2:
        anio = "20" + anio

    return pd.to_datetime(
        f"{anio}-{meses[mes]:02d}-{int(dia):02d}",
        format="%Y-%m-%d",
        errors="coerce"
    )

# Intentamos convertir únicamente las fechas que todavía faltan.
pendientes = partidos_limpios["fecha_partido"].isna()

partidos_limpios.loc[pendientes, "fecha_partido"] = (
    partidos_limpios.loc[pendientes, "date"].apply(convertir_fecha_mes)
)

# Apartado 6: convertimos fechas con meses escritos en español.
meses_espanol = {"junio": 6, "julio": 7}

def convertir_fecha_espanol(texto):
    coincidencia = re.fullmatch(r"(\d{1,2}) de (junio|julio) de (\d{4})", texto.strip().lower())

    if coincidencia:
        dia, mes, anio = coincidencia.groups()

        return pd.to_datetime(
            f"{anio}-{meses_espanol[mes]:02d}-{int(dia):02d}",
            format="%Y-%m-%d",
            errors="coerce"
        )

    return pd.NaT

pendientes = partidos_limpios["fecha_partido"].isna()

partidos_limpios.loc[pendientes, "fecha_partido"] = (
    partidos_limpios.loc[pendientes, "date"].apply(convertir_fecha_espanol)
)

print("\nFECHAS SIN CONVERTIR:")
print(partidos_limpios["fecha_partido"].isna().sum())

# Apartados 4 y 6: comprobamos el intervalo de las fechas.
fuera_del_torneo = ~partidos_limpios["fecha_partido"].between("2026-06-11", "2026-07-19")

print("\nPARTIDOS CON FECHAS FUERA DEL TORNEO:")
print(partidos_limpios.loc[fuera_del_torneo, ["match_id", "date", "fecha_partido"]])

# Apartado 4: un marcador no puede tener goles negativos.
marcador_negativo = (
    (partidos_limpios["marcador_local"] < 0)
    | (partidos_limpios["marcador_visitante"] < 0)
)

print("\nPARTIDOS CON MARCADORES NEGATIVOS:")
print(partidos_limpios.loc[marcador_negativo, ["match_id", "marcador_local", "marcador_visitante"]])

# Cada partido debe enfrentar a dos selecciones diferentes.
mismo_equipo = (partidos_limpios["home_team_id"] == partidos_limpios["away_team_id"])

print("\nPARTIDOS CON LA MISMA SELECCIÓN EN AMBOS LADOS:")
print(partidos_limpios.loc[mismo_equipo, ["match_id", "seleccion_local", "seleccion_visitante"]])

# Apartados 2 y 3: creamos el DataFrame con las columnas exigidas.
columnas_partidos = [
    "fecha_partido",
    "ronda",
    "estadio",
    "ciudad_partido",
    "pais_partido",
    "seleccion_local",
    "seleccion_visitante",
    "marcador_local",
    "marcador_visitante",
    "prorroga",
    "penalty_local",
    "penalty_visitante",
    "arbitro_partido"
]

# Conservamos el identificador original para mantener la relación con eventos.
partidos = partidos_limpios.set_index("match_id")[columnas_partidos].copy()
partidos.index.name = "index_partido"

print("\nTAMAÑO FINAL:")
print(partidos.shape)

print("\nVALORES NULOS EN EL RESULTADO:")
print(partidos.isna().sum())

print("\nÍNDICE ÚNICO:")
print(partidos.index.is_unique)

# Apartado 4: contrastamos las tandas anómalas con el registro de eventos.
# Solo contamos goles de tanda; los goles normales y los fallos no suman.
registro_tandas = pd.read_csv(carpeta / "2026match_register.csv", sep=";")
registro_tandas = registro_tandas.drop_duplicates()
goles_tanda = registro_tandas[
    registro_tandas["event_type"] == "Penalty Shootout Goal"
].groupby(["match_id", "team_id"]).size()

# En los partidos 75, 86 y 96, los goles registrados respaldan 3-4, 2-4 y 4-3.
# No dividimos todos los valores por diez: usamos el recuento de eventos.
for identificador in [75, 86, 96]:
    fila_original = partidos_limpios.loc[
        partidos_limpios["match_id"] == identificador
    ].iloc[0]
    for lado, columna in [("home", "penalty_local"), ("away", "penalty_visitante")]:
        equipo = fila_original[f"{lado}_team_id"]
        partidos.loc[identificador, columna] = goles_tanda.loc[identificador, equipo]

print("\nTANDAS CORREGIDAS SEGÚN LOS EVENTOS:")
print(partidos.loc[[75, 86, 96], ["penalty_local", "penalty_visitante"]])

# Partido 76: los eventos disponibles registran 2 goles por equipo.
# Falta el evento 599 en la secuencia, y el recuento empata la tanda.
# No podemos confirmar el resultado 2-3 ni reconstruir el evento ausente.
# Conservamos los valores originales 20-30 y documentamos la discrepancia.
# También falta el evento 588 del partido 75: los recuentos son evidencia
# de los goles presentes, no una garantía de integridad de todo el registro.
print("\nPARTIDO 76: RESULTADO DE TANDA SIN CONFIRMAR (ORIGINAL CONSERVADO):")
print(partidos.loc[[76], ["penalty_local", "penalty_visitante"]])

# Apartado 8: exportamos el DataFrame a Excel junto al script.
ruta_excel = Path(__file__).resolve().parent / "partidosWC26.xlsx"

with pd.ExcelWriter(ruta_excel, engine="openpyxl") as escritor:
    partidos.to_excel(escritor, sheet_name="Partidos", index=True)

    # La columna A contiene el índice y la B contiene fecha_partido.
    hoja = escritor.sheets["Partidos"]

    for fila in range(2, hoja.max_row + 1):
        hoja.cell(row=fila, column=2).number_format = "dd/mmmm/yy"

print("\nExcel generado en:")
print(ruta_excel)