import pandas as pd
import plotly.express as px
import streamlit as st
# ----------------------------------------
# EJERCICIO 4: Grafico de  dispersión que enfrente “Valor de Mercado” vs “Calificación Media”
# ----------------------------------------


# Cargar los datos del Bloque 1
jugadores = pd.read_excel("jugadoresWC26.xlsx")

# Titulo
st.title("Analisis 2 - Rendimiento de Jugadores")

st.subheader("Ejercicio 4: Valor de Mercado vs Calificacion media")

# Seleccionar jugadores con al menos 180 minutos
datos = jugadores[jugadores["minutos_jugados"] >= 180].copy()

# Filtro por seleccion
seleccion = st.selectbox(
    "selecciona una seleccion",
    ["Todas"] +
    sorted(datos["seleccion_nacional"].dropna().unique().tolist())
)

if seleccion != "Todas":
    datos = datos[datos["seleccion_nacional"] == seleccion]

# Filtro por posición
posicion = st.selectbox(
    "Selecciona una posición",
    ["Todas"] + sorted(datos["posicion"].dropna().unique().tolist())
)

if posicion != "Todas":
    datos = datos[datos["posicion"] == posicion]

# Filtro por partidos jugados
partidos = st.selectbox(
    "Selecciona el número de partidos jugados",
    ["Todos"] + sorted(datos["partidos_jugados"].dropna().unique().tolist())
)

if partidos != "Todos":
    datos = datos[datos["partidos_jugados"] == partidos]

# Grafico de dispersion
fig = px.scatter(
    datos,
    x="valor_mercado",
    y="calificacion_media",
    hover_data=["nombre_jugador","posicion","minutos_jugados"],
    title="Valor de Mercado vs Calificacion Media",
    labels={
        "valor_mercado":"Valor de mecado (escala original del Excel)",
        "calificacion_media": "Calificacion media"
    }
)

st.plotly_chart(fig, use_container_width=True)

# Correlacion entre ambas variables
correlacion = datos["valor_mercado"].corr(datos["calificacion_media"])

st.write("Correlación entre valor de mercado y calificación:", correlacion)

# ----------------------------------------
# EJERCICIO 5: RENDIMIENTO DE JUGADORES
# ----------------------------------------

st.subheader("Ejercicio 5: Top 15 de jugadores")

# Trabajamos con una copia del dataset original
datos5 = jugadores.copy()

# Evitar divisiones entre cero
datos5 = datos5[datos5["minutos_jugados"] > 0].copy()

# Calcular métricas por minuto
datos5["goles_minuto"] = (
    datos5["goles"] / datos5["minutos_jugados"]
)

datos5["asistencias_minuto"] = (
    datos5["asistencias"] / datos5["minutos_jugados"]
)

datos5["goles_asistencias_minuto"] = (
    (datos5["goles"] + datos5["asistencias"])
    / datos5["minutos_jugados"]
)

datos5["goles_concedidos_minuto"] = (
    datos5["goles_concedidos"].fillna(0)
    / datos5["minutos_jugados"]
)

datos5["amarillas_minuto"] = (
    datos5["tarjetas_amarillas"] / datos5["minutos_jugados"]
)

datos5["rojas_minuto"] = (
    datos5["tarjetas_rojas"] / datos5["minutos_jugados"]
)
# Métrica agregada de rendimiento
datos5["rendimiento"] = (
    4 * datos5["goles_minuto"]
    + 3 * datos5["asistencias_minuto"]
    + 2 * datos5["goles_asistencias_minuto"]
    - 2 * datos5["goles_concedidos_minuto"]
    - 0.5 * datos5["amarillas_minuto"]
    - 2 * datos5["rojas_minuto"]
)

# Ranking por valor de mercado
datos5["ranking_mercado"] = (
    datos5["valor_mercado"]
    .rank(ascending=False, method="min")
    .astype(int)
)
# Seleccionar la métrica
metricas = {
    "Rendimiento agregado": "rendimiento",
    "Goles/minuto": "goles_minuto",
    "Asistencias/minuto": "asistencias_minuto",
    "Goles + asistencias/minuto": "goles_asistencias_minuto",
    "Goles concedidos/minuto": "goles_concedidos_minuto",
    "Tarjetas amarillas/minuto": "amarillas_minuto",
    "Tarjetas rojas/minuto": "rojas_minuto"
}

metrica = st.selectbox(
    "Selecciona una métrica de rendimiento",
    list(metricas.keys())
)

# Filtro de minutos
minutos = st.slider(
    "Mínimo de minutos jugados",
    min_value=1,
    max_value=500,
    value=180
)

datos_filtrados = datos5[
    datos5["minutos_jugados"] >= minutos
].copy()

# Las variables son recuentos de eventos;
# para las métricas negativas mostramos los valores menores
ascendente = metrica in [
    "Goles concedidos/minuto",
    "Tarjetas amarillas/minuto",
    "Tarjetas rojas/minuto"
]

top15 = datos_filtrados.sort_values(
    metricas[metrica],
    ascending=ascendente
).head(15).copy()

# Etiqueta con nombre y puesto en mercado
top15["etiqueta"] = (
    top15["nombre_jugador"].astype(str)
    + " (#"
    + top15["ranking_mercado"].astype(str)
    + " mercado)"
)

fig5 = px.bar(
    top15,
    x=metricas[metrica],
    y="etiqueta",
    orientation="h",
    color="posicion",
    hover_data=[
        "seleccion_nacional",
        "valor_mercado",
        "minutos_jugados",
        "ranking_mercado"
    ],
    title="Top 15 - " + metrica,
    labels={
        metricas[metrica]: metrica,
        "etiqueta": "Jugador (puesto en mercado)",
        "posicion": "Posición"
    }
)

fig5.update_layout(
    yaxis={"categoryorder": "total ascending"}
)

st.plotly_chart(fig5, use_container_width=True)

# ----------------------------------------
# EJERCICIO 6: GRÁFICO DE BURBUJAS
# ----------------------------------------

st.subheader("Ejercicio 6: Minutos, calificación y valor de mercado")

# Trabajamos con jugadores que han disputado minutos
datos6 = jugadores[jugadores["minutos_jugados"] > 0].copy()

# Identificar si han marcado algún gol
datos6["goleador"] = datos6["goles"].fillna(0).apply(
    lambda goles: "Ha marcado" if goles > 0 else "No ha marcado"
)

# Filtro por selección nacional
seleccion6 = st.selectbox(
    "Selecciona una selección nacional",
    ["Todas"] + sorted(datos6["seleccion_nacional"].dropna().unique().tolist()),
    key="seleccion6"
)

if seleccion6 != "Todas":
    datos6 = datos6[datos6["seleccion_nacional"] == seleccion6]

# Filtro por posición
posicion6 = st.selectbox(
    "Selecciona una posición",
    ["Todas"] + sorted(datos6["posicion"].dropna().unique().tolist()),
    key="posicion6"
)

if posicion6 != "Todas":
    datos6 = datos6[datos6["posicion"] == posicion6]

# Evitar valores negativos o ausentes en el tamaño
datos6["valor_mercado_burbuja"] = (
    datos6["valor_mercado"].fillna(0).clip(lower=0)
)

# Crear gráfico de burbujas
fig6 = px.scatter(
    datos6,
    x="minutos_jugados",
    y="calificacion_media",
    size="valor_mercado_burbuja",
    color="goleador",
    hover_name="nombre_jugador",
    hover_data=[
        "seleccion_nacional",
        "posicion",
        "valor_mercado",
        "goles"
    ],
    size_max=55,
    title="Minutos jugados vs Calificación media",
    labels={
        "minutos_jugados": "Minutos jugados",
        "calificacion_media": "Calificación media",
        "goleador": "¿Ha marcado?"
    }
)

st.plotly_chart(fig6, use_container_width=True)