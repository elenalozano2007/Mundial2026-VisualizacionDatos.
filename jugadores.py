import pandas as pd
import numpy as np
from pathlib import Path

# 1. CARGAR LOS DATOS
# La carpeta datasetsWC26 está junto al script, como en partidos.
carpeta = Path(__file__).resolve().parent / "datasetsWC26"

# Si los tres CSV están junto al script, usamos esa carpeta.
if not (carpeta / "2026squads_and_players.csv").exists():
    carpeta = Path(__file__).resolve().parent

# Guardamos los problemas detectados para no exportar datos sin revisar.
problemas = []
plantillas = pd.read_csv(
    carpeta / "2026squads_and_players.csv", sep=";", encoding="utf-8-sig"
)
estadisticas = pd.read_csv(
    carpeta / "2026player_stats.csv", sep=";", encoding="utf-8-sig"
)
selecciones = pd.read_csv(
    carpeta / "2026nationalteams.csv", sep=",", encoding="utf-8-sig"
)

# Exploración inicial, como en las prácticas.
for nombre, datos in [("PLANTILLAS", plantillas),
                      ("ESTADÍSTICAS", estadisticas),
                      ("SELECCIONES", selecciones)]:
    print("\n", nombre)
    print(datos.head())
    print("Dimensiones:", datos.shape)
    datos.info()
    print("Nulos:")
    print(datos.isna().sum())
    print("Filas duplicadas:", datos.duplicated().sum())

# 2. UNIR LOS DATASETS
# No usamos el nombre para unir: hay nombres repetidos o mal escritos.
plantillas = plantillas.drop_duplicates().copy()
estadisticas = estadisticas.drop_duplicates().copy()
for datos in [plantillas, estadisticas]:
    for columna in ["player_id", "team_id"]:
        datos[columna] = pd.to_numeric(datos[columna], errors="raise").astype("Int64")
    if datos[["player_id", "team_id"]].isna().any().any():
        problemas.append("Hay identificadores de jugador vacíos")
    if datos.duplicated(["player_id", "team_id"]).any():
        problemas.append("Hay identificadores de jugador repetidos: revisarlos")

# Solo necesitamos el identificador y el nombre de cada selección.
equipos = selecciones[["team_id", "team_name"]].dropna(subset=["team_id"])
equipos = equipos.drop_duplicates().copy()
equipos["team_id"] = pd.to_numeric(equipos["team_id"], errors="raise").astype("Int64")
if equipos.duplicated("team_id").any():
    problemas.append("Una selección tiene varios nombres: revisar antes de unir")

jugadores = plantillas.merge(
    estadisticas, on=["player_id", "team_id"], how="left",
    suffixes=("", "_stats"), validate="one_to_one", indicator=True
)
if (jugadores["_merge"] != "both").any():
    problemas.append("Hay jugadores sin registro de estadísticas")
jugadores = jugadores.merge(
    equipos, on="team_id", how="left", validate="many_to_one"
)
if jugadores["team_name"].isna().any():
    problemas.append("Hay jugadores sin selección")

# 3. SELECCIONAR Y RENOMBRAR LAS COLUMNAS
# Conservamos temporalmente los identificadores para revisar nombres repetidos.
columnas = {
    "player_name": "nombre_jugador",
    "team_name": "seleccion_nacional",
    "club_team": "club_jugador",
    "caps": "partidos_seleccion",
    "position": "posicion",
    "market_value_eur": "valor_mercado",
    "matches_played": "partidos_jugados",
    "minutes_played": "minutos_jugados",
    "goals": "goles",
    "assists": "asistencias",
    "shots": "tiros",
    "yellow_cards": "tarjetas_amarillas",
    "red_cards": "tarjetas_rojas",
    "saves": "paradas",
    "goals_conceded": "goles_concedidos",
    "average_rating": "calificacion_media",
}
jugadores = jugadores[["player_id", "team_id"] + list(columnas.keys())].copy()
jugadores = jugadores.rename(columns=columnas)

# 4. REVISAR LOS TIPOS, NULOS Y VALORES ANÓMALOS
columnas_enteras = [
    "partidos_seleccion", "partidos_jugados", "minutos_jugados", "goles",
    "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas",
    "paradas", "goles_concedidos"
]
columnas_numericas = columnas_enteras + ["valor_mercado", "calificacion_media"]
for columna in columnas_numericas:
    jugadores[columna] = pd.to_numeric(jugadores[columna], errors="raise")
    conocidos = jugadores[columna].dropna()
    if (conocidos < 0).any() or not np.isfinite(conocidos).all():
        problemas.append("Hay valores negativos o infinitos en " + columna)
    if columna in columnas_enteras:
        if (conocidos % 1 != 0).any():
            problemas.append("Hay recuentos con decimales en " + columna)
        # Int64 permite conservar nulos en las columnas de recuentos.
        jugadores[columna] = jugadores[columna].astype("Int64")
    else:
        jugadores[columna] = jugadores[columna].astype(float)

for columna in ["nombre_jugador", "seleccion_nacional", "club_jugador", "posicion"]:
    jugadores[columna] = jugadores[columna].astype("string").str.strip()
    if jugadores[columna].isna().any() or (jugadores[columna] == "").any():
        problemas.append("Hay textos vacíos en " + columna)

if not jugadores["posicion"].isin(["GK", "DEF", "MID", "FWD"]).all():
    problemas.append("Hay posiciones desconocidas")
if (jugadores["calificacion_media"] > 10).any():
    problemas.append("Hay calificaciones fuera de 0 a 10")

nulos_antes = jugadores[list(columnas.values())].isna().sum()
print("\nRESUMEN NUMÉRICO")
print(jugadores[columnas_numericas].describe())

# 5. TRATAR LOS NULOS EN ESTADÍSTICAS
columnas_rellenar = [
    "goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas"
]
sin_minutos = jugadores["minutos_jugados"] == 0
if jugadores.loc[sin_minutos, columnas_rellenar + ["paradas", "goles_concedidos"]].gt(0).any().any():
    problemas.append("Hay acciones positivas con cero minutos: revisar")

# Solo completamos con 0 las acciones de jugadores sin minutos.
for columna in columnas_rellenar:
    condicion = sin_minutos & jugadores[columna].isna()
    jugadores.loc[condicion, columna] = 0

# Los tiros desconocidos con minutos se conservan como nulos.
# Paradas y goles concedidos nulos en campo no aplican: no se rellenan.
# Las calificaciones 0 se conservan: están dentro del rango del enunciado.

# 6. IMPUTAR EL VALOR DE MERCADO CON LA MEDIA DE SU SELECCIÓN
media_por_seleccion = jugadores.groupby("team_id")["valor_mercado"].transform("mean")
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(media_por_seleccion)

# 7. REGRESIÓN PARA JUGADORES DE CAMPO
variables_campo = ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas"]
campo = jugadores[jugadores["posicion"] != "GK"].copy()
print("\nCORRELACIONES DE CAMPO")
print(campo[variables_campo + ["calificacion_media"]].corr()["calificacion_media"])

# Entrenamos solo con calificación y estadísticas conocidas.
train_campo = campo.dropna(subset=variables_campo + ["calificacion_media"])
pendientes_campo = campo[campo["calificacion_media"].isna()]
pendientes_campo = pendientes_campo.dropna(subset=variables_campo)
X_campo = train_campo[variables_campo].to_numpy(dtype=float)
y_campo = train_campo["calificacion_media"].to_numpy(dtype=float)

# La columna de unos permite calcular el término independiente.
X_campo = np.column_stack((np.ones(len(X_campo)), X_campo))
if len(train_campo) < X_campo.shape[1]:
    problemas.append("Faltan datos para ajustar la regresión de campo")
coef_campo = np.linalg.lstsq(X_campo, y_campo, rcond=None)[0]

X_pred_campo = pendientes_campo[variables_campo].to_numpy(dtype=float)
X_pred_campo = np.column_stack((np.ones(len(X_pred_campo)), X_pred_campo))
pred_campo = X_pred_campo @ coef_campo

# Guardamos solo predicciones finitas dentro del rango 0-10.
validas_campo = np.isfinite(pred_campo) & (pred_campo >= 0) & (pred_campo <= 10)
jugadores.loc[pendientes_campo.index[validas_campo], "calificacion_media"] = pred_campo[validas_campo]
print("Calificaciones imputadas en campo:", validas_campo.sum())
print("Predicciones rechazadas en campo:", (~validas_campo).sum())

# 8. REGRESIÓN PARA PORTEROS
# Rojas no se incluye: es constante en los porteros de estos CSV.
variables_porteros = ["paradas", "goles_concedidos", "tarjetas_amarillas"]
porteros = jugadores[jugadores["posicion"] == "GK"].copy()
print("\nCORRELACIONES DE PORTEROS")
print(porteros[variables_porteros + ["calificacion_media"]].corr()["calificacion_media"])

train_porteros = porteros.dropna(subset=variables_porteros + ["calificacion_media"])
pendientes_porteros = porteros[porteros["calificacion_media"].isna()]
pendientes_porteros = pendientes_porteros.dropna(subset=variables_porteros)
X_porteros = train_porteros[variables_porteros].to_numpy(dtype=float)
y_porteros = train_porteros["calificacion_media"].to_numpy(dtype=float)
X_porteros = np.column_stack((np.ones(len(X_porteros)), X_porteros))
if len(train_porteros) < X_porteros.shape[1]:
    problemas.append("Faltan datos para ajustar la regresión de porteros")
coef_porteros = np.linalg.lstsq(X_porteros, y_porteros, rcond=None)[0]

X_pred_porteros = pendientes_porteros[variables_porteros].to_numpy(dtype=float)
X_pred_porteros = np.column_stack((np.ones(len(X_pred_porteros)), X_pred_porteros))
pred_porteros = X_pred_porteros @ coef_porteros
validas_porteros = np.isfinite(pred_porteros) & (pred_porteros >= 0) & (pred_porteros <= 10)
jugadores.loc[pendientes_porteros.index[validas_porteros], "calificacion_media"] = pred_porteros[validas_porteros]
print("Calificaciones imputadas en porteros:", validas_porteros.sum())
print("Predicciones rechazadas en porteros:", (~validas_porteros).sum())

# 9. REVISAR LOS NOMBRES REPETIDOS Y LA SALIDA
# Un nombre repetido no implica que sea el mismo jugador.
nombres_repetidos = jugadores["nombre_jugador"].duplicated(keep=False)
print("\nNOMBRES REPETIDOS: SE CONSERVAN")
print(jugadores.loc[nombres_repetidos,
      ["player_id", "team_id", "nombre_jugador", "seleccion_nacional", "club_jugador"]])

jugadores["posicion"] = jugadores["posicion"].replace({
    "GK": "portero", "DEF": "defensa", "MID": "centrocampista", "FWD": "delantero"
})
# Retiramos los identificadores antes de exportar, como pide el enunciado.
jugadores = jugadores[list(columnas.values())]
jugadores = jugadores.set_index("nombre_jugador")
if len(jugadores) != len(plantillas) or jugadores.shape[1] != 15:
    problemas.append("Revisar el número de jugadores o las columnas finales")

print("\nNULOS ANTES Y DESPUÉS")
print(pd.DataFrame({
    "antes": nulos_antes.drop("nombre_jugador"),
    "después": jugadores.isna().sum()
}))
print("\nTIPOS FINALES")
print(jugadores.dtypes)

# 10. COMPROBACIÓN FINAL Y EXPORTACIÓN
# Los nulos de tiros y estadísticas no aplicables se mantienen justificados.
if jugadores["valor_mercado"].isna().any():
    problemas.append("Quedan valores de mercado sin imputar")
if jugadores["calificacion_media"].isna().any():
    problemas.append("Quedan calificaciones sin imputar")

print("\nTAMAÑO FINAL:", jugadores.shape)
print("Calificaciones cero conservadas:", (jugadores["calificacion_media"] == 0).sum())
print("Tiros desconocidos con minutos:",
      (jugadores["tiros"].isna() & (jugadores["minutos_jugados"] > 0)).sum())

# Exportamos junto al script, sin depender de la carpeta del editor.
ruta_excel = Path(__file__).resolve().parent / "jugadoresWC2026.xlsx"
if len(problemas) == 0:
    jugadores.to_excel(ruta_excel, sheet_name="Jugadores", index=True)
    print("\nExcel generado en:")
    print(ruta_excel)
else:
    print("\nNO SE HA GENERADO UN NUEVO EXCEL. REVISAR:")
    for problema in problemas:
        print(problema)

# Decisiones que no requieren inventar datos:
# - Mc y Ali Ahmed se conservan: los identificadores distinguen a los jugadores.
# - Los 107 tiros desconocidos con minutos no se sustituyen por 0.
# - Las 18 calificaciones 0 se conservan porque el rango permitido es 0-10.
# - El mercado mantiene la escala original: no se multiplica por un millón.
