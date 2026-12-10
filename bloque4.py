# =====================================================================
# BLOQUE 4 - MUNDIAL 2026: DATOS VÍA API Y VISUALIZACIÓN
# Apartados 2, 3 y 4: jugadores (API de football-data.org, versión 4)
# Apartados 5 y 6: coordenadas de los estadios (OpenStreetMap / Nominatim)
# Apartado 7: mapa interactivo de los estadios
# =====================================================================
# Cómo ejecutarlo (desde la carpeta del proyecto):
#     macOS / Linux:  export FOOTBALL_DATA_TOKEN="tu_token"
#     Windows (cmd):  set FOOTBALL_DATA_TOKEN=tu_token
#     streamlit run bloque4.py
#
# El token vive fuera del código y no se sube a GitHub. La primera vez
# se descargan los datos y se guardan en la carpeta datos_api. Las
# siguientes veces (y si se ejecuta sin token) se leen de esos CSV, así
# que Streamlit no vuelve a llamar a la API al mover un selector.

# Todas las librerías y rutas se definen una sola vez, aquí arriba.
import os
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from scipy.stats import chisquare
from urllib3.util.retry import Retry

# =====================================================================
# APARTADO 2: ANÁLISIS DE LA DOCUMENTACIÓN (el "contrato" de la API)
# =====================================================================
# URL base:   https://api.football-data.org/v4
# Endpoints:  /competitions/{codigo}/teams  -> equipos de una competición,
#             cada uno con su plantilla ("squad"): nombre, posición,
#             fecha de nacimiento (dateOfBirth) y nacionalidad.
# Parámetros: season=AAAA (año en que empieza la temporada).
# Códigos:    WC (Mundial), PL (Premier League), PD (LaLiga),
#             BL1 (Bundesliga), SA (Serie A), FL1 (Ligue 1).
# Formato:    JSON.
# Acceso:     token personal en la cabecera "X-Auth-Token".
# Límites:    plan gratuito, 10 peticiones por minuto. Usamos una pausa
#             de 6,5 s entre llamadas (60 s / 10 = 6 s, más margen).
#
# ¿Por qué football-data.org y no api-football.com?
# - En football-data, una sola llamada a /competitions/{codigo}/teams
#   devuelve TODOS los equipos de la competición con sus plantillas.
#   Con 6 llamadas lo tenemos todo: 1 para el Mundial y 1 por gran liga.
# - En api-football los jugadores llegan de 20 en 20 por página: solo el
#   Mundial (unos 1.250 jugadores) necesitaría más de 60 llamadas, y el
#   plan gratuito permite 100 al día.

URL_BASE = "https://api.football-data.org/v4"
TOKEN = os.environ.get("FOOTBALL_DATA_TOKEN")
PAUSA = 6.5   # segundos entre llamadas (10 por minuto como máximo)

TEMPORADA_MUNDIAL = 2026
TEMPORADA_LIGAS = 2025   # temporada 2025/26: la que jugaban durante el Mundial

LIGAS = {
    "PL": "Premier League",
    "PD": "LaLiga",
    "BL1": "Bundesliga",
    "SA": "Serie A",
    "FL1": "Ligue 1",
}

CARPETA = Path(__file__).resolve().parent
EXCEL_JUGADORES = CARPETA / "jugadoresWC2026.xlsx"   # resultado del Bloque 1
EXCEL_PARTIDOS = CARPETA / "partidosWC26.xlsx"       # resultado del Bloque 1
EXCEL_COORDENADAS = CARPETA / "coordenadas_estadios.xlsx"   # lo genera el apartado 6
CARPETA_DATOS = CARPETA / "datos_api"
CARPETA_GRAFICOS = CARPETA / "graficos"
CARPETA_DATOS.mkdir(exist_ok=True)
CARPETA_GRAFICOS.mkdir(exist_ok=True)

# Sesión: reutiliza la conexión y envía siempre las mismas cabeceras.
HEADERS = {
    "User-Agent": "proyecto-mundial2026/1.0 (docencia, Comillas ICAI)",
    "X-Auth-Token": TOKEN or "",
}
sesion = requests.Session()
sesion.headers.update(HEADERS)

# Reintentos automáticos ante errores temporales (429, 5xx).
reintentos = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
sesion.mount("https://", HTTPAdapter(max_retries=reintentos))


def consultar(ruta, params=None):
    """Hace una petición GET y devuelve el JSON, o None si algo falla."""
    url = URL_BASE + ruta
    try:
        r = sesion.get(url, params=params, timeout=10)
        st.write("Consulta:", r.url, "->", r.status_code)
        r.raise_for_status()
    except requests.exceptions.HTTPError as e:
        # La API explica el motivo en el cuerpo (p. ej. temporada no incluida).
        st.write("Error HTTP:", e, "|", e.response.text[:200])
        return None
    except requests.exceptions.RequestException as e:
        st.write("Fallo en", url, e)
        return None
    finally:
        time.sleep(PAUSA)
    return r.json()


st.title("Bloque 4 · Mundial 2026")

# =====================================================================
# DESCARGA 1: PLANTILLAS DEL MUNDIAL 2026
# =====================================================================
ruta_mundial = CARPETA_DATOS / "plantillas_mundial2026.csv"

if ruta_mundial.exists():
    st.write("Leyendo plantillas del Mundial guardadas:", ruta_mundial.name)
    mundial = pd.read_csv(ruta_mundial)
else:
    if not TOKEN:
        st.write("AVISO: no hay token (FOOTBALL_DATA_TOKEN). No se puede llamar a la API.")
    datos = consultar("/competitions/WC/teams", {"season": TEMPORADA_MUNDIAL}) if TOKEN else None
    mundial = pd.DataFrame()
    if datos is not None:
        # Solo los equipos que traen plantilla.
        equipos = [e for e in datos["teams"] if e.get("squad")]
        st.write("Selecciones recibidas:", len(datos["teams"]), "| con plantilla:", len(equipos))
        if equipos:
            # Lista de objetos anidados -> record_path y meta (como en clase).
            mundial = pd.json_normalize(equipos, record_path="squad",
                                        meta=["name"], meta_prefix="seleccion_")
            mundial = mundial.rename(columns={"seleccion_name": "seleccion",
                                              "name": "jugador",
                                              "dateOfBirth": "fecha_nacimiento",
                                              "nationality": "nacionalidad",
                                              "position": "posicion"})
            mundial = mundial[["id", "jugador", "seleccion", "posicion",
                               "fecha_nacimiento", "nacionalidad"]]
            # Guardamos cuándo obtuvimos los datos: los de una API cambian.
            mundial["extraido_en"] = datetime.now().isoformat(timespec="seconds")
            mundial.to_csv(ruta_mundial, index=False)
        else:
            st.write("AVISO: la API no ha devuelto plantillas del Mundial con este plan.")

# =====================================================================
# DESCARGA 2: EQUIPOS Y JUGADORES DE LAS 5 GRANDES LIGAS
# =====================================================================
ruta_clubes = CARPETA_DATOS / "clubes_5_grandes_ligas.csv"
ruta_jugadores_ligas = CARPETA_DATOS / "jugadores_5_grandes_ligas.csv"

if ruta_clubes.exists():
    st.write("Leyendo clubes guardados:", ruta_clubes.name)
    clubes = pd.read_csv(ruta_clubes)
    jugadores_ligas = (pd.read_csv(ruta_jugadores_ligas)
                       if ruta_jugadores_ligas.exists() else pd.DataFrame())
else:
    filas_clubes = []
    filas_jugadores = []
    for codigo, liga in LIGAS.items():
        if not TOKEN:
            break
        datos = consultar(f"/competitions/{codigo}/teams", {"season": TEMPORADA_LIGAS})
        if datos is None:
            # Si el plan no permite esa temporada, probamos con la actual.
            st.write("Se repite la consulta de", liga, "sin temporada (temporada actual).")
            datos = consultar(f"/competitions/{codigo}/teams")
        if datos is None:
            continue
        for equipo in datos["teams"]:
            filas_clubes.append({"liga": liga,
                                 "club_api": equipo["name"],
                                 "nombre_corto": equipo.get("shortName")})
            for jugador in equipo.get("squad", []):
                filas_jugadores.append({"liga": liga,
                                        "club_api": equipo["name"],
                                        "id": jugador.get("id"),
                                        "jugador": jugador.get("name"),
                                        "fecha_nacimiento": jugador.get("dateOfBirth"),
                                        "nacionalidad": jugador.get("nationality")})
    clubes = pd.DataFrame(filas_clubes)
    jugadores_ligas = pd.DataFrame(filas_jugadores)
    extraido = datetime.now().isoformat(timespec="seconds")
    if not clubes.empty:
        clubes["extraido_en"] = extraido
        clubes.to_csv(ruta_clubes, index=False)
    if not jugadores_ligas.empty:
        jugadores_ligas["extraido_en"] = extraido
        jugadores_ligas.to_csv(ruta_jugadores_ligas, index=False)

st.write("Jugadores del Mundial descargados:", len(mundial))
st.write("Clubes de las 5 grandes ligas:", len(clubes))
st.write("Jugadores de las 5 grandes ligas:", len(jugadores_ligas))


# =====================================================================
# APARTADO 3: DISTRIBUCIÓN DE LAS FECHAS DE NACIMIENTO
# =====================================================================
# Efecto de la edad relativa: en categorías inferiores se compite por año
# natural, así que un nacido en enero puede tener casi un año más de
# desarrollo físico que un nacido en diciembre del mismo año. Si el
# efecto existe, habrá más jugadores nacidos a principios de año.
st.header("APARTADO 3: FECHAS DE NACIMIENTO")

if mundial.empty:
    st.write("No hay fechas de nacimiento: revisar la descarga del Mundial.")
else:
    mundial["fecha_nacimiento"] = pd.to_datetime(mundial["fecha_nacimiento"], errors="coerce")
    nacimientos = mundial["fecha_nacimiento"].dropna()
    n = len(nacimientos)
    st.write("Jugadores con fecha de nacimiento:", n, "de", len(mundial))

    meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
             "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    por_mes = nacimientos.dt.month.value_counts().reindex(range(1, 13), fill_value=0)
    por_trimestre = nacimientos.dt.quarter.value_counts().reindex(range(1, 5), fill_value=0)
    pct_trimestre = por_trimestre / n * 100

    # Lo esperado si los nacimientos fueran uniformes: proporcional a los
    # días de cada mes (febrero tiene menos días que enero).
    dias_mes = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    esperado_mes = n * dias_mes / dias_mes.sum()
    dias_trimestre = dias_mes.reshape(4, 3).sum(axis=1)      # días de cada trimestre
    esperado_trimestre = n * dias_trimestre / dias_trimestre.sum()

    # Prueba chi-cuadrado: compara cuántos jugadores nacieron en cada
    # trimestre con cuántos habría si los nacimientos se repartieran por
    # igual (según los días de cada trimestre). Cuanto mayor es chi2, más
    # se aleja lo observado de lo esperado. El p-valor es la probabilidad
    # de ver una diferencia así solo por azar: si es menor que 0,05, la
    # diferencia no se debe al azar y hay efecto de la edad relativa.
    # El ratio T1/T4 lo resume: cuántos nacidos en ene-mar por cada
    # nacido en oct-dic (1 si no hubiera efecto).
    chi2, p_valor = chisquare(por_trimestre, esperado_trimestre)
    ratio = por_trimestre[1] / por_trimestre[4]

    st.write("Nacimientos por trimestre:")
    st.write(pd.DataFrame({"jugadores": por_trimestre.values,
                        "esperados": esperado_trimestre.round(1),
                        "porcentaje": pct_trimestre.round(1).values},
                       index=["T1 ene-mar", "T2 abr-jun", "T3 jul-sep", "T4 oct-dic"]))
    st.write(f"Chi-cuadrado = {chi2:.2f}, p-valor = {p_valor:.4f}")
    st.write(f"Por cada nacido en T4 hay {ratio:.2f} nacidos en T1")

    # Gráfico 3.1: barras por mes con la línea de lo esperado.
    colores_mes = ["#1f4e79" if m <= 3 else "#9db4cc" for m in range(1, 13)]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=meses, y=por_mes.values, marker_color=colores_mes,
                         name="Jugadores"))
    fig.add_trace(go.Scatter(x=meses, y=esperado_mes, mode="lines",
                             line=dict(color="#c0392b", dash="dash"),
                             name="Esperado si fuera uniforme"))
    fig.update_layout(title=f"Mes de nacimiento de los jugadores del Mundial 2026 (n = {n})",
                      xaxis_title="Mes de nacimiento", yaxis_title="Jugadores",
                      template="plotly_white")
    fig.write_html(CARPETA_GRAFICOS / "3_nacimientos_por_mes.html")
    st.plotly_chart(fig)

    # Gráfico 3.2: porcentaje por trimestre con la referencia del 25 %.
    fig = px.bar(x=["T1 ene-mar", "T2 abr-jun", "T3 jul-sep", "T4 oct-dic"],
                 y=pct_trimestre.values, text=pct_trimestre.round(1).astype(str) + "%",
                 labels={"x": "Trimestre de nacimiento", "y": "% de jugadores"},
                 title=f"Nacimientos por trimestre (chi-cuadrado: p = {p_valor:.4f})")
    fig.update_traces(marker_color=["#1f4e79", "#9db4cc", "#9db4cc", "#9db4cc"])
    fig.add_hline(y=25, line_dash="dash", line_color="#c0392b",
                  annotation_text="25 % si fuera uniforme")
    fig.update_layout(template="plotly_white")
    fig.write_html(CARPETA_GRAFICOS / "3_nacimientos_por_trimestre.html")
    st.plotly_chart(fig)

    st.subheader("Conclusiones")
    st.write(f"- T1 (ene-mar) concentra el {pct_trimestre[1]:.1f}% de los jugadores "
          f"y T4 (oct-dic) el {pct_trimestre[4]:.1f}% (25% si fuera uniforme).")
    if p_valor < 0.05 and pct_trimestre[1] > pct_trimestre[4]:
        st.write("- La diferencia es significativa (p < 0.05): hay efecto de la edad relativa.")
    else:
        st.write("- La diferencia no es significativa (p >= 0.05): no se aprecia el efecto.")


# =====================================================================
# APARTADO 4: JUGADORES DEL MUNDIAL EN LAS 5 GRANDES LIGAS
# =====================================================================
st.header("APARTADO 4: LAS 5 GRANDES LIGAS")

# Palabras que no ayudan a distinguir clubes ("FC", "Club", "de"...),
# números (1899, 04...) y letras sueltas ("C. F.").
PATRON_GENERICO = (r"\b(?:fc|cf|afc|ac|as|sc|ssc|club|de|del|la|futbol|"
                   r"balompie|calcio|sad|\d+|[a-z])\b")

# Casos revisados a mano que las reglas automáticas no resuelven.
CORRECCIONES_MANUALES = {"Atalanta Bergamo": "Serie A"}   # en la API: "Atalanta BC"


def normalizar_clubes(serie):
    """Lleva los nombres de club a un formato común con expresiones regulares.
    El Excel y la API escriben el mismo club de forma distinta
    ("Real Madrid C. F." y "Real Madrid CF"). Para poder compararlos:
    quitamos tildes, pasamos a minúsculas, quitamos símbolos y borramos
    las palabras que no distinguen un club de otro (FC, Club, de...),
    los números (1899, 04) y las letras sueltas (la "C" y la "F" de "C. F.").
    Ejemplos: 'Real Madrid C. F.' -> 'real madrid'
              '1. FSV Mainz 05'   -> 'fsv mainz'"""
    serie = (serie.fillna("")
             .str.normalize("NFKD").str.encode("ascii", errors="ignore")
             .str.decode("ascii")                                   # quita tildes
             .str.lower()
             .str.replace(r"[^a-z0-9 ]", " ", regex=True)           # quita símbolos
             .str.replace(PATRON_GENERICO, " ", regex=True)         # quita genéricos
             .str.replace(r"\s+", " ", regex=True)                  # espacios dobles
             .str.strip())
    return serie


if clubes.empty:
    st.write("No hay clubes de la API: no se puede hacer el apartado 4.")
else:
    # --- 4.1 Jugadores de las grandes ligas que han jugado el Mundial ---
    # Respuesta directa con la API: mismo identificador de jugador en las
    # plantillas del Mundial y en las de las 5 grandes ligas.
    if not mundial.empty and not jugadores_ligas.empty:
        comunes = jugadores_ligas.merge(mundial[["id", "seleccion"]], on="id", how="inner")
        st.write("Jugadores en las plantillas de las 5 grandes ligas:", len(jugadores_ligas))
        st.write("De ellos, han jugado el Mundial 2026:", len(comunes))
        st.write("(La plantilla de la API es la actual: incluye los fichajes del verano.)")

    # --- 4.2 Liga de cada jugador del Mundial según su club ---
    # ¿Por qué el club del Excel y no la plantilla actual de la API?
    # El Excel del Bloque 1 tiene el club de cada jugador DURANTE el
    # Mundial (junio-julio de 2026). La plantilla que devuelve la API es
    # la de hoy, que ya incluye los fichajes del verano: un jugador que
    # jugó el Mundial en la Premier y fichó después por un club saudí
    # contaría mal. Por eso buscamos el club del Excel entre los clubes
    # que la API asigna a cada gran liga en la temporada 2025/26.
    #
    # El emparejamiento se hace en 3 pasos, de más a menos estricto:
    #   1) Coincidencia exacta del nombre normalizado.
    #   2) Todas las palabras del Excel están dentro del nombre de la API.
    #   3) Correcciones manuales de los casos que no resuelven los pasos 1 y 2.
    # Después se imprimen los casos de los pasos 2 y 3 para revisarlos.
    jugadores = pd.read_excel(EXCEL_JUGADORES)

    # Tabla de equivalencias de la API: nombre normalizado -> liga.
    # Se usan el nombre largo y el corto ("Atleti", "Barça"...).
    clubes["club_norm"] = normalizar_clubes(clubes["club_api"])
    clubes["corto_norm"] = normalizar_clubes(clubes["nombre_corto"])
    equivalencias = pd.concat([
        clubes[["club_norm", "liga"]],
        clubes[["corto_norm", "liga"]].rename(columns={"corto_norm": "club_norm"}),
    ])
    equivalencias = equivalencias[equivalencias["club_norm"] != ""]
    equivalencias = equivalencias.drop_duplicates("club_norm")

    # Una fila por club del Excel (no por jugador) para revisar menos casos.
    tabla_clubes = pd.DataFrame({"club_jugador": jugadores["club_jugador"].unique()})
    tabla_clubes["club_norm"] = normalizar_clubes(tabla_clubes["club_jugador"])

    # Paso 1: coincidencia exacta del nombre normalizado.
    tabla_clubes = tabla_clubes.merge(equivalencias, on="club_norm", how="left",
                                      validate="many_to_one")
    tabla_clubes["metodo"] = np.where(tabla_clubes["liga"].notna(), "exacta", "")

    # Paso 2: todas las palabras del Excel están en el nombre de la API
    # ("rayo vallecano" está dentro de "rayo vallecano madrid").
    # Solo comprobamos en este sentido. Al revés daría errores: el nombre
    # de la API "athletic" (Athletic Club) está dentro de "charlton
    # athletic", y lo asignaría a LaLiga siendo un club inglés de 2ª.
    def buscar_contenido(nombre):
        if nombre == "":
            return np.nan
        for _, fila in clubes.iterrows():
            if set(nombre.split()) <= set(fila["club_norm"].split()):
                return fila["liga"]
        return np.nan

    sin_liga = tabla_clubes["liga"].isna()
    tabla_clubes.loc[sin_liga, "liga"] = tabla_clubes.loc[sin_liga, "club_norm"].apply(buscar_contenido)
    tabla_clubes.loc[sin_liga & tabla_clubes["liga"].notna(), "metodo"] = "contenida"

    # Paso 3: correcciones manuales. "Atalanta Bergamo" (Excel) y
    # "Atalanta BC" (API) no coinciden con los pasos anteriores porque
    # "bergamo" no aparece en el nombre de la API.
    manual = tabla_clubes["club_jugador"].isin(CORRECCIONES_MANUALES.keys())
    tabla_clubes.loc[manual, "liga"] = tabla_clubes.loc[manual, "club_jugador"].map(CORRECCIONES_MANUALES)
    tabla_clubes.loc[manual, "metodo"] = "manual"

    tabla_clubes["liga"] = tabla_clubes["liga"].fillna("Otras ligas")

    st.write("Clubes emparejados sin coincidencia exacta (REVISAR):")
    st.write(tabla_clubes.loc[tabla_clubes["metodo"].isin(["contenida", "manual"]),
                           ["club_jugador", "liga", "metodo"]].to_string(index=False))

    # Añadimos la liga a cada jugador con merge.
    jugadores = jugadores.merge(tabla_clubes[["club_jugador", "liga"]], on="club_jugador",
                                how="left", validate="many_to_one", indicator=True)
    st.write("Jugadores sin club emparejado:", (jugadores["_merge"] != "both").sum())

    total = len(jugadores)
    en_grandes = int((jugadores["liga"] != "Otras ligas").sum())
    pct_2026 = en_grandes / total * 100
    st.write(f"Jugadores del Mundial 2026: {total}")
    st.write(f"Juegan en las 5 grandes ligas: {en_grandes} ({pct_2026:.1f}%)")

    # --- Gráfico 4.1: ligas más representadas ---
    orden_ligas = list(LIGAS.values()) + ["Otras ligas"]
    colores = {"Premier League": "#3d195b", "LaLiga": "#ee8707", "Bundesliga": "#d20515",
               "Serie A": "#008fd7", "Ligue 1": "#091c3e", "Otras ligas": "#bbbbbb"}
    por_liga = jugadores["liga"].value_counts().reindex(orden_ligas, fill_value=0)
    st.write("Jugadores por liga:")
    st.write(por_liga)

    grandes = por_liga.drop("Otras ligas").sort_values(ascending=False)
    fig = px.bar(x=grandes.index, y=grandes.values, text=grandes.values,
                 color=grandes.index, color_discrete_map=colores,
                 labels={"x": "Liga", "y": "Jugadores en el Mundial 2026"},
                 title=f"Jugadores del Mundial 2026 por gran liga "
                       f"({en_grandes} de {total}; {total - en_grandes} en otras ligas)")
    fig.update_layout(template="plotly_white", showlegend=False)
    fig.write_html(CARPETA_GRAFICOS / "4_ligas_mas_representadas.html")
    st.plotly_chart(fig)

    # --- Gráfico 4.2: reparto por selección (barras apiladas al 100 %) ---
    tabla = pd.crosstab(jugadores["seleccion_nacional"], jugadores["liga"],
                        normalize="index") * 100
    tabla = tabla.reindex(columns=orden_ligas, fill_value=0)
    tabla["grandes"] = 100 - tabla["Otras ligas"]
    tabla = tabla.sort_values("grandes")
    fig = go.Figure()
    for liga in orden_ligas:
        fig.add_trace(go.Bar(y=tabla.index, x=tabla[liga], name=liga, orientation="h",
                             marker_color=colores[liga]))
    fig.update_layout(barmode="stack", template="plotly_white", height=1100,
                      title="Liga de los jugadores de cada selección (% de la plantilla)",
                      xaxis_title="% de jugadores", legend=dict(orientation="h", y=1.03))
    fig.write_html(CARPETA_GRAFICOS / "4_reparto_por_seleccion.html")
    st.plotly_chart(fig)

    st.write("Selecciones con más jugadores en las grandes ligas (%):")
    st.write(tabla["grandes"].sort_values(ascending=False).head(5).round(1))
    st.write("Selecciones sin ningún jugador en las grandes ligas:",
          (tabla["grandes"] == 0).sum())

    # --- Gráfico 4.3: comparación con los Mundiales de 2018 y 2022 ---
    historico = pd.DataFrame({
        "mundial": ["2018", "2022", "2026"],
        "selecciones": [32, 32, 48],
        "jugadores": [736, 831, total],
        "en_grandes": [385, 417, en_grandes],
    })
    historico["porcentaje"] = (historico["en_grandes"] / historico["jugadores"] * 100).round(1)
    historico["etiqueta"] = (historico["porcentaje"].astype(str) + "% ("
                             + historico["en_grandes"].astype(str) + " de "
                             + historico["jugadores"].astype(str) + ")")
    st.write("Comparación con Mundiales anteriores:")
    st.write(historico.drop(columns="etiqueta"))

    fig = px.bar(historico, x="mundial", y="porcentaje", text="etiqueta",
                 labels={"mundial": "Mundial", "porcentaje": "% de jugadores en las 5 grandes ligas"},
                 title="¿Ha cambiado el peso de las 5 grandes ligas al ampliar a 48 selecciones?")
    fig.update_traces(marker_color=["#9db4cc", "#9db4cc", "#1f4e79"], textposition="outside")
    fig.update_layout(template="plotly_white", yaxis_range=[0, 70])
    fig.write_html(CARPETA_GRAFICOS / "4_comparacion_mundiales.html")
    st.plotly_chart(fig)

    st.subheader("Conclusiones")
    st.write(f"- En 2026 el {pct_2026:.1f}% de los jugadores juega en las 5 grandes ligas, "
          f"frente al {historico['porcentaje'][1]}% de 2022 y el "
          f"{historico['porcentaje'][0]}% de 2018.")
    st.write(f"- En números absolutos hay {en_grandes - 417:+d} jugadores de las grandes "
          f"ligas respecto a 2022 (con {total - 831:+d} jugadores totales).")
    if pct_2026 < historico["porcentaje"][1]:
        st.write("- El porcentaje baja: las 16 selecciones nuevas aportan sobre todo "
              "jugadores de otras ligas.")
    else:
        st.write("- El porcentaje no baja: la ampliación no ha diluido el peso de las grandes ligas.")
    st.write(f"- La liga más representada es {grandes.index[0]} con {grandes.iloc[0]} jugadores.")


# =====================================================================
# APARTADOS 5 Y 6: COORDENADAS DE LOS ESTADIOS (OpenStreetMap)
# =====================================================================
# APARTADO 5: ANÁLISIS DE LA DOCUMENTACIÓN DE OPENSTREETMAP
# - La API v0.6 (wiki.openstreetmap.org/wiki/API_v0.6) sirve para leer y
#   editar elementos del mapa (nodos, vías, relaciones) por su
#   identificador, pero NO permite buscar un lugar por su nombre.
# - Para pasar de un nombre ("MetLife Stadium") a coordenadas, el propio
#   OpenStreetMap ofrece Nominatim, su buscador oficial (es el que usa
#   la caja de búsqueda de openstreetmap.org):
#     URL base:   https://nominatim.openstreetmap.org
#     Endpoint:   /search
#     Parámetros: q (texto a buscar), format=json, limit=1
#     Respuesta:  lista JSON; cada resultado trae "lat", "lon" y "display_name"
#     Acceso:     sin clave, pero es obligatorio enviar un User-Agent
#     Límites:    como máximo 1 petición por segundo
#
# APARTADO 6: SCRIPT QUE OBTIENE LATITUD Y LONGITUD DE LOS ESTADIOS
# Partimos de un fichero Excel con los nombres de los estadios
# (estadios_mundial2026.xlsx, creado a partir de partidosWC26.xlsx) y
# consultamos cada uno. El resultado se guarda en coordenadas_estadios.xlsx.
# Si ese archivo ya existe se lee directamente: así Streamlit no repite
# las consultas cada vez que se mueve un selector.
URL_OSM = "https://nominatim.openstreetmap.org/search"
CABECERAS_OSM = {"User-Agent": "proyecto-mundial2026/1.0 (docencia, Comillas ICAI)"}

# partidosWC26.xlsx se carga una sola vez y se usa en los apartados 6 y 7.
partidos = pd.read_excel(EXCEL_PARTIDOS)
EXCEL_ESTADIOS = CARPETA / "estadios_mundial2026.xlsx"


def buscar_coordenadas(texto):
    """Devuelve (latitud, longitud) del primer resultado, o (None, None)."""
    try:
        # Sin la sesión de football-data: así su token no viaja a otro servidor.
        r = requests.get(URL_OSM, params={"q": texto, "format": "json", "limit": 1},
                         headers=CABECERAS_OSM, timeout=10)
        r.raise_for_status()
        resultados = r.json()
    except requests.exceptions.RequestException as e:
        st.write("Fallo en OpenStreetMap con", texto, "->", e)
        resultados = []
    finally:
        time.sleep(1.1)   # política de Nominatim: 1 petición por segundo
    if not resultados:
        return None, None
    latitud = float(resultados[0]["lat"])
    longitud = float(resultados[0]["lon"])
    # Control de valores anómalos: los estadios están en Norteamérica.
    if not (10 <= latitud <= 60 and -130 <= longitud <= -60):
        return None, None
    return latitud, longitud


if EXCEL_COORDENADAS.is_file():
    coordenadas = pd.read_excel(EXCEL_COORDENADAS)
else:
    # Fichero Excel de partida: un estadio por fila, con su ciudad y país.
    estadios = (partidos[["estadio", "ciudad_partido", "pais_partido"]]
                .drop_duplicates("estadio").reset_index(drop=True))
    estadios.to_excel(EXCEL_ESTADIOS, index=False)
    estadios = pd.read_excel(EXCEL_ESTADIOS)

    filas = []
    for _, fila in estadios.iterrows():
        # 1º intento: estadio + ciudad + país (lo más preciso).
        texto = f"{fila['estadio']}, {fila['ciudad_partido']}, {fila['pais_partido']}"
        latitud, longitud = buscar_coordenadas(texto)
        precision = "estadio"
        # 2º intento: solo el nombre del estadio.
        if latitud is None:
            latitud, longitud = buscar_coordenadas(fila["estadio"])
        # 3º intento: la ciudad. Es una aproximación y se indica en la tabla.
        if latitud is None:
            latitud, longitud = buscar_coordenadas(
                f"{fila['ciudad_partido']}, {fila['pais_partido']}")
            precision = "ciudad (aproximada)"
        if latitud is None:
            precision = "No disponible"
        filas.append({"estadio": fila["estadio"], "ciudad": fila["ciudad_partido"],
                      "latitud": latitud, "longitud": longitud, "precision": precision})

    coordenadas = pd.DataFrame(filas)
    coordenadas["extraido_en"] = datetime.now().isoformat(timespec="seconds")
    coordenadas.to_excel(EXCEL_COORDENADAS, index=False)

st.header("APARTADOS 5 Y 6: COORDENADAS DE LOS ESTADIOS")
st.dataframe(coordenadas, hide_index=True)


# =====================================================================
# APARTADO 7: MAPA INTERACTIVO DE LOS ESTADIOS
# =====================================================================
# Burbuja por estadio: el tamaño depende de los partidos jugados y el
# color de los goles marcados. Las coordenadas vienen del apartado 6.
st.header("APARTADO 7: ESTADIOS DEL MUNDIAL 2026")


# Goles marcados en cada partido. La tanda de penaltis va aparte.
partidos["goles_partido"] = partidos["marcador_local"] + partidos["marcador_visitante"]

rondas = ["Todas las rondas", "grupos", "dieciseisavos", "octavos",
          "cuartos", "semifinal", "tercer puesto", "final"]
ronda_elegida = st.selectbox("Elige una ronda", rondas)

if ronda_elegida == "Todas las rondas":
    partidos_ronda = partidos
else:
    partidos_ronda = partidos.loc[partidos["ronda"] == ronda_elegida]

# Una fila por estadio con sus partidos y goles en la ronda elegida.
resumen = partidos_ronda.groupby("estadio", as_index=False).agg(
    partidos_jugados=("estadio", "size"),
    goles_marcados=("goles_partido", "sum"),
)

st.metric("Partidos en esta selección", int(resumen["partidos_jugados"].sum()))
st.dataframe(resumen, hide_index=True)

# how="left" para no perder en silencio los estadios cuyo nombre no
# coincide entre los dos Excel: se avisa de cuáles faltan.
datos_mapa = resumen.merge(coordenadas[["estadio", "latitud", "longitud"]], on="estadio", how="left", validate="one_to_one")
sin_coordenadas = datos_mapa["latitud"].isna()
if sin_coordenadas.any():
    st.warning("Estadios sin coordenadas: " + ", ".join(datos_mapa.loc[sin_coordenadas, "estadio"]))
datos_mapa = datos_mapa.dropna(subset=["latitud", "longitud"])

mapa = px.scatter_geo(
    datos_mapa,
    lat="latitud",
    lon="longitud",
    size="partidos_jugados",
    color="goles_marcados",
    hover_name="estadio",
    hover_data={"partidos_jugados": True, "goles_marcados": True,
                "latitud": False, "longitud": False},
    scope="north america",
    labels={"partidos_jugados": "Partidos jugados", "goles_marcados": "Goles marcados"},
    title=f"Partidos y goles por estadio ({ronda_elegida})",
)
st.plotly_chart(mapa)
