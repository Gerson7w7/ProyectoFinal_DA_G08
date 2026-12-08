# Resumen de transformaciones ETL — Grupo 8 (2016-2026)

**Rol:** Data Engineering – Extracción y ETL · **Herramientas:** Python 3, DuckDB, Parquet · **Ejecución:** 2026-12-08T22:41:08+00:00

## 1. Fuentes
| Fuente | Contenido | Volumen | Acceso |
|---|---|---|---|
| BTS · Reporting Carrier On-Time Performance (1987-present) | Un registro por vuelo programado de aerolíneas de EE. UU. | 129 archivos mensuales (2016-01 a 2026-09), 69,560,964 filas | Archivos `PREZIP` mensuales de transtats.bts.gov |
| BTS · Get Lookup Table | 19 tablas de referencia (aerolíneas, aeropuertos, causas, grupos…) | ver `data/ref/_manifiesto_referencias.csv` | `Download_Lookup.asp` |
| OurAirports | Coordenadas de aeropuertos | 1 archivo | davidmegginson.github.io/ourairports-data |
| NOAA NCEI · GHCN-Daily | Clima diario por estación (lluvia, nieve, temperatura, viento, fenómenos) | estaciones de primer orden de cada aeropuerto | API `access/services/data/v1` |
| Librería `holidays` | Festivos federales de EE. UU. con día observado | 2016-2026 | Python |

2026 es parcial: la BTS publica con rezago y el último mes disponible al 08/12/2026 era septiembre (octubre devolvía 404).
Cada archivo descargado queda registrado con URL, fecha, tamaño, SHA-256 y filas (`data/raw/_manifiesto_vuelos.csv`, `data/ref/_manifiesto_referencias.csv`).

## 2. Arquitectura y linaje
```
BTS zip (mensual) ──01──► RAW Parquet (65 columnas, texto) ─┐
Lookups BTS ───────02──► data/ref/lookups/*.csv ────────────┤
OurAirports + timezonefinder ─03──► ref_aeropuertos (coordenadas, zona horaria, estación NOAA)
NOAA GHCN-Daily ───04──► clima_diario.parquet (aeropuerto × día)
Calendario + holidays ─05──► ref_fechas, ref_aerolineas, lookups traducidos
                     06 (SQL en DuckDB): 10 tipado → 20 duplicados → 30 validación → 40 fechas/UTC → 50 derivadas + clima → 60 publicación
                     07 pruebas de calidad · 08 diccionario · 09 esta documentación
Salida: data/clean/vuelos_limpios/anio=AAAA/*.parquet + cuarentena.parquet + ref/*.parquet + data/marts/*.csv
```
Cada fila limpia conserva `archivo_origen` y `fila_origen`, que apuntan al registro exacto del archivo de la BTS.
Todo el proceso es idempotente: se ejecuta con `python3 etl/run_etl.py` y produce el mismo resultado.

## 3. Conteos por paso
| Paso | Tabla | Filas | Cuarentena acumulada | Segundos |
|---|---|---|---|---|
| 10_staging_tipado.sql | stg_vuelos | 69,560,964 | 0 | 19.0 |
| 20_duplicados.sql | stg_dedup | 69,560,960 | 4 | 122.1 |
| 30_validacion.sql | stg_valid | 69,560,947 | 17 | 34.6 |
| 40_fechas_zonas_horarias.sql | stg_fechas | 69,560,947 | 17 | 26.5 |
| 50_derivadas_integracion.sql | vuelos_limpios | 69,560,947 | 17 | 442.2 |
| 60_publicar.sql | — | — | 17 | 395.3 |

**Balance:** RAW 69,560,964 = CLEAN 69,560,947 + cuarentena 17.

## 4. Reglas de limpieza
| Regla | Tema | Tratamiento | Acción |
|---|---|---|---|
| C01 | Tipado | Texto de la BTS a fecha, entero, decimal o booleano (`TRY_CAST`); lo no convertible queda NULL y se cuenta. | corregir |
| C02 | Duplicados | Exactos (huella de todas las columnas) → se conserva 1. Por clave natural (fecha, aerolínea, vuelo, origen, destino, hora programada) → se conserva el registro operado y el resto va a cuarentena. | cuarentena |
| C03 | Claves obligatorias | Sin fecha, aerolínea, origen o destino → cuarentena. | cuarentena |
| C04 | Zona horaria | Aeropuerto sin zona horaria (no se puede pasar a UTC) → cuarentena. | cuarentena |
| C05 | Estado contradictorio | Cancelado y desviado a la vez → cuarentena. | cuarentena |
| C06 | Distancia | Distancia nula o ≤ 0 → cuarentena. | cuarentena |
| C07 | Duración programada | `CRSElapsedTime` ≤ 0 → NULL + bandera. | corregir |
| C08 | Tiempos operativos | Rodaje o tiempo en aire negativos → NULL + bandera. | corregir |
| C09 | Retraso faltante | Vuelo operado sin retraso de llegada → se conserva con estado `sin_dato`. | conservar |
| C10 | Retraso extremo | Retraso > 24 h → se conserva con bandera (es un valor real posible). | conservar |
| C11 | Causas | Retrasado ≥ 15 min sin causas o con causas que no suman el retraso → bandera. | conservar |
| C12 | Regreso a puerta | Cancelado con hora de salida → bandera (regresó a puerta). | conservar |
| C14 | Horario imposible | Llegada programada no posterior a la salida → horas de llegada NULL + bandera. | corregir |
| C13 | Nulos estructurales | Retrasos y causas NULL en cancelados, o causas NULL en vuelos a tiempo: son correctos, no se imputan. | conservar |

## 5. Estandarización de fechas y zonas horarias
- La BTS publica horas **locales** en formato `hhmm` (1 a 2400) y una sola fecha (la de salida). No hay UTC ni fecha de llegada.
- Se asignó a cada aeropuerto su zona horaria IANA a partir de sus coordenadas (`timezonefinder`); así se respetan el horario de verano y los estados sin él (Arizona, Hawái).
- `salida_prog_utc` = fecha + `CRSDepTime` en la zona del origen (2400 = 00:00 del día siguiente).
- `llegada_prog_utc` = `salida_prog_utc` + `CRSElapsedTime`; su hora local en la zona del destino da la **fecha correcta de llegada** aunque el vuelo cruce la medianoche o husos horarios.
- Salidas y llegadas reales = programadas + retraso. Se verificó que la hora local reconstruida coincide con la de la BTS (prueba T15).

## 6. Columnas derivadas
`retraso_total_min`, `categoria_retraso`, `estado_vuelo`, `causa_principal_retraso`, `retraso_15` (objetivo del modelo), `semana_iso`, `trimestre`, `temporada`, `dia_festivo`, `nombre_festivo`, `ventana_festiva`, `hora_salida_prog`, `franja_horaria`, `ruta`, `distancia_km`, `minutos_recuperados_en_vuelo`, `regreso_a_puerta`, horas locales y UTC, y 18 columnas de clima (origen y destino). Definiciones completas en `diccionario_vuelos_limpios.md`.

## 7. Integración del clima
Cada aeropuerto se asoció con la estación GHCN de primer orden (ASOS del aeropuerto) más cercana, a 30 km o menos; si no había, con la estación más cercana con datos de lluvia y temperatura 2016-2026, a 50 km o menos. El clima del origen se une por el día local de salida y el del destino por el día local de llegada programada. La unión es 1 a 1: una estación por aeropuerto y una fila por estación y día, así que el número de vuelos no cambia (lo verifica la prueba T01).

## 8. Salidas para el equipo
| Archivo | Uso |
|---|---|
| `data/clean/vuelos_limpios/anio=AAAA/*.parquet` | Dataset final (una fila por vuelo); carga de `fact_flights` y modelado |
| `data/clean/ref/ref_aerolineas`, `ref_aeropuertos`, `ref_fechas` (+ lookups) | `dim_airline`, `dim_airport`, `dim_fecha` y dimensiones de apoyo |
| `data/clean/cuarentena.parquet` | Registros excluidos con su motivo |
| `data/marts/*.csv` | Tablas agregadas para Looker Studio |
| `docs/etl/diccionario_vuelos_limpios.md` | Diccionario de datos, incluida la disponibilidad antes de la salida |
