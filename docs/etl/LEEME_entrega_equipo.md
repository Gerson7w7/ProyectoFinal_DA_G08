# Entrega de Data Engineering (Extracción y ETL) — guía para el equipo

Dataset: vuelos de la BTS de enero de 2016 a septiembre de 2026 (2026 parcial), limpios e integrados con
referencias, zonas horarias, festivos y clima. Cifras y pruebas: `reporte_calidad_etl.md`.
Columnas: `diccionario_vuelos_limpios.md`. Reglas y linaje: `resumen_transformaciones_etl.md`.

## Descarga del dataset completo
El dataset final (`vuelos_limpios`, ≈ 4.1 GB) no está en GitHub. Está en Drive: **[vuelos_limpios (Google Drive)](https://drive.google.com/drive/folders/1Z41M_DIOibXy6aneXgYjWjf1KjwVF9qE?usp=drive_link)**.
Descarga la carpeta completa y colócala en `data/clean/vuelos_limpios/`, conservando las subcarpetas `anio=2016` … `anio=2026`.
Para empezar sin descargarla puedes usar las muestras de `data/clean/muestra/`.

## Qué hay y dónde
| Ruta | Contenido |
|---|---|
| `data/clean/vuelos_limpios/anio=AAAA/*.parquet` | **Dataset final**: una fila por vuelo (≈ 69.6 M filas, ≈ 4 GB) |
| `data/clean/ref/ref_aerolineas.parquet` | Aerolíneas (clave `airline_id` = DOT ID) |
| `data/clean/ref/ref_aeropuertos.parquet` | Aeropuertos (clave `airport_id` = ID de la BTS) con lat/lon, zona horaria y estación NOAA |
| `data/clean/ref/ref_fechas.parquet` | Calendario 2016-2026 (clave `fecha_id` = AAAAMMDD) con festivos y temporada |
| `data/clean/ref/ref_causas_cancelacion`, `ref_grupos_retraso`, `ref_grupos_distancia`, `ref_bloques_horarios` | Lookups de la BTS |
| `data/clean/cuarentena.parquet` | Filas excluidas y motivo |
| `data/marts/*.csv` | Agregados listos para Looker Studio |
| `data/clean/muestra/` | Muestra de un mes (Parquet) y 50 000 filas (CSV) para explorar rápido |
| `etl/` | Código reproducible (`python3 etl/run_etl.py`) |

Todos los archivos `ref_*` y los marts también están en CSV.

## Definiciones acordadas
- **Retrasado:** `retraso_15 = true` (llegada con 15 min o más). **Puntualidad** = vuelos con `retraso_15 = false` / vuelos con `retraso_15` no nulo (excluye cancelados, desviados y sin dato).
- **estado_vuelo:** a_tiempo · retrasado · cancelado · desviado · sin_dato.
- **categoria_retraso:** a_tiempo (<15) · leve (15-44) · moderado (45-119) · severo (≥120) · cancelado · desviado · sin_dato.
- **retraso_total_min:** minutos de retraso a la llegada con negativos = 0. En vuelos retrasados coincide con la suma de las 5 causas.
- Horas: `*_local` en la hora del aeropuerto y `*_utc` en UTC. `llegada_prog_local` ya trae la fecha correcta aunque el vuelo cruce la medianoche.

## Para cada rol
**DE – Base de datos (modelo en estrella).** Claves: `flight_id`, `airline_id`, `origin_airport_id`, `destination_airport_id`, `fecha_id`. Las dimensiones salen de `ref_aerolineas`, `ref_aeropuertos` y `ref_fechas`. La integridad referencial ya está probada (pruebas T05-T07). Carga directa de Parquet a Postgres con DuckDB:
```sql
INSTALL postgres; LOAD postgres;
ATTACH 'host=localhost port=5432 dbname=vuelos user=postgres password=***' AS pg (TYPE postgres);
INSERT INTO pg.public.fact_flights SELECT flight_id, airline_id, origin_airport_id, destination_airport_id, fecha_id, ...
FROM read_parquet('data/clean/vuelos_limpios/*/*.parquet', hive_partitioning = true);
```
Otra opción es exportar a CSV y usar `COPY`. Si no caben los 69.6 M en el contenedor, se pueden cargar algunos años, pero conviene documentar el filtro.

**BI Analyst.** Para Looker Studio, `data/marts/` trae KPI mensuales por aerolínea y por aeropuerto (con lat/lon para el mapa), distribución de categorías de retraso, histograma de retraso, hora × día y una serie diaria con festivos y clima. Programado vs. real: columnas `duracion_prog_promedio_min` y `duracion_real_promedio_min` del mart por aerolínea, o `salida_prog_*` y `salida_real_*` en el dataset.

**DA – EDA.** Empezar por la muestra y luego leer por año con `pd.read_parquet('data/clean/vuelos_limpios/anio=2025')` o con DuckDB sobre todo el dataset. Las banderas `f_*` marcan casos especiales que se conservaron; se pueden excluir si hace falta.

**DA – Modelado.** Objetivo: `retraso_15`. La columna **«¿Disponible antes de salir?»** del diccionario indica qué variables se pueden usar sin fuga de información. **No usar:** retraso de salida, rodajes, tiempos reales, causas, `estado_vuelo` ni `categoria_retraso`. El clima es el observado del día; se puede usar como aproximación del pronóstico, documentándolo. Para la partición temporal se sugiere entrenar con 2016-2023, validar con 2024 y probar con 2025-2026.

**Data Administrator.** Para el documento CRISP-DM (Data Understanding y Data Preparation) sirven `resumen_transformaciones_etl.md`, `reporte_calidad_etl.md`, `diccionario_vuelos_limpios.md` y los manifiestos (`data/raw/_manifiesto_vuelos.csv`, `data/ref/_manifiesto_referencias.csv`).
