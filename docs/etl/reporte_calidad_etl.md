# Reporte de calidad del ETL — antes y después

Ejecución: 2026-12-08T18:47:57+00:00

## Antes (RAW, 69,560,964 filas, 129 meses)
| Hallazgo | Registros | % |
|---|---|---|
| Duplicados por clave natural | 4 | 0.00 % |
| Cancelado y desviado a la vez | 13 | 0.00 % |
| Duración programada ≤ 0 | 29 | 0.00 % |
| Operados sin retraso de llegada | 356 | 0.00 % |
| Retraso > 24 h | 3,559 | 0.01 % |
| Valores no convertibles a número o fecha | 0 | — |
| Horas en UTC o fecha de llegada | no existen | — |

**Campos vacíos en RAW** (la mayoría son nulos estructurales: causas solo existen si el vuelo llegó con ≥ 15 min; datos de desvío solo en desviados):

| Columna | Vacíos | % |
|---|---|---|
| DivArrDelay | 69,409,909 | 99.78 % |
| DivDistance | 69,389,325 | 99.75 % |
| DivReachedDest | 69,389,312 | 99.75 % |
| Div1Airport | 69,382,013 | 99.74 % |
| LongestAddGTime | 69,102,105 | 99.34 % |
| TotalAddGTime | 69,102,102 | 99.34 % |
| FirstDepTime | 69,102,036 | 99.34 % |
| CancellationCode | 68,199,643 | 98.04 % |
| CarrierDelay | 56,420,834 | 81.11 % |
| WeatherDelay | 56,420,834 | 81.11 % |
| NASDelay | 56,420,834 | 81.11 % |
| SecurityDelay | 56,420,834 | 81.11 % |
| LateAircraftDelay | 56,420,834 | 81.11 % |
| ArrDelay | 1,533,316 | 2.20 % |
| ArrDelayMinutes | 1,533,316 | 2.20 % |
| ArrDel15 | 1,533,316 | 2.20 % |
| ArrivalDelayGroups | 1,533,316 | 2.20 % |
| ActualElapsedTime | 1,532,967 | 2.20 % |
| AirTime | 1,532,967 | 2.20 % |
| WheelsOn | 1,381,935 | 1.99 % |
| TaxiIn | 1,381,935 | 1.99 % |
| ArrTime | 1,381,908 | 1.99 % |
| TaxiOut | 1,354,285 | 1.95 % |
| WheelsOff | 1,354,281 | 1.95 % |
| DepDelay | 1,325,698 | 1.91 % |
| DepDelayMinutes | 1,325,698 | 1.91 % |
| DepDel15 | 1,325,698 | 1.91 % |
| DepartureDelayGroups | 1,325,698 | 1.91 % |
| DepTime | 1,323,357 | 1.90 % |
| Tail_Number | 325,939 | 0.47 % |
| CRSElapsedTime | 174 | 0.00 % |
| DivAirportLandings | 100 | 0.00 % |
| Flight_Number_Reporting_Airline | 1 | 0.00 % |

## Después (CLEAN, 69,560,947 filas, 110 columnas)
**Cuarentena: 17 filas (0.00 %)**

| Motivo | Filas |
|---|---|
| C05 cancelado y desviado a la vez | 13 |
| duplicado por clave natural | 4 |

| Estado del vuelo | Vuelos | % |
|---|---|---|
| a_tiempo | 54,887,511 | 78.91 % |
| retrasado | 13,140,135 | 18.89 % |
| cancelado | 1,361,307 | 1.96 % |
| desviado | 171,638 | 0.25 % |
| sin_dato | 356 | 0.00 % |

| Bandera de calidad (registro conservado) | Vuelos |
|---|---|
| `f_duracion_prog_invalida` | 29 |
| `f_tiempos_invalidos` | 0 |
| `f_sin_retraso_llegada` | 356 |
| `f_retraso_extremo` | 3,559 |
| `f_causas_inconsistentes` | 167 |
| `f_cancelado_con_salida` | 37,956 |
| `f_horario_prog_imposible` | 2 |
| `f_llegada_prog_no_coincide` | 2,830 |
| `f_salida_real_no_coincide` | 298 |

- Cobertura de clima en el origen: **99.673 %**; en el destino: **99.673 %**.
- Puntualidad global (llegada < 15 min sobre vuelos con dato): **80.68 %**.

## Pruebas automáticas
| ID | Prueba | Fallan | Tolerancia | Resultado |
|---|---|---|---|---|
| T01 | Balance de filas: RAW = CLEAN + cuarentena | 0 | 0 | **PASS** |
| T02 | flight_id único y no nulo | 0 | 0 | **PASS** |
| T03 | Clave natural única (fecha, aerolínea, vuelo, origen, destino, hora programada) | 0 | 0 | **PASS** |
| T04 | Claves obligatorias sin nulos (fecha_id, airline_id, origen, destino) | 0 | 0 | **PASS** |
| T05 | Integridad: airline_id existe en ref_aerolineas | 0 | 0 | **PASS** |
| T06 | Integridad: aeropuertos de origen y destino existen en ref_aeropuertos | 0 | 0 | **PASS** |
| T07 | Integridad: fecha_id existe en ref_fechas | 0 | 0 | **PASS** |
| T08 | Fechas dentro del periodo 2016-01-01 a 2026-09-30 | 0 | 0 | **PASS** |
| T09 | estado_vuelo y categoria_retraso sin nulos y en su dominio | 0 | 0 | **PASS** |
| T10 | retraso_15 coherente con retraso_llegada_min >= 15 | 0 | 0 | **PASS** |
| T11 | retraso_total_min no negativo y nulo solo en cancelados/desviados | 0 | 0 | **PASS** |
| T12 | Cancelados con código de cancelación | 0 | 0 | **PASS** |
| T13 | Llegada programada UTC posterior a la salida programada UTC (o NULL por horario imposible marcado) | 0 | 0 | **PASS** |
| T14 | Distancia positiva y duración programada positiva o nula | 0 | 0 | **PASS** |
| T15 | Hora local de llegada reconstruida coincide con la BTS (≤ 0.5 % de diferencias) | 2,830 | 347,804 | **PASS** |
| T16 | Cobertura de clima en el origen ≥ 98 % | 227,241 | 1,391,218 | **PASS** |
| T17 | Ningún mes pierde más del 2 % de sus filas | 0 | 0 | **PASS** |
| T18 | Sin duplicados exactos en CLEAN | 0 | 0 | **PASS** |
| T19 | Causas de retraso suman el retraso de llegada en vuelos retrasados (aviso) | 167 | 69,560 | **PASS** |
