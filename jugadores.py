import pandas as pd

# Cargar los datasets originales
plantillas = pd.read_csv(
    "2026squads_and_players.csv",
    sep =";",
    encoding="utf-8-sig"
)

estadisticas = pd.read_csv(
    "2026player_stats.csv",
    sep = ";",
    encoding="utf-8-sig"
)

selecciones = pd.read_csv(
    "2026nationalteams.csv",
    sep = ",",
    encoding="utf-8-sig"
)

# Ver las primeras filas y columnas
print("PLANTILLAS")
print(plantillas.head())
print(plantillas.columns.tolist())

print("\nESTADÍSTICAS")
print(estadisticas.head())
print(estadisticas.columns.tolist())

print("\nSELECCIONES")
print(selecciones.head())
print(selecciones.columns.tolist())

# Unir las plantillas con las estadísticas
jugadores = pd.merge(
    plantillas,
    estadisticas,
    on = ["player_id","team_id"],
    how ="left",
    suffixes = ("","_stats")
)

# Añadir el nombre de la seleccion nacional
jugadores = pd.merge(
    jugadores,
    selecciones[["team_id","team_name"]].drop_duplicates(
        subset = "team_id"
    ),
    on = "team_id",
    how = "left" # para conservar todos los jugadores
)

print("\nCOMPROBACIÓN DE LA UNIÓN")

print("Jugadores originales:", len(plantillas))
print("Jugadores después de unir:", len(jugadores))

print(
    "Jugadores sin selección:",
    jugadores["team_name"].isna().sum()
)

print(
    "Jugadores sin estadísticas:",
    jugadores["matches_played"].isna().sum()
)

# Comprobar el resultado
print("\nDATAFRAME JUGADORES: ")
print(jugadores.head())

print("\nDIMENSIONES: ")
print(jugadores.shape)

print("\nCOLUMNAS: ")
print(jugadores.columns.tolist())

# Seleccionar las columnas necesarias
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
    "average_rating": "calificacion_media"
}

# Conservar únicamente las columnas necesarias
jugadores = jugadores[list(columnas.keys())]

# Cambiar los nombres al español
jugadores = jugadores.rename(columns=columnas)

# Establecer el nombre del jugador como índice
jugadores = jugadores.set_index("nombre_jugador")

# Comprobar el resultado
print("\nDATAFRAME FINAL (ANTES DE LIMPIEZA):")
print(jugadores.head())

print("\nDIMENSIONES:")
print(jugadores.shape)

print("\nVALORES NULOS:")
print(jugadores.isna().sum())