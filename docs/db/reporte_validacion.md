# Reporte de validación de la base de datos

Generado por `db/validar.py` el 2026-12-11 05:56 UTC. Filas en `dw.fact_flights`: **51,915,166**.

Resultado: **21 OK · 0 con falla · 0 con advertencia** de 21 pruebas.

| Código | Prueba | Severidad | Casos | Resultado |
|---|---|---|---:|---|
| V01 | Filas cargadas = filas del Parquet (por año) | error | 0 | OK |
| V02 | Llave primaria de fact_flights declarada | error | 0 | OK |
| V03 | flight_id único en toda la tabla de hechos | error | 0 | OK |
| V04 | Las 10 llaves foráneas están declaradas | error | 0 | OK |
| V05 | Claves obligatorias sin nulos (fecha, aerolínea, origen, destino) | error | 0 | OK |
| V06 | Integridad: fecha_id existe en dim_fecha | error | 0 | OK |
| V07 | Integridad: airline_id existe en dim_airline | error | 0 | OK |
| V08 | Integridad: aeropuerto de origen existe en dim_airport | error | 0 | OK |
| V09 | Integridad: aeropuerto de destino existe en dim_airport | error | 0 | OK |
| V10 | Integridad: lookups BTS (distancia, bloques, grupos de retraso, cancelación) | error | 0 | OK |
| V11 | Fechas dentro del periodo 2016-01-01 a 2026-09-30 | error | 0 | OK |
| V12 | dim_fecha: fecha_id coincide con la fecha | error | 0 | OK |
| V13 | Cancelado ⇔ tiene código de cancelación | advertencia | 0 | OK |
| V14 | retraso_15 es NULL en cancelados y desviados | advertencia | 0 | OK |
| V15 | retraso_15 coincide con retraso_llegada_min >= 15 | advertencia | 0 | OK |
| V16 | estado_vuelo coherente con cancelado y retraso_15 | advertencia | 0 | OK |
| V17 | Distancia positiva | advertencia | 0 | OK |
| V18 | Llegada programada posterior a la salida (UTC) | advertencia | 0 | OK |
| V19 | Aeropuertos sin coordenadas (no aparecen en el mapa) | advertencia | 0 | OK |
| V20 | Cuadre con mart_mensual_aerolinea (vuelos, cancelados, desviados, retrasados) | error | 0 | OK |
| V21 | Cuadre con mart_mensual_aeropuerto (salidas, cancelados, salidas retrasadas) | error | 0 | OK |

## Filas por año (V01)

| Año | Filas en el Parquet | Filas en la base | ¿Cuadra? |
|---|---:|---:|---|
| 2017 | 5,674,605 | 5,674,605 | sí |
| 2018 | 7,206,194 | 7,206,194 | sí |
| 2019 | 7,422,037 | 7,422,037 | sí |
| 2020 | 4,688,354 | 4,688,354 | sí |
| 2021 | 5,995,397 | 5,995,397 | sí |
| 2023 | 6,847,899 | 6,847,899 | sí |
| 2024 | 7,079,061 | 7,079,061 | sí |
| 2025 | 7,001,619 | 7,001,619 | sí |

Las advertencias (V13-V19) señalan casos que vienen así de la fuente y que el ETL conservó con banderas `f_*`; no rompen la integridad del modelo.
