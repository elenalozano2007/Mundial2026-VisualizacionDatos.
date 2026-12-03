# Mundial2026-VisualizacionDatos.

# Proyecto Colaborativo – Mundial 2026

**Asignatura:** Adquisición y Visualización de Datos  
**Grado:** Ingeniería Matemática e Inteligencia Artificial (IMAT)  
**Universidad:** ICAI – Universidad Pontificia Comillas  
**Curso académico:** 2026/2027  
**Grupo:** 6

## 1. Objetivo del proyecto

El objetivo de este proyecto es realizar un análisis del Mundial de Fútbol 2026 mediante técnicas de adquisición, limpieza, tratamiento y visualización de datos.

A partir de diferentes conjuntos de datos sobre los partidos, jugadores y eventos del Mundial, se busca obtener conclusiones relevantes sobre la competición y complementar la información disponible mediante consultas a APIs externas.

El proyecto se divide en cuatro bloques y se desarrolla de manera colaborativa mediante un repositorio compartido de GitHub.

## 2. Desarrollo del proyecto

### Bloque 1. Limpieza y tratamiento de datos

En este bloque se realiza la carga, exploración, limpieza y transformación de los conjuntos de datos originales mediante Python y Pandas.

Se aplican las siguientes técnicas:

- Exploración inicial de los conjuntos de datos.
- Selección y transformación de las variables de interés.
- Tratamiento de valores duplicados, nulos y anómalos.
- Homogeneización de formatos mediante expresiones regulares.
- Imputación de datos mediante la media, regresión e interpolación.
- Exportación de los resultados a archivos Excel.

El script `bloque1.py` genera los siguientes archivos:

- `partidosWC26.xlsx`: información de los partidos del Mundial.
- `eventosWC26.xlsx`: información de los eventos registrados durante los partidos.
- `jugadoresWC2026.xlsx`: información y estadísticas de los jugadores.

Estos archivos constituyen la fuente de datos principal de los bloques posteriores.

### Bloque 2. Análisis y visualización de datos

A partir de los datos obtenidos en el Bloque 1, se desarrollan tres análisis mediante Streamlit y Plotly.

**Análisis 1. Ventanas de partidos**

- Representación de los eventos a lo largo de los partidos.
- Mapa de calor de la distribución temporal de los eventos.
- Distribución de eventos a favor y en contra de cada selección.

**Análisis 2. Rendimiento de jugadores clave**

- Relación entre el valor de mercado y la calificación media.
- Comparación de jugadores mediante métricas de rendimiento.
- Análisis de los minutos jugados, valoración y rendimiento deportivo.

**Análisis 3. Impacto arbitral**

- Distribución del número de tarjetas por ronda.
- Cálculo del índice de intervención arbitral.
- Comparación del comportamiento de los árbitros durante la competición.

Las visualizaciones permiten explorar los datos mediante gráficos interactivos y diferentes filtros.

### Bloque 3. Cuadro de mando

En este bloque se desarrolla un cuadro de mando mediante Power BI que permite analizar la actuación de las selecciones participantes en el Mundial.

El cuadro de mando incluye información relativa a:

- Plantilla de jugadores.
- Victorias, empates y derrotas.
- Goles marcados y encajados.
- Calificación media de los jugadores.
- Actuación de las selecciones en los partidos disputados.

### Bloque 4. Adquisición de datos mediante APIs

En este bloque se complementan los conjuntos de datos anteriores mediante la consulta a servicios externos.

**Apartados 2, 3 y 4. Información de jugadores**

El objetivo de estos apartados es obtener información adicional de los jugadores mediante una API de fútbol y analizar la distribución de sus fechas de nacimiento.

Según el enunciado, se deben incorporar las siguientes variables al conjunto de datos original:

- Fecha de nacimiento.
- Altura.
- Peso.

La versión definitiva de estos apartados se encuentra pendiente de revisión e integración.

**Apartado 5. Análisis de la documentación de OpenStreetMap**

Se analiza la documentación de OpenStreetMap y del servicio de geocodificación Nominatim para determinar cómo obtener las coordenadas geográficas de los estadios.

Se estudian los siguientes elementos:

- URL base y endpoint de búsqueda.
- Método HTTP GET.
- Parámetros de las consultas.
- Formato de respuesta JSON.
- Cabeceras HTTP.
- Límites y condiciones de uso.
- Tratamiento de errores.

La documentación correspondiente se incluye mediante comentarios explicativos en el script `estadios.py`.

**Apartado 6. Extracción de las coordenadas geográficas**

El script `estadios.py` utiliza el archivo `partidosWC26.xlsx` para obtener los nombres, ciudades y países de los estadios del Mundial.

Mediante consultas a Nominatim se extraen la latitud y la longitud de cada estadio.

Para garantizar un tratamiento adecuado de los datos, se realizan las siguientes operaciones:

- Eliminación de estadios duplicados.
- Preparación de los nombres mediante expresiones regulares.
- Identificación de los países mediante sus códigos correspondientes.
- Validación de las respuestas de la API.
- Control de errores HTTP.
- Almacenamiento de las consultas realizadas.
- Exportación de las coordenadas a un archivo Excel.

Se respeta el límite de una petición por segundo establecido por el servicio público de Nominatim.

Como resultado de la ejecución, se han obtenido las coordenadas de los 16 estadios del Mundial, sin valores faltantes.

Las coordenadas se almacenan en `coordenadas_estadios.xlsx`, mientras que las respuestas de las consultas se conservan en `cache_estadios.json` para evitar peticiones innecesarias a la API.

**Apartado 7. Dashboard interactivo de los estadios**

El script `bloque4_partidos.py` combina los datos de los partidos con las coordenadas geográficas obtenidas en el apartado anterior.

Mediante Streamlit y Plotly se desarrolla un mapa interactivo de Norteamérica en el que:

- Cada burbuja representa un estadio.
- El tamaño de la burbuja representa el número de partidos disputados.
- El color representa el número de goles marcados.
- Un selector permite filtrar los resultados por ronda de la competición.

También se muestra una tabla resumen con los partidos disputados y los goles marcados en cada estadio.

Los goles correspondientes a las tandas de penaltis no se incluyen en el cálculo de goles marcados.

## 3. Tecnologías y herramientas utilizadas

- Python.
- Pandas.
- NumPy.
- OpenPyXL.
- Requests.
- Streamlit.
- Plotly.
- SciPy.
- Urllib3.
- Power BI.
- Git y GitHub.

## 4. Instalación de dependencias

Para ejecutar los scripts es necesario disponer de Python 3.

Las librerías externas necesarias se encuentran recogidas en el archivo `requirements.txt`.

Desde una terminal o Anaconda Prompt, acceder a la carpeta principal del proyecto y ejecutar:

```bash
pip install -r requirements.txt
```

Este comando permite instalar las dependencias del proyecto de manera conjunta.

## 5. Instrucciones de ejecución

### Bloque 1

Los archivos CSV originales deben estar situados en la carpeta `datasetsWC26`, junto al script `bloque1.py`.

Para ejecutar el código:

```bash
python bloque1.py
```

El script genera los tres archivos Excel que se utilizan como fuente de datos en los bloques posteriores.

### Bloque 2

Los archivos Excel generados en el Bloque 1 deben estar situados junto a los scripts de los análisis.

Para ejecutar el Análisis 1:

```bash
streamlit run analisis1.py
```

Para ejecutar el Análisis 3:

```bash
streamlit run Analisis3.py
```

El Análisis 2 se ejecuta mediante Streamlit, utilizando el nombre correspondiente a su archivo Python.

Los dashboards se visualizan desde el navegador web.

### Bloque 3

Abrir el archivo `.pbix` correspondiente mediante Power BI Desktop.

En caso necesario, actualizar las rutas de los archivos Excel utilizados como fuentes de datos.

### Bloque 4

**Extracción de información de jugadores**

Las instrucciones definitivas se incorporarán una vez revisados e integrados los apartados 2, 3 y 4.

Las claves de acceso a las APIs deberán mantenerse fuera del código y no publicarse en el repositorio de GitHub.

**Extracción de las coordenadas de los estadios**

Para ejecutar los apartados 5 y 6, es necesario disponer de los siguientes archivos en la misma carpeta:

- `estadios.py`
- `partidosWC26.xlsx`

Ejecutar:

```bash
python estadios.py
```

Como resultado se generan los archivos:

- `coordenadas_estadios.xlsx`
- `cache_estadios.json`

Las consultas al servicio público de Nominatim no requieren registro ni clave de acceso.

Si el archivo de caché ya existe, se reutilizan las respuestas almacenadas para evitar realizar nuevamente las mismas consultas.

**Visualización del mapa interactivo**

Para ejecutar el apartado 7, es necesario disponer de los siguientes archivos en la misma carpeta:

- `bloque4_partidos.py`
- `partidosWC26.xlsx`
- `coordenadas_estadios.xlsx`

Ejecutar:

```bash
streamlit run bloque4_partidos.py
```

El dashboard se abrirá en el navegador web. También se puede acceder mediante la siguiente dirección local:

http://localhost:8501

Para detener la aplicación, pulsar `Ctrl + C` en la terminal.

**Ejecución conjunta del Bloque 4**

Las instrucciones definitivas se actualizarán una vez integrados todos los apartados en el script final `bloque4.py`.

## 6. Archivos principales del repositorio

| Archivo o carpeta | Descripción |
|---|---|
| `datasetsWC26/` | Conjuntos de datos originales. |
| `bloque1.py` | Limpieza y tratamiento de datos. |
| `partidosWC26.xlsx` | Conjunto de datos de partidos. |
| `eventosWC26.xlsx` | Conjunto de datos de eventos. |
| `jugadoresWC2026.xlsx` | Conjunto de datos de jugadores. |
| `analisis1.py` | Análisis de ventanas de partidos. |
| `Analisis3.py` | Análisis del impacto arbitral. |
| `bloque4_jugadores.py` | Adquisición y análisis de información de jugadores. Pendiente de revisión. |
| `estadios.py` | Análisis de OpenStreetMap y extracción de coordenadas. |
| `coordenadas_estadios.xlsx` | Coordenadas geográficas de los estadios. |
| `cache_estadios.json` | Respuestas almacenadas de Nominatim. |
| `bloque4_partidos.py` | Dashboard interactivo de los estadios. |
| `requirements.txt` | Dependencias externas del proyecto. |
| `README.md` | Documentación e instrucciones de ejecución. |

## 7. Organización del trabajo colaborativo

El proyecto se desarrolla mediante un repositorio compartido de GitHub.

Se utilizan ramas y commits para organizar las aportaciones de los integrantes del grupo, mantener un control de versiones y facilitar la integración de las distintas partes del proyecto.

Cada integrante desarrolla sus apartados correspondientes y posteriormente se integran las diferentes contribuciones en la versión final del proyecto.

La integración definitiva del Bloque 4 permitirá disponer de un único script ejecutable que incluya la adquisición de datos mediante APIs, el procesamiento de la información y las visualizaciones requeridas.

## 8. Fuentes de datos y documentación

- Conjuntos de datos del Mundial 2026 proporcionados en la asignatura.
- API-Football: https://www.api-football.com/
- Documentación de API-Football: https://www.api-football.com/documentation-v3
- OpenStreetMap: https://www.openstreetmap.org/
- Documentación de OpenStreetMap: https://wiki.openstreetmap.org/wiki/API_v0.6
- Documentación de búsqueda de Nominatim: https://nominatim.org/release-docs/latest/api/Search/
- Formato de respuesta de Nominatim: https://nominatim.org/release-docs/latest/api/Output/
- Política de uso de Nominatim: https://operations.osmfoundation.org/policies/nominatim/
- Pandas: https://pandas.pydata.org/
- Requests: https://requests.readthedocs.io/
- Streamlit: https://docs.streamlit.io/
- Plotly: https://plotly.com/python/

Datos geográficos © OpenStreetMap contributors.

https://www.openstreetmap.org/copyright
