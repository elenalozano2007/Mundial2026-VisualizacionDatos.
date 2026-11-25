from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px

ruta_excel = Path(__file__).with_name("partidosWC26.xlsx")
partidos = pd.read_excel(ruta_excel)

# Goles marcados en cada partido. La tanda de penaltis va aparte.
partidos["goles_partido"] = (
    partidos["marcador_local"] + partidos["marcador_visitante"]
)

# Una fila por cada combinación de ronda y estadio.
resumen = partidos.groupby(["ronda", "estadio"], as_index=False).agg(
    partidos_jugados=("estadio", "size"),
    goles_marcados=("goles_partido", "sum"),
)

st.title("Estadios del Mundial 2026")

rondas = [
    "grupos",
    "dieciseisavos",
    "octavos",
    "cuartos",
    "semifinal",
    "tercer puesto",
    "final",
]

ronda_elegida = st.selectbox("Elige una ronda", rondas)

datos_ronda = resumen.loc[resumen["ronda"] == ronda_elegida]

st.metric("Partidos en esta ronda", datos_ronda["partidos_jugados"].sum())
st.dataframe(
    datos_ronda[["estadio", "partidos_jugados", "goles_marcados"]],
    hide_index=True,
)

# Coordenadas aproximadas para probar el mapa.
# Al integrar el bloque, usaremos las coordenadas obtenidas por Eventos.
coordenadas = pd.DataFrame(
    [
        ("Atlanta Stadium (Mercedes-Benz Stadium)", 33.76, -84.40),
        ("New York New Jersey Stadium (MetLife Stadium)", 40.81, -74.07),
    ],
    columns=["estadio", "latitud", "longitud"],
)

ruta_estadios = Path(__file__).with_name("estadiosWC26.xlsx")

if ruta_estadios.is_file():
    coordenadas = pd.read_excel(
        ruta_estadios,
        usecols=["estadio", "latitud", "longitud"],
    )
else:
    st.info("Mapa de prueba con dos estadios. Faltan las coordenadas de Eventos.")

# Añadimos la latitud y longitud a los estadios de la ronda elegida.
datos_mapa = datos_ronda.merge(coordenadas, on="estadio", how="inner")

if datos_mapa.empty:
    st.warning("No hay coordenadas disponibles para los estadios de esta ronda.")
else:
    mapa = px.scatter_geo(
        datos_mapa,
        lat="latitud",
        lon="longitud",
        size="partidos_jugados",
        color="goles_marcados",
        hover_name="estadio",
        scope="north america",
        labels={
            "partidos_jugados": "Partidos jugados",
            "goles_marcados": "Goles marcados",
        },
    )

    st.plotly_chart(mapa)