# EDA — Vuelos BTS 2016-2026 (Grupo 8 · Data Analyst: análisis exploratorio)

Análisis exploratorio del dataset `vuelos_limpios`, organizado según la fase de *Data Understanding* de CRISP-DM y los cuatro
objetivos del proyecto: aeropuertos con más retrasos (O1), desempeño de las aerolíneas (O2), patrones temporales (O3) e insumos para el modelo de `retraso_15` (O4).
Las consultas se hacen con DuckDB directo sobre los Parquet, así que no hace falta cargar los 69.6 M de vuelos en memoria.

## Ejecutar
```bash
pip install -r eda/requirements.txt
cd eda
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 0*.ipynb
```
Los notebooks se pueden correr en cualquier orden porque cada uno lee el dataset por su cuenta; el número solo marca el orden de lectura.
Requisitos: Python 3.10+, 16 GB de RAM recomendados (DuckDB usa hasta 8 GB) y unos 5 GB libres para el dataset.

## Datos
Los notebooks leen el dataset completo de `data/clean/vuelos_limpios/anio=AAAA/*.parquet` (no está en GitHub, pesa unos 4.1 GB).
Si se guarda en otra carpeta, se indica con una variable de entorno:
```bash
export EDA_DATOS_VUELOS=/ruta/a/vuelos_limpios
```
Si no encuentra el dataset, usa la muestra de julio 2025 (`data/clean/muestra/`) y lo avisa en la primera salida de cada notebook; en ese caso las cifras no son las del informe.
También usa `data/clean/ref/` (catálogos y OurAirports), `data/clima/clima_diario.parquet` y el diccionario de datos (lo lee el notebook 07).

## Notebooks
Todos tienen la misma forma: una celda con el objetivo y los datos que usa, el análisis por secciones y una celda final de hallazgos.

| Notebook | Qué hace | Objetivo | Tiempo |
|---|---|---|---|
| `01_perfil_y_calidad` | Volumen, periodo, tipos, nulos por columna, banderas `f_*`, cobertura del clima, registros descartados | Calidad | 15 s |
| `02_univariado_outliers` | Descriptivos, percentiles, atípicos por IQR, distribución del retraso, programado contra real | Calidad, O4 | 1 min |
| `03_temporal_estacionalidad` | Tendencia, mes, temporada, día de la semana, hora, festivos y calendario (`ref_fechas`, semana ISO) | O3 | 15 s |
| `04_aerolineas_aeropuertos` | Rankings brutos de aerolíneas, aeropuertos y rutas, mapa | O1, O2 | 10 s |
| `05_clima_y_causas` | Causas de retraso y cancelación, clima del día contra retraso, revisión de las banderas de clima | O3, O4 | 15 s |
| `06_comparaciones_controladas_y_pruebas` | Severidad y minutos, intervalos de Wilson, estabilidad de rankings, ajuste por mezcla (estandarización indirecta sin la propia unidad), comparación dentro de cada aeropuerto y de cada celda, lugar por año, eta² y épsilon², pruebas por día y mes (con IC y autocorrelación del residuo), causas en los aeropuertos con más retraso ajustado, clima con aeropuerto y mes controlados, línea base de AUC | O1 a O4 | 30 s |
| `07_correlaciones_y_variables_modelo` | Punto-biserial, V de Cramér, correlación de Spearman, fuga de información, partición temporal | O4 | 30 s |
| `08_catalogos_cobertura_y_cambios` | Catálogos `ref_*` y OurAirports, duplicados, registros sin correspondencia, cambios en el tiempo, representatividad y cobertura | Calidad | 30 s |

`config.py` es el módulo común: rutas, conexión a DuckDB con las vistas `vuelos`, `aeropuertos`, `aerolineas` y `clima`, `registrar_ref()` para los catálogos,
`vista_codigo_actual()` para agrupar aeropuertos por `airport_id` con su código actual, las expresiones SQL de las métricas (`PCT_RETRASO`, `PCT_PUNTUALIDAD`,
`METRICAS`, `MIN_RETRASO_POR_VUELO`), el intervalo de Wilson, el estilo de las gráficas y las funciones para guardar tablas y figuras.

## Salidas
`resultados/` guarda en CSV cada tabla de la que sale una cifra del informe (129 tablas) y `figuras/` las gráficas en PNG (57, más el mapa interactivo en HTML).
Los nombres empiezan con el número del notebook que los genera. El informe está en `docs/eda/informe_EDA.md`; el Anexo A lista los notebooks y el Anexo B reúne las gráficas complementarias.

## Definiciones
Retraso es llegar 15 minutos o más tarde (`retraso_15`); los porcentajes de retraso y puntualidad se calculan sobre los vuelos con dato, sin cancelados ni desviados.
Severidad: leve de 15 a 44 min, moderado de 45 a 119 y severo de 120 o más. Las comparaciones entre aeropuertos y aerolíneas excluyen 2020; 2026 llega hasta septiembre.

Notas sobre los datos y cómo se usan en el análisis están en `docs/eda/LEEME_eda_equipo.md`.
