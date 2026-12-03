import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.title("Impacto arbitral - Mundial 2026")

eventos = pd.read_excel("eventosWC26.xlsx")
partidos = pd.read_excel("partidosWC26.xlsx")

# Normalizar los nombres de eventos.
eventos["tipo_evento"] = (
    eventos["tipo_evento"]
    .astype("string")
    .str.strip()
    .str.lower()
)

datos = pd.merge(
    eventos,
    partidos,
    on="index_partido",
    how="left"
)

partidos["partido"] = (
    partidos["seleccion_local"] + " vs " +
    partidos["seleccion_visitante"]
)


# Punto 7

st.header("7. Distribución de tarjetas por ronda")

tarjetas = datos[
    datos["tipo_evento"].isin([
        "tarjeta amarilla",
        "tarjeta roja"
    ])
]

tarjetas_partido = (
    tarjetas.groupby("index_partido")
    .size()
    .reset_index(name="numero_tarjetas")
)

tarjetas_partido = pd.merge(
    partidos[["index_partido", "ronda", "partido"]],
    tarjetas_partido,
    on="index_partido",
    how="left"
)

tarjetas_partido["numero_tarjetas"] = (
    tarjetas_partido["numero_tarjetas"]
    .fillna(0)
    .astype(int)
)

fig7 = px.box(
    tarjetas_partido,
    x="ronda",
    y="numero_tarjetas",
    points="all",
    hover_data=["partido"],
    labels={
        "ronda": "Ronda",
        "numero_tarjetas": "Número de tarjetas"
    },
    title="Tarjetas por partido según la ronda"
)

st.plotly_chart(fig7, width="stretch")

media_tarjetas = (
    tarjetas_partido.groupby("ronda")["numero_tarjetas"]
    .mean()
    .round(2)
)

st.write("Media de tarjetas por partido en cada ronda:")
st.write(media_tarjetas)


# Punto 8

st.header("8. Índice de intervención arbitral")

puntuaciones = {
    "tarjeta amarilla": 1,
    "tarjeta roja": 3,
    "revision var": 1,
    "gol": 0.2
}

datos["puntuacion"] = (
    datos["tipo_evento"]
    .map(puntuaciones)
    .fillna(0)
)

indice_partido = (
    datos.groupby("index_partido")["puntuacion"]
    .sum()
    .reset_index(name="indice_arbitral")
)

indice_partido = pd.merge(
    partidos[
        [
            "index_partido",
            "partido",
            "arbitro_partido",
            "ronda",
            "seleccion_local",
            "seleccion_visitante"
        ]
    ],
    indice_partido,
    on="index_partido",
    how="left"
)

indice_partido["indice_arbitral"] = (
    indice_partido["indice_arbitral"].fillna(0)
)

rondas = sorted(
    partidos["ronda"].dropna().unique()
)

rondas_elegidas = st.multiselect(
    "Selecciona las rondas",
    rondas,
    default=rondas
)

selecciones = sorted(
    set(partidos["seleccion_local"].dropna()) |
    set(partidos["seleccion_visitante"].dropna())
)

seleccion_elegida = st.selectbox(
    "Selecciona una selección",
    ["Todas"] + selecciones
)

indice_filtrado = indice_partido[
    indice_partido["ronda"].isin(rondas_elegidas)
].copy()

if seleccion_elegida != "Todas":
    indice_filtrado = indice_filtrado[
        (indice_filtrado["seleccion_local"] == seleccion_elegida) |
        (indice_filtrado["seleccion_visitante"] == seleccion_elegida)
    ]

if indice_filtrado.empty:
    st.info("No hay partidos para los filtros seleccionados.")

else:
    medias = (
        indice_filtrado.groupby("arbitro_partido")["indice_arbitral"]
        .mean()
        .reset_index(name="media")
    )

    fig8 = px.scatter(
        indice_filtrado,
        x="indice_arbitral",
        y="arbitro_partido",
        hover_data=["partido", "ronda"],
        labels={
            "indice_arbitral": "Índice de intervención",
            "arbitro_partido": "Árbitro"
        },
        title="Índice de intervención arbitral"
    )

    fig8.add_trace(
        go.Scatter(
            x=medias["media"],
            y=medias["arbitro_partido"],
            mode="markers",
            marker=dict(
                color="red",
                symbol="diamond",
                size=10
            ),
            name="Media"
        )
    )

    fig8.update_layout(
        height=max(500, len(medias) * 25)
    )

    st.plotly_chart(fig8, width="stretch")

    resumen_arbitros = (
        indice_filtrado.groupby("arbitro_partido")
        .agg(
            indice_medio=("indice_arbitral", "mean"),
            numero_partidos=("index_partido", "count")
        )
        .sort_values("indice_medio")
    )

    st.write("Índice medio y partidos arbitrados:")
    st.dataframe(
        resumen_arbitros.round(2),
        width="stretch"
    )

    if not resumen_arbitros.empty:
        # Comparar antes de redondear para evitar falsos empates.
        medias_comparables = resumen_arbitros["indice_medio"].round(10)

        menor_media = medias_comparables.min()
        mayor_media = medias_comparables.max()

        arbitros_menor = resumen_arbitros.index[
            medias_comparables == menor_media
        ].tolist()

        arbitros_mayor = resumen_arbitros.index[
            medias_comparables == mayor_media
        ].tolist()

        st.write(
            "Árbitro(s) con menor índice medio:",
            ", ".join(arbitros_menor),
            f"— Índice medio: {menor_media:.2f}"
        )

        st.write(
            "Árbitro(s) con mayor índice medio:",
            ", ".join(arbitros_mayor),
            f"— Índice medio: {mayor_media:.2f}"
        )