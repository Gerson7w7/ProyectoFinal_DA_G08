# Modelo en estrella — implementación física (PostgreSQL 16)

Rol: Data Engineering – Base de datos e infraestructura · Grupo 8 · Periodo 2016-01 a 2026-09

## Diagrama físico

![Diagrama físico del modelo en estrella](diagrama_modelo_estrella.svg)

El SVG se genera desde el SQL con `python db/diagrama.py`, así que siempre coincide con los scripts.
Vista simplificada (GitHub la dibuja automáticamente):

```mermaid
erDiagram
    fact_flights }o--|| dim_fecha : "fecha_id"
    fact_flights }o--|| dim_airline : "airline_id"
    fact_flights }o--|| dim_airport : "origin_airport_id"
    fact_flights }o--|| dim_airport : "destination_airport_id"
    fact_flights }o--o| dim_grupo_distancia : "grupo_distancia"
    fact_flights }o--o| dim_bloque_horario : "bloque_salida"
    fact_flights }o--o| dim_bloque_horario : "bloque_llegada"
    fact_flights }o--o| dim_grupo_retraso : "grupo_retraso_salida"
    fact_flights }o--o| dim_grupo_retraso : "grupo_retraso_llegada"
    fact_flights }o--o| dim_causa_cancelacion : "codigo_cancelacion"

    fact_flights {
        bigint flight_id PK
        integer fecha_id PK, FK
        integer airline_id FK
        integer origin_airport_id FK
        integer destination_airport_id FK
        integer retraso_salida_min
        integer retraso_llegada_min
        numeric distancia_millas
        varchar estado_vuelo
        boolean retraso_15
        boolean cancelado
    }
    dim_fecha {
        integer fecha_id PK
        date fecha
        smallint anio
        smallint mes
        boolean dia_festivo
        varchar temporada
    }
    dim_airline {
        integer airline_id PK
        varchar codigo
        text nombre
    }
    dim_airport {
        integer airport_id PK
        varchar codigo
        text ciudad
        numeric latitud
        numeric longitud
        text lat_lon
    }
```

## Tablas

| Tabla | Tipo | Filas | Llave | Fuente (`data/clean/ref/`) | Tabla BTS *Get Lookup Table* |
|---|---|---:|---|---|---|
| `fact_flights` | Hechos | ≈ 69.6 M | `(flight_id, fecha_id)` | `vuelos_limpios/anio=AAAA/*.parquet` | — |
| `dim_fecha` | Dimensión | 4 018 | `fecha_id` (AAAAMMDD) | `ref_fechas.csv` | L_MONTHS, L_QUARTERS, L_WEEKDAYS |
| `dim_airline` | Dimensión | 19 | `airline_id` (DOT ID) | `ref_aerolineas.csv` | L_AIRLINE_ID, L_UNIQUE_CARRIERS, L_CARRIER_HISTORY |
| `dim_airport` | Dimensión de rol (origen / destino) | 397 | `airport_id` (ID BTS) | `ref_aeropuertos.csv` | L_AIRPORT_ID, L_AIRPORT, L_CITY_MARKET_ID |
| `dim_causa_cancelacion` | Dimensión | 4 | `codigo_cancelacion` | `ref_causas_cancelacion.csv` | L_CANCELLATION |
| `dim_grupo_distancia` | Dimensión | 11 | `grupo_distancia` | `ref_grupos_distancia.csv` | L_DISTANCE_GROUP_250 |
| `dim_grupo_retraso` | Dimensión de rol (salida / llegada) | 15 | `grupo_retraso` | `ref_grupos_retraso.csv` | L_ONTIME_DELAY_GROUPS |
| `dim_bloque_horario` | Dimensión de rol (salida / llegada) | 19 | `bloque_horario` | `ref_bloques_horarios.csv` | L_DEPARRBLK |

Las 67 columnas de `fact_flights` se agrupan así (detalle en `db/sql/01_esquema.sql` y en el
diccionario `docs/etl/diccionario_vuelos_limpios.md`):

| Grupo | Columnas |
|---|---|
| Llaves (11) | `flight_id`, `fecha_id`, `airline_id`, `origin_airport_id`, `destination_airport_id`, `grupo_distancia`, `bloque_salida`, `bloque_llegada`, `grupo_retraso_salida`, `grupo_retraso_llegada`, `codigo_cancelacion` |
| Dimensiones degeneradas (3) | `numero_vuelo`, `matricula`, `ruta` |
| Horarios (8) | salida/llegada programada y real en hora local, salida/llegada programada en UTC, `hora_salida_prog`, `franja_horaria` |
| Medidas (18) | distancia (millas y km), duraciones, rodajes, `retraso_salida_min`, `retraso_llegada_min`, `retraso_total_min`, minutos por cada una de las 5 causas, desvíos y tiempo extra en puerta |
| Indicadores (8) | `salida_retrasada_15`, `retraso_15`, `cancelado`, `desviado`, `regreso_a_puerta`, `estado_vuelo`, `categoria_retraso`, `causa_principal_retraso` |
| Clima NOAA (10) | precipitación, nieve, temperatura, ráfaga y clima adverso en origen y destino |
| Banderas de calidad (9) | `f_*` del ETL (filas conservadas pero marcadas) |

Las columnas pedidas en el enunciado (`flight_id`, `airline_id`, `origin_airport_id`,
`destination_airport_id`, `fecha_id`, retraso de salida y de llegada, distancia y `estado_vuelo`) están todas.

## Decisiones de diseño

| Decisión | Motivo |
|---|---|
| **Granularidad: un vuelo programado** | Es la granularidad de la fuente. Permite cualquier agregación (aerolínea, aeropuerto, ruta, hora, día) sin perder detalle. |
| **Llaves naturales en las dimensiones** (DOT ID, ID de aeropuerto BTS, AAAAMMDD) | Son estables en la BTS y ya vienen en el dataset limpio. Usarlas evita una búsqueda de llave sustituta por cada una de las 69 M filas y hace la carga reproducible. |
| **Dimensiones de rol** | Un mismo `dim_airport` sirve como origen y destino. Lo mismo pasa con los bloques horarios y los grupos de retraso. Así no se duplican tablas. |
| **Lookups de la BTS como dimensiones** | Así lo pide el enunciado ("crear una dimensión con información de Get Lookup Table"). Agregan la descripción oficial a los códigos. |
| **Clima dentro de la tabla de hechos** | El clima depende del aeropuerto y del día. Para el destino depende del día de llegada, que puede ser distinto del día de salida. Guardarlo ya resuelto por vuelo evita uniones de dos columnas. |
| **Particionado por año** (`RANGE (fecha_id)`) | Cada año se recarga de forma idempotente con `TRUNCATE` de su partición. Las consultas filtradas por fecha solo leen los años necesarios. |
| **PK `(flight_id, fecha_id)`** | PostgreSQL exige que la PK de una tabla particionada incluya la llave de partición. La validación V03 comprueba además que `flight_id` sea único por sí solo. |
| **Índices B-tree** por aerolínea, origen y destino (+ fecha) y **BRIN** por fecha | Corresponden a los filtros del dashboard. Los datos se cargan ordenados por fecha, así que el BRIN ocupa pocos KB. |
| **Vistas materializadas de KPI** | `mv_kpi_aerolinea_mes` y `mv_kpi_aeropuerto_mes` usan las mismas fórmulas que los marts del ETL. Sirven para el dashboard y para validar que la base cuadre con los marts (V20-V21). |
| **Esquema `control`** | Guarda la bitácora de cargas, el historial de validaciones y las vistas de monitoreo, separados de los datos analíticos. |
| **Sin `archivo_origen` / `fila_origen`** | El linaje ya está en el Parquet, que se une por `flight_id`. Esas dos columnas ocuparían unos 4 GB más en la base. |

## Vistas

| Objeto | Uso |
|---|---|
| `dw.vw_vuelos` | Hechos con los nombres de aerolínea, aeropuertos, fecha y causas. Sirve para consultas ad hoc. |
| `dw.mv_kpi_aerolinea_mes` | Puntualidad, cancelación, retrasos y minutos por causa por aerolínea y mes. |
| `dw.mv_kpi_aeropuerto_mes` | KPI por aeropuerto de origen y mes, con `lat_lon` para el mapa de Looker Studio. |
| `control.vw_alertas` y otras `control.vw_*` | Monitoreo (ver [manual de operación](manual_operacion.md)). |

**Definición de puntualidad** (igual que en el ETL y en los marts): vuelos con `retraso_15 = false`
divididos entre los vuelos con `retraso_15` no nulo. No cuenta cancelados, desviados ni vuelos sin dato.
