# Mundial2026-VisualizacionDatos.
# Proyecto Colaborativo – Mundial 2026

**Asignatura:** Adquisición y Visualización de Datos  
**Grado:** Ingeniería Matemática e Inteligencia Artificial  
**Universidad:** ICAI – Universidad Pontificia Comillas  
**Curso académico:** 2026/2027  
**Grupo:** 6

## 1. Objetivo del proyecto

El objetivo de este proyecto es realizar un análisis del Mundial de Fútbol 2026 mediante técnicas de adquisición, limpieza, tratamiento y visualización de datos.

A partir de diferentes conjuntos de datos sobre los partidos, jugadores y eventos del Mundial, se busca obtener conclusiones relevantes sobre la competición y complementar la información disponible mediante consultas a APIs externas.

## 2. Desarrollo del proyecto

### Bloque 1. Limpieza y tratamiento de datos

En este bloque se realiza la carga, exploración y limpieza de los conjuntos de datos originales mediante Python y Pandas.

Se lleva a cabo el tratamiento de valores duplicados, nulos y anómalos, la transformación de formatos y la imputación de datos faltantes.

Como resultado se generan tres archivos Excel:

- `partidosWC26.xlsx`: información de los partidos.
- `eventosWC26.xlsx`: información de los eventos.
- `jugadoresWC2026.xlsx`: información y estadísticas de los jugadores.

### Bloque 2. Análisis y visualización de datos

A partir de los datos obtenidos en el Bloque 1, se desarrollan tres análisis mediante Streamlit y Plotly:

- Análisis 1: ventanas de partidos.
- Análisis 2: rendimiento de jugadores clave.
- Análisis 3: impacto arbitral.

Las visualizaciones permiten explorar los datos mediante gráficos interactivos y diferentes filtros.

### Bloque 3. Cuadro de mando

En este bloque se desarrolla un cuadro de mando mediante Power BI que permite analizar la actuación de las selecciones participantes en el Mundial.

Se incluyen estadísticas de los jugadores, resultados de los partidos y diferentes indicadores de rendimiento.

### Bloque 4. Adquisición de datos mediante APIs

En este bloque se complementan los conjuntos de datos anteriores mediante la consulta a dos servicios externos:

- **API-Football:** obtención de la fecha de nacimiento, altura y peso de los jugadores, y análisis de la distribución de sus fechas de nacimiento.
- **OpenStreetMap:** obtención de las coordenadas geográficas de los estadios del Mundial.

Además, se desarrollará un mapa interactivo mediante Streamlit y Plotly que permita visualizar los estadios en función del número de partidos disputados y goles marcados, con posibilidad de filtrar por ronda de la competición.

Este bloque se encuentra pendiente de completar e integrar.

## 3. Tecnologías y herramientas utilizadas

- Python
- Pandas
- NumPy
- OpenPyXL
- Requests
- Streamlit
- Plotly
- Power BI
- Git y GitHub

## 4. Instalación de dependencias

Para ejecutar los scripts de Python es necesario disponer de Python 3 e instalar las librerías correspondientes.

```bash
pip install pandas numpy openpyxl requests streamlit plotly
```

## 5. Instrucciones de ejecución

### Bloque 1

Los archivos CSV originales deben estar situados en la carpeta `datasetsWC26`, junto al script `bloque1.py`.

Para ejecutar el código:

```bash
python bloque1.py
```

El script genera los archivos Excel que se utilizan como fuente de datos en los bloques posteriores.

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

El Análisis 2 se ejecutará de la misma manera, utilizando el nombre correspondiente a su archivo Python.

### Bloque 3

Abrir el archivo `.pbix` correspondiente mediante Power BI Desktop.

En caso necesario, actualizar las rutas de los archivos Excel utilizados como fuentes de datos.

### Bloque 4

Las instrucciones definitivas de ejecución se incorporarán una vez completada la integración de los scripts.

Para las consultas a API-Football será necesario disponer de una clave de acceso. Esta clave no deberá incluirse directamente en el código ni publicarse en el repositorio.

Las consultas al servicio de geocodificación público de OpenStreetMap no requieren una clave de acceso y deberán respetar sus condiciones y límites de uso.

## 6. Organización del trabajo colaborativo

El proyecto se desarrolla mediante un repositorio compartido de GitHub.

Se utilizan ramas y commits para organizar las aportaciones de los integrantes del grupo, mantener un control de versiones y facilitar la integración de las distintas partes del proyecto.

## 7. Fuentes de datos y documentación

- Conjuntos de datos del Mundial 2026 proporcionados en la asignatura.
- API-Football: https://www.api-football.com/
- Documentación de API-Football: https://www.api-football.com/documentation-v3
- OpenStreetMap: https://www.openstreetmap.org/
- Documentación de OpenStreetMap: https://wiki.openstreetmap.org/wiki/API_v0.6
- Pandas: https://pandas.pydata.org/
- Streamlit: https://docs.streamlit.io/
- Plotly: https://plotly.com/python/

Datos geográficos © colaboradores de OpenStreetMap.

