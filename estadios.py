# BLOQUE 4 - LOCALIZACION GEOGRAFICA DE ESTADIOS
# APARTADO 5: ANALISIS DE LA API DE OPENSTREETMAP

# OpenStreetMap (OSM) es un proyecto colaborativo que proporciona
# datos geograficos de lugares de todo el mundo.
#
# El objetivo de este apartado es estudiar como obtener la latitud
# y la longitud de los estadios del Mundial 2026 mediante una API.
#
# Aunque la API v0.6 de OpenStreetMap permite acceder a los
# elementos de su base de datos geografica, para buscar lugares
# a partir de su nombre utilizaremos Nominatim.
#
# Nominatim es un servicio de geocodificacion que utiliza los
# datos de OpenStreetMap para obtener coordenadas a partir
# de nombres de lugares o direcciones.


# 1. URL BASE Y ENDPOINT
#
# URL base: https://nominatim.openstreetmap.org
# Endpoint: /search
#
# Este endpoint permite buscar un lugar a partir de su nombre
# y de otros datos que faciliten su identificacion.


# 2. METODO HTTP
#
# Se utiliza el metodo GET, ya que solo queremos consultar
# informacion sin modificar los datos del servidor.
#
# Las peticiones se realizaran mediante la libreria requests
# de Python, utilizando requests.get().


# 3. PARAMETROS DE LA CONSULTA
#
# q: texto que contiene el nombre del estadio, ciudad y pais.
#
# format: formato de la respuesta. Utilizaremos jsonv2.
#
# limit: numero maximo de resultados que devuelve la consulta.
#
# addressdetails: permite obtener informacion adicional
# sobre la direccion del lugar.
#
# countrycodes: permite restringir la busqueda a un pais.
# Los codigos correspondientes son us, ca y mx.
#
# Utilizar el nombre del estadio junto con su ciudad y pais
# permite reducir la ambiguedad de las busquedas.


# 4. FORMATO DE LA RESPUESTA
#
# La API devuelve una lista de resultados en formato JSON.
# Cada resultado contiene distintos campos, entre ellos:
#
# lat: latitud del lugar.
# lon: longitud del lugar.
# display_name: nombre completo del lugar encontrado.
# category: categoria del elemento geografico.
# type: tipo de elemento geografico.
#
# Las coordenadas se reciben como cadenas de texto y se
# convertiran a valores numericos mediante float().
#
# Posteriormente, se almacenaran en un DataFrame de Pandas
# utilizando las columnas latitud y longitud.
#
# No se seleccionara automaticamente el primer resultado sin
# comprobar que corresponde al estadio buscado.


# 5. AUTENTICACION
#
# El servicio publico de Nominatim no requiere registro
# ni una clave de acceso (API-KEY).
#
# Sin embargo, es obligatorio identificar la aplicacion
# mediante una cabecera HTTP User-Agent propia.


# 6. LIMITES Y CONDICIONES DE USO
#
# El servicio publico permite como maximo una peticion
# por segundo.
#
# Para respetar este limite, se introducira una pausa entre
# las consultas mediante la libreria time.
#
# Se consultara cada estadio sin duplicados y se guardaran
# los resultados para evitar repetir peticiones innecesarias.
#
# Las consultas se realizaran de forma secuencial desde
# un unico ordenador, sin peticiones simultaneas.
#
# Los datos obtenidos deben incluir el reconocimiento
# a los colaboradores de OpenStreetMap.


# 7. TRATAMIENTO DE ERRORES
#
# Se utilizara timeout para evitar esperas indefinidas
# cuando el servidor no responda.
#
# Mediante raise_for_status() se comprobaran los posibles
# errores HTTP de las peticiones.
#
# Algunos codigos de estado relevantes son:
#
# 200: peticion realizada correctamente.
# 400: error en los parametros de la peticion.
# 403: acceso denegado.
# 429: exceso de peticiones.
# 500: error interno del servidor.
# 503: servicio temporalmente no disponible.
#
# Si se recibe un codigo 429, se detendran las consultas
# y se respetara el tiempo de espera indicado por el servidor.
#
# Tambien se comprobara si la respuesta JSON contiene
# resultados antes de acceder a sus elementos.
#
# Si no se encuentra un estadio, sus coordenadas se dejaran
# como valores nulos hasta que se pueda verificar su ubicacion.
# No se inventaran coordenadas.


# 8. DOCUMENTACION CONSULTADA
#
# API v0.6 de OpenStreetMap:
# https://wiki.openstreetmap.org/wiki/API_v0.6
#
# Documentacion de busqueda de Nominatim:
# https://nominatim.org/release-docs/latest/api/Search/
#
# Formato de las respuestas:
# https://nominatim.org/release-docs/latest/api/Output/
#
# Politica de uso:
# https://operations.osmfoundation.org/policies/nominatim/
#
# Datos geograficos:
# © OpenStreetMap contributors
# https://www.openstreetmap.org/copyright

# BLOQUE 4 - LOCALIZACION GEOGRAFICA DE ESTADIOS
# APARTADO 6: EXTRACCION DE COORDENADAS DE LOS ESTADIOS

import pandas as pd
import requests
import time
import re
import json
import unicodedata
from pathlib import Path


# 1. CARGAR LOS DATOS

# Los archivos se encuentran junto al script, como en el Bloque 1.
carpeta = Path(__file__).resolve().parent

partidos = pd.read_excel(carpeta / "partidosWC26.xlsx")

# Seleccionamos únicamente la información necesaria.
estadios = partidos[
    ["estadio", "ciudad_partido", "pais_partido"]
].copy()

# Eliminamos espacios innecesarios.
for columna in estadios.columns:
    estadios[columna] = estadios[columna].astype("string").str.strip()

# Eliminamos duplicados para no consultar varias veces el mismo estadio.
estadios = estadios.drop_duplicates().reset_index(drop=True)

print("\nLISTADO DE ESTADIOS:")
print(estadios.to_string(index=False))

print("\nNúmero de estadios:", len(estadios))


# 2. CONFIGURAR LA API

URL = "https://nominatim.openstreetmap.org/search"

# Identificamos nuestra aplicación ante el servidor.
HEADERS = {"User-Agent": "ICAI-IMAT-Grupo6-Mundial2026/1.0", "Accept": "application/json"}

# Códigos de los países anfitriones del Mundial.
codigos_paises = {
    "USA": "us",
    "US": "us",
    "UNITED STATES": "us",
    "UNITED STATES OF AMERICA": "us",
    "ESTADOS UNIDOS": "us",
    "EEUU": "us",
    "CANADA": "ca",
    "CANADÁ": "ca",
    "CA": "ca",
    "CAN": "ca",
    "MEXICO": "mx",
    "MÉXICO": "mx",
    "MX": "mx",
    "MEX": "mx"
}


# 3. GUARDAR LAS CONSULTAS REALIZADAS

# Almacenamos las respuestas de la API para evitar repetir peticiones.
ruta_cache = carpeta / "cache_estadios.json"

if ruta_cache.exists():
    with open(ruta_cache, "r", encoding="utf-8") as archivo:
        cache = json.load(archivo)
else:
    cache = {}


# 4. PREPARAR LOS NOMBRES DE LOS ESTADIOS

def nombres_busqueda(nombre):

    nombres = []

    # Algunos estadios tienen su nombre habitual entre paréntesis.
    # Ejemplo: Mexico City Stadium (Estadio Azteca).
    coincidencias = re.findall(r"\(([^)]+)\)", nombre)

    for coincidencia in coincidencias:
        nombres.append(coincidencia.strip())

    # Conservamos también el nombre sin los paréntesis.
    nombre_limpio = re.sub(r"\([^)]*\)", "", nombre).strip()

    nombres.append(nombre_limpio)

    # Eliminamos posibles nombres repetidos.
    return list(dict.fromkeys(nombres))


# Normalizamos los nombres para comparar textos con y sin tildes.
def normalizar(texto):

    texto = unicodedata.normalize("NFKD", str(texto))

    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter)
    )

    texto = re.sub(r"[^a-z0-9]+", " ", texto.lower())

    return texto.strip()


# 5. REALIZAR LAS CONSULTAS A LA API

def consultar_api(consulta, codigo_pais):

    clave = codigo_pais + "|" + consulta

    # Si la consulta ya está guardada, no volvemos a realizarla.
    if clave in cache:
        return cache[clave]

    parametros = {
        "q": consulta,
        "format": "jsonv2",
        "limit": 5,
        "addressdetails": 1,
        "namedetails": 1,
        "countrycodes": codigo_pais
    }

    # Respetamos el límite de una petición por segundo.
    time.sleep(1.2)

    respuesta = requests.get(
        URL,
        params=parametros,
        headers=HEADERS,
        timeout=15
    )

    # Comprobamos los errores HTTP.
    respuesta.raise_for_status()

    # Convertimos la respuesta JSON a una lista de Python.
    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError("Formato de respuesta inesperado")

    # Guardamos las respuestas, incluso si no contienen resultados.
    cache[clave] = datos

    with open(ruta_cache, "w", encoding="utf-8") as archivo:
        json.dump(cache, archivo, ensure_ascii=False, indent=4)

    return datos


# 6. COMPROBAR LOS RESULTADOS

def comprobar_estadio(resultado, nombre, codigo_pais):

    # Comprobamos que el resultado corresponde a un estadio.
    if resultado.get("type") != "stadium":
        return False

    direccion = resultado.get("address", {})

    # Comprobamos que pertenece al país correspondiente.
    if direccion.get("country_code") != codigo_pais:
        return False

    # Comparamos el nombre buscado con los nombres de OpenStreetMap.
    nombres = [resultado.get("name", "")]

    nombres.extend(
        resultado.get("namedetails", {}).values()
    )

    nombre_correcto = any(
        normalizar(nombre) == normalizar(alternativo)
        for alternativo in nombres
    )

    if not nombre_correcto:
        return False

    # Comprobamos que las coordenadas son numéricas y válidas.
    try:
        latitud = float(resultado["lat"])
        longitud = float(resultado["lon"])

        return (
            -90 <= latitud <= 90
            and -180 <= longitud <= 180
        )

    except (KeyError, ValueError, TypeError):
        return False


# 7. EXTRAER LAS COORDENADAS DE UN ESTADIO

def obtener_coordenadas(estadio, ciudad, pais):

    if pd.isna(estadio) or pd.isna(ciudad) or pd.isna(pais):
        return None, None, None, "Datos de origen incompletos"

    codigo_pais = codigos_paises.get(pais.upper())

    if codigo_pais is None:
        return None, None, None, "País no reconocido"

    nombres = nombres_busqueda(estadio)

    for nombre in nombres:

        # Buscamos primero incluyendo la ciudad.
        consulta = f"{nombre}, {ciudad}"

        resultados = consultar_api(consulta, codigo_pais)

        validos = [
            resultado for resultado in resultados
            if comprobar_estadio(resultado, nombre, codigo_pais)
        ]

        # Solo aceptamos automáticamente un resultado inequívoco.
        if len(validos) == 1:

            resultado = validos[0]

            return (
                float(resultado["lat"]),
                float(resultado["lon"]),
                resultado["display_name"],
                "Coordenadas obtenidas correctamente"
            )

    # No inventamos datos si la búsqueda no es concluyente.
    return None, None, None, "Revisión manual necesaria"


# 8. RECORRER TODOS LOS ESTADIOS

estadios["latitud"] = float("nan")
estadios["longitud"] = float("nan")
estadios["nombre_osm"] = ""
estadios["estado_consulta"] = "Pendiente"

for indice, fila in estadios.iterrows():

    print("\nConsultando:", fila["estadio"])

    try:

        latitud, longitud, nombre_osm, estado = obtener_coordenadas(
            fila["estadio"],
            fila["ciudad_partido"],
            fila["pais_partido"]
        )

        estadios.loc[indice, "latitud"] = latitud
        estadios.loc[indice, "longitud"] = longitud
        estadios.loc[indice, "nombre_osm"] = nombre_osm
        estadios.loc[indice, "estado_consulta"] = estado

        print("Latitud:", latitud)
        print("Longitud:", longitud)
        print("Estado:", estado)

    except requests.exceptions.HTTPError as error:

        estadios.loc[indice, "estado_consulta"] = str(error)

        print("Error HTTP:", error)

        # Detenemos las consultas ante restricciones de acceso.
        if error.response.status_code in [403, 429]:

            print("Consultas detenidas por restricciones de la API.")
            print("Retry-After:", error.response.headers.get("Retry-After"))
            break

    except (requests.exceptions.RequestException, ValueError) as error:

        estadios.loc[indice, "estado_consulta"] = str(error)

        print("Error en la consulta:", error)


# 9. COMPROBAR LOS RESULTADOS OBTENIDOS

print("\nTABLA FINAL DE ESTADIOS:")
print(estadios.to_string(index=False))

encontrados = estadios[
    estadios["latitud"].notna()
    & estadios["longitud"].notna()
]

pendientes = estadios[
    estadios["latitud"].isna()
    | estadios["longitud"].isna()
]

print("\nRESUMEN DE LA EXTRACCION")
print("Número total de estadios:", len(estadios))
print("Estadios con coordenadas:", len(encontrados))
print("Estadios sin coordenadas:", len(pendientes))

if not pendientes.empty:

    print("\nESTADIOS PENDIENTES DE REVISAR:")

    print(
        pendientes[
            ["estadio", "ciudad_partido", "estado_consulta"]
        ].to_string(index=False)
    )


# 10. EXPORTAR LOS RESULTADOS A EXCEL

ruta_excel = carpeta / "coordenadas_estadios.xlsx"

estadios.to_excel(
    ruta_excel,
    sheet_name="Estadios",
    index=False
)

print("\nExcel generado en:")
print(ruta_excel)

# Fuente de los datos geográficos:
# © OpenStreetMap contributors
# https://www.openstreetmap.org/copyright