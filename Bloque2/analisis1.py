from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

# Leer los Excel situados junto al script.
carpeta = Path(__file__).resolve().parent
partidos = pd.read_excel(carpeta / "partidosWC26.xlsx")
eventos = pd.read_excel(carpeta / "eventosWC26.xlsx")

# El Bloque 1 define 121 como código de tanda, no como minuto real.
es_tanda = eventos["tipo_evento"].isin(["penalti marcado", "penalti fallado"])
eventos["fase_evento"] = es_tanda.map({True: "Tanda", False: "Juego"})

# Incorporar a cada evento los datos de su partido
eventos_partidos = eventos.merge(
    partidos[
        ["index_partido", "seleccion_local", "seleccion_visitante",
         "ronda", "prorroga"]
    ],
    on="index_partido",
    how="left",
    validate="many_to_one"
)



st.title("Análisis 1: Ventanas de partidos")

# Crear un nombre identificativo para cada partido
partidos["nombre_partido"] = (
    partidos["seleccion_local"]
    + " vs "
    + partidos["seleccion_visitante"]
    + " — "
    + partidos["ronda"]
)

# Mostrar un desplegable con los identificadores de los partidos
partido_elegido = st.selectbox(
    "Escoge un partido:",
    options=partidos["index_partido"].tolist(),
    format_func=lambda identificador: partidos.loc[
        partidos["index_partido"] == identificador,
        "nombre_partido"
    ].iloc[0]
)

# Seleccionar los eventos del partido elegido
eventos_partido = eventos_partidos.loc[
    eventos_partidos["index_partido"] == partido_elegido
].copy()

st.dataframe(eventos_partido)

st.subheader("Eventos a lo largo del partido")

# Usar en el gráfico solo los eventos con minuto conocido
eventos_grafico = eventos_partido.loc[
    eventos_partido["fase_evento"].eq("Juego")
].dropna(subset=["minuto_evento"]).copy()

# Cada fila representa un evento
eventos_grafico["cantidad"] = 1

fig = px.bar(
    eventos_grafico,
    x="minuto_evento",
    y="cantidad",
    color="tipo_evento",
    hover_name="nombre_jugador",
    hover_data=["seleccion_evento"],
    labels={
        "minuto_evento": "Minuto del partido",
        "cantidad": "Número de eventos",
        "tipo_evento": "Tipo de evento",
        "seleccion_evento": "Selección"
    },
    title="Eventos del partido seleccionado"
)

fig.update_layout(barmode="stack")
fig.update_traces(width=0.8)

st.plotly_chart(fig, use_container_width=True)

# Las tandas se muestran separadas: no transcurren en el minuto 121.
tanda_partido = eventos_partido.loc[eventos_partido["fase_evento"].eq("Tanda")]
if not tanda_partido.empty:
    st.write("Tanda de penaltis (fuera del tiempo de juego)")
    st.dataframe(tanda_partido[["nombre_jugador", "seleccion_evento", "tipo_evento"]],
                 hide_index=True)

# Informar de los eventos que no se pueden situar en el tiempo
faltantes = eventos_partido.loc[eventos_partido["fase_evento"].eq("Juego"), "minuto_evento"].isna().sum()

if faltantes > 0:
    st.warning(
        f"Hay {faltantes} eventos sin minuto que no aparecen en el gráfico."
    )

st.subheader("Densidad de eventos por intervalo")

# Filtros independientes del partido elegido anteriormente
tipos_elegidos = st.multiselect(
    "Tipos de evento:",
    options=eventos_partidos["tipo_evento"].unique().tolist(),
    default=eventos_partidos["tipo_evento"].unique().tolist()
)

rondas_elegidas = st.multiselect(
    "Rondas:",
    options=partidos["ronda"].unique().tolist(),
    default=partidos["ronda"].unique().tolist()
)

# Seleccionar los eventos que cumplen ambos filtros
eventos_calor = eventos_partidos.loc[
    eventos_partidos["tipo_evento"].isin(tipos_elegidos)
    & eventos_partidos["ronda"].isin(rondas_elegidas)
].copy()

# Las tandas tienen categoría propia, incluso si su código de minuto falta.
tandas_calor = eventos_calor.loc[eventos_calor["fase_evento"].eq("Tanda")].copy()
eventos_calor = eventos_calor.loc[eventos_calor["fase_evento"].eq("Juego")].copy()
sin_minuto_calor = eventos_calor["minuto_evento"].isna().sum()

# Solo podemos situar en el tiempo los eventos con minuto conocido
eventos_calor = eventos_calor.dropna(subset=["minuto_evento"])

# Crear intervalos de tiempo
intervalos = [
    "0–15", "15–30", "30–45", "45–60",
    "60–75", "75–90", "90–105", "105–120", "Más de 120"
]

eventos_calor["intervalo"] = pd.cut(
    eventos_calor["minuto_evento"],
    bins=[0, 15, 30, 45, 60, 75, 90, 105, 120, float("inf")],
    labels=intervalos,
    include_lowest=True
)

eventos_calor["intervalo"] = eventos_calor["intervalo"].astype("object")
tandas_calor["intervalo"] = "Tanda"
eventos_calor = pd.concat([eventos_calor, tandas_calor], ignore_index=True)

if eventos_calor.empty:
    st.info("No hay eventos con minuto conocido para estos filtros.")
else:
    # Contar eventos por tipo e intervalo
    tabla_calor = pd.crosstab(
        eventos_calor["tipo_evento"],
        eventos_calor["intervalo"]
    ).reindex(index=tipos_elegidos, columns=intervalos + ["Tanda"], fill_value=0)

    fig_calor = px.imshow(
        tabla_calor,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="YlOrRd",
        labels={
            "x": "Intervalo de minutos",
            "y": "Tipo de evento",
            "color": "Número de eventos"
        },
        title="Concentración de eventos a lo largo del partido"
    )

    st.plotly_chart(fig_calor, use_container_width=True)

if sin_minuto_calor > 0:
    st.warning(
        f"Se omiten del mapa {sin_minuto_calor} eventos sin minuto."
    )

st.caption(
    "Los intervalos incluyen su límite superior: por ejemplo, "
    "el minuto 30 pertenece a 15–30. "
    "Los minutos posteriores al 90 pueden incluir descuento o prórroga; "
    "no deben interpretarse automáticamente como prórroga. "
    "Tanda es una categoría separada: el código 121 no es tiempo de juego."
)

st.subheader("Eventos a favor y en contra de una selección")

# Obtener todas las selecciones que aparecen en los partidos
selecciones = sorted(
    set(partidos["seleccion_local"])
    | set(partidos["seleccion_visitante"])
)

seleccion_elegida = st.selectbox(
    "Escoge una selección:",
    options=selecciones
)

# Seleccionar todos los partidos de esa selección
partidos_seleccion = partidos.loc[
    (partidos["seleccion_local"] == seleccion_elegida)
    | (partidos["seleccion_visitante"] == seleccion_elegida),
    "index_partido"
]

# Incluir sus eventos y los de sus rivales en esos partidos
eventos_seleccion = eventos_partidos.loc[
    eventos_partidos["index_partido"].isin(partidos_seleccion)
].copy()

# Clasificar el efecto de cada evento para la selección elegida
def clasificar_evento(fila):
    propio = fila["seleccion_evento"] == seleccion_elegida
    tipo = fila["tipo_evento"]

    if tipo in ["gol", "asistencia", "penalti marcado"]:
        return "A favor" if propio else "En contra"

    if tipo in ["tarjeta amarilla", "tarjeta roja", "penalti fallado"]:
        return "En contra" if propio else "A favor"

    # Una revisión VAR no indica por sí sola a quién beneficia
    return "Sin determinar"

eventos_seleccion["balance"] = eventos_seleccion.apply(
    clasificar_evento,
    axis=1
)

# Contar los eventos de cada tipo y balance
resumen = (
    eventos_seleccion
    .groupby(["tipo_evento", "balance"])
    .size()
    .reset_index(name="cantidad")
)

# Crear etiquetas que indiquen claramente el balance
resumen["etiqueta"] = (
    resumen["tipo_evento"] + " — " + resumen["balance"]
)

fig_circular = px.pie(
    resumen,
    names="etiqueta",
    values="cantidad",
    hole=0.4,
    title=f"Eventos asociados a {seleccion_elegida}"
)

fig_circular.update_traces(
    textinfo="label+value"
)

st.plotly_chart(fig_circular, use_container_width=True)

st.caption(
    "Se cuentan los registros de eventos: un gol y su asistencia "
    "son dos eventos diferentes. Los penaltis corresponden a tandas. "
    "Las tarjetas a favor son las recibidas por los rivales; las propias "
    "se clasifican en contra. Las revisiones VAR quedan sin "
    "determinar porque no conocemos su resultado."
)

st.subheader("¿En qué intervalo se producen más goles?")

# Utilizar las rondas seleccionadas en el mapa de calor
goles = eventos_partidos.loc[
    eventos_partidos["ronda"].isin(rondas_elegidas)
    & eventos_partidos["tipo_evento"].eq("gol")
].copy()

goles_sin_minuto = goles["minuto_evento"].isna().sum()

# Para estudiar cuándo ocurren, necesitamos el minuto
goles = goles.dropna(subset=["minuto_evento"])

goles["intervalo"] = pd.cut(
    goles["minuto_evento"],
    bins=[0, 15, 30, 45, 60, 75, 90, 105, 120, float("inf")],
    labels=intervalos,
    include_lowest=True
)

# Contar los goles de cada intervalo
goles_por_intervalo = (
    goles["intervalo"]
    .value_counts(sort=False)
    .reindex(intervalos, fill_value=0)
)

st.dataframe(
    goles_por_intervalo.rename_axis("Intervalo").reset_index(
        name="Número de goles"
    )
)

if goles_por_intervalo.sum() > 0:
    maximo = goles_por_intervalo.max()

    # Puede haber varios intervalos empatados
    intervalos_maximos = goles_por_intervalo.loc[
        goles_por_intervalo == maximo
    ].index.tolist()

    st.write(
        f"Mayor número de goles: {', '.join(intervalos_maximos)}, "
        f"con {maximo} goles por intervalo."
    )
else:
    st.info("No hay goles con minuto conocido para estas rondas.")

if goles_sin_minuto > 0:
    st.warning(
        f"Este resultado no incluye {goles_sin_minuto} goles sin minuto."
    )

st.subheader("¿Qué parte concentra más eventos?")

# Partidos de las rondas seleccionadas
partidos_comparacion = partidos.loc[
    partidos["ronda"].isin(rondas_elegidas)
].copy()

# Eventos de esos partidos y de los tipos seleccionados
comparacion = eventos_partidos.loc[
    eventos_partidos["ronda"].isin(rondas_elegidas)
    & eventos_partidos["tipo_evento"].isin(tipos_elegidos)
].copy()

# Excluir penaltis para no mezclar posibles tandas con tiempo de juego
comparacion = comparacion.loc[
    ~comparacion["tipo_evento"].isin(
        ["penalti marcado", "penalti fallado"]
    )
]

faltan_minutos = comparacion["minuto_evento"].isna().sum()
comparacion = comparacion.dropna(subset=["minuto_evento"])

# Identificar los partidos que tuvieron prórroga
con_prorroga = (
    partidos_comparacion["prorroga"]
    .astype(str).str.strip().str.upper().eq("SI")
)

numero_partidos = len(partidos_comparacion)
numero_prorrogas = con_prorroga.sum()

# Clasificación aproximada mediante el minuto registrado
primera = comparacion["minuto_evento"].between(0, 45)
segunda = (
    (comparacion["minuto_evento"] > 45)
    & (comparacion["minuto_evento"] <= 90)
)
prorroga = (
    (comparacion["minuto_evento"] > 90)
    & comparacion["prorroga"].astype(str)
        .str.strip().str.upper().eq("SI")
)

resumen_partes = pd.DataFrame({
    "Parte": ["Primera parte", "Segunda parte", "Prórroga"],
    "Eventos": [primera.sum(), segunda.sum(), prorroga.sum()],
    "Partidos": [numero_partidos, numero_partidos, numero_prorrogas],
    "Duración nominal": [45, 45, 30]
})

# Comparar teniendo en cuenta cuántos partidos y minutos hay
minutos_totales = (
    resumen_partes["Partidos"]
    * resumen_partes["Duración nominal"]
)

resumen_partes["Eventos por 10 minutos"] = (
    resumen_partes["Eventos"]
    .div(minutos_totales.where(minutos_totales > 0))
    .mul(10)
    .round(2)
)

st.dataframe(resumen_partes, hide_index=True)

st.caption(
    "Comparación aproximada: usamos 45 minutos por parte y 30 por "
    "prórroga, sin añadir el descuento. En los partidos con prórroga, "
    "los eventos posteriores al minuto 90 se asignan provisionalmente "
    "a ella. El minuto numérico no permite separar con certeza el "
    "descuento de la segunda parte del inicio de la prórroga. "
    "Los eventos posteriores al 90 en partidos sin prórroga quedan "
    "fuera de esta comparación."
)

if faltan_minutos > 0:
    st.warning(
        f"La comparación excluye {faltan_minutos} eventos sin minuto."
    )

# Conclusiones del apartado 2, calculadas según los filtros.
if numero_partidos > 0 and tipos_elegidos:
    st.write(
        f"En las franjas 0–45 y 45–90 se registran, respectivamente, "
        f"{int(primera.sum())} y {int(segunda.sum())} eventos seleccionados. "
        "Son recuentos de registros, no una medida directa de entretenimiento."
    )
    if numero_prorrogas > 0:
        st.write(
            f"En {int(numero_prorrogas)} partidos con prórroga se registran "
            f"{int(prorroga.sum())} eventos seleccionados posteriores al 90. "
            "La tasa de la tabla usa duración nominal y una asignación aproximada."
        )
    else:
        st.write("Las rondas seleccionadas no contienen partidos con prórroga.")
