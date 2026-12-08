# Diccionario de datos — `vuelos_limpios`

Una fila por vuelo programado (BTS Reporting Carrier On-Time Performance, 2016-01 a 2026-09).

| # | Columna | Tipo | Descripción | Origen | ¿Disponible antes de salir? |
|---|---|---|---|---|---|
| 1 | `flight_id` | BIGINT | Identificador sustituto del vuelo (orden por fecha, aerolínea, número, hora, origen, destino) | derivada | sí |
| 2 | `fecha_id` | BIGINT | Clave de fecha AAAAMMDD (enlaza con ref_fechas / dim_fecha) | derivada de FlightDate | sí |
| 3 | `fecha_vuelo` | DATE | Fecha local del vuelo en el origen | FlightDate | sí |
| 4 | `trimestre` | INTEGER | Trimestre 1-4 | ref_fechas | sí |
| 5 | `mes` | INTEGER | Mes 1-12 | ref_fechas | sí |
| 6 | `nombre_mes` | VARCHAR | Nombre del mes en español | ref_fechas | sí |
| 7 | `anio_mes` | VARCHAR | Año-mes AAAA-MM | ref_fechas | sí |
| 8 | `semana_iso` | BIGINT | Semana ISO 8601 | ref_fechas | sí |
| 9 | `dia_semana` | INTEGER | Día de la semana 1=lunes … 7=domingo | ref_fechas | sí |
| 10 | `nombre_dia` | VARCHAR | Nombre del día en español | ref_fechas | sí |
| 11 | `fin_de_semana` | BOOLEAN | Sábado o domingo | ref_fechas | sí |
| 12 | `temporada` | VARCHAR | Estación meteorológica (dic-feb invierno, mar-may primavera, jun-ago verano, sep-nov otoño) | ref_fechas | sí |
| 13 | `dia_festivo` | BOOLEAN | Festivo federal de EE. UU. (incluye el día observado) | ref_fechas (librería holidays) | sí |
| 14 | `nombre_festivo` | VARCHAR | Nombre del festivo | ref_fechas | sí |
| 15 | `ventana_festiva` | BOOLEAN | A 3 días o menos de un festivo | ref_fechas | sí |
| 16 | `airline_id` | INTEGER | Identificador DOT de la aerolínea (clave de dim_airline) | DOT_ID_Reporting_Airline | sí |
| 17 | `aerolinea_codigo` | VARCHAR | Código de la aerolínea (2 caracteres) | Reporting_Airline | sí |
| 18 | `numero_vuelo` | INTEGER | Número de vuelo de la aerolínea | Flight_Number_Reporting_Airline | sí |
| 19 | `matricula` | VARCHAR | Matrícula de la aeronave | Tail_Number | sí |
| 20 | `origin_airport_id` | INTEGER | Identificador BTS del aeropuerto de origen (clave de dim_airport) | OriginAirportID | sí |
| 21 | `origen` | VARCHAR | Código IATA del origen | Origin | sí |
| 22 | `origen_ciudad` | VARCHAR | Ciudad de origen | OriginCityName | sí |
| 23 | `origen_estado` | VARCHAR | Estado de origen | OriginState | sí |
| 24 | `tz_origen` | VARCHAR | Zona horaria IANA del origen | ref_aeropuertos (timezonefinder) | sí |
| 25 | `destination_airport_id` | INTEGER | Identificador BTS del aeropuerto de destino (clave de dim_airport) | DestAirportID | sí |
| 26 | `destino` | VARCHAR | Código IATA del destino | Dest | sí |
| 27 | `destino_ciudad` | VARCHAR | Ciudad de destino | DestCityName | sí |
| 28 | `destino_estado` | VARCHAR | Estado de destino | DestState | sí |
| 29 | `tz_destino` | VARCHAR | Zona horaria IANA del destino | ref_aeropuertos | sí |
| 30 | `ruta` | VARCHAR | Par origen-destino (ej. ATL-LAX) | derivada | sí |
| 31 | `origen_mercado_id` | INTEGER | Mercado de ciudad del origen (agrupa aeropuertos de una ciudad) | OriginCityMarketID | sí |
| 32 | `destino_mercado_id` | INTEGER | Mercado de ciudad del destino | DestCityMarketID | sí |
| 33 | `distancia_millas` | DOUBLE | Distancia entre aeropuertos (millas) | Distance | sí |
| 34 | `distancia_km` | DOUBLE | Distancia en kilómetros | derivada | sí |
| 35 | `grupo_distancia` | INTEGER | Grupo de distancia de 250 millas | DistanceGroup | sí |
| 36 | `salida_prog_local` | TIMESTAMP | Salida programada, hora local del origen | derivada de FlightDate + CRSDepTime | sí |
| 37 | `salida_prog_utc` | TIMESTAMP | Salida programada en UTC | derivada (zona horaria del origen) | sí |
| 38 | `salida_real_local` | TIMESTAMP | Salida real, hora local del origen (= programada + retraso) | derivada | no |
| 39 | `salida_real_utc` | TIMESTAMP | Salida real en UTC | derivada | no |
| 40 | `llegada_prog_local` | TIMESTAMP | Llegada programada, hora local del destino (fecha correcta aunque cruce la medianoche) | derivada (salida UTC + CRSElapsedTime) | sí |
| 41 | `llegada_prog_utc` | TIMESTAMP | Llegada programada en UTC | derivada | sí |
| 42 | `llegada_real_local` | TIMESTAMP | Llegada real, hora local del destino | derivada | no |
| 43 | `llegada_real_utc` | TIMESTAMP | Llegada real en UTC | derivada | no |
| 44 | `hora_salida_prog` | BIGINT | Hora local programada de salida 0-23 | derivada | sí |
| 45 | `franja_horaria` | VARCHAR | madrugada (0-5), mañana (6-11), tarde (12-17), noche (18-23) | derivada | sí |
| 46 | `bloque_salida` | VARCHAR | Bloque horario de salida programada de la BTS | DepTimeBlk | sí |
| 47 | `bloque_llegada` | VARCHAR | Bloque horario de llegada programada de la BTS | ArrTimeBlk | sí |
| 48 | `duracion_prog_min` | INTEGER | Duración programada puerta a puerta (min); <= 0 se anula | CRSElapsedTime | sí |
| 49 | `duracion_real_min` | INTEGER | Duración real puerta a puerta (min) | ActualElapsedTime | no |
| 50 | `tiempo_aire_min` | INTEGER | Tiempo en el aire (min) | AirTime | no |
| 51 | `taxi_salida_min` | INTEGER | Rodaje de salida (min) | TaxiOut | no |
| 52 | `taxi_llegada_min` | INTEGER | Rodaje de llegada (min) | TaxiIn | no |
| 53 | `retraso_salida_min` | INTEGER | Retraso de salida (min, negativo = adelantado) | DepDelay | no |
| 54 | `salida_retrasada_15` | BOOLEAN | Salida con 15 min o más de retraso | DepDel15 | no |
| 55 | `grupo_retraso_salida` | INTEGER | Grupo de retraso de salida (intervalos de 15 min) | DepartureDelayGroups | no |
| 56 | `retraso_llegada_min` | INTEGER | Retraso de llegada (min, negativo = adelantado) | ArrDelay | no |
| 57 | `retraso_15` | BOOLEAN | OBJETIVO: llegada con 15 min o más de retraso (NULL si cancelado/desviado) | ArrDel15 | no (objetivo) |
| 58 | `grupo_retraso_llegada` | INTEGER | Grupo de retraso de llegada | ArrivalDelayGroups | no |
| 59 | `retraso_total_min` | INTEGER | Retraso total a la llegada, negativos = 0 (= suma de causas si >= 15) | derivada de ArrDelay | no |
| 60 | `categoria_retraso` | VARCHAR | a_tiempo <15 | leve 15-44 | moderado 45-119 | severo >=120 | cancelado | desviado | sin_dato | derivada | no |
| 61 | `estado_vuelo` | VARCHAR | a_tiempo | retrasado | cancelado | desviado | sin_dato | derivada | no |
| 62 | `minutos_recuperados_en_vuelo` | INTEGER | Retraso de salida − retraso de llegada | derivada | no |
| 63 | `retraso_aerolinea_min` | INTEGER | Minutos de retraso atribuidos a la aerolínea | CarrierDelay | no |
| 64 | `retraso_clima_min` | INTEGER | Minutos atribuidos a clima extremo | WeatherDelay | no |
| 65 | `retraso_nas_min` | INTEGER | Minutos atribuidos al sistema nacional de aviación | NASDelay | no |
| 66 | `retraso_seguridad_min` | INTEGER | Minutos atribuidos a seguridad | SecurityDelay | no |
| 67 | `retraso_avion_tardio_min` | INTEGER | Minutos por llegada tardía del avión anterior | LateAircraftDelay | no |
| 68 | `causa_principal_retraso` | VARCHAR | Causa con más minutos en vuelos retrasados >= 15 | derivada | no |
| 69 | `cancelado` | BOOLEAN | Vuelo cancelado | Cancelled | no |
| 70 | `codigo_cancelacion` | VARCHAR | Código A/B/C/D | CancellationCode | no |
| 71 | `causa_cancelacion` | VARCHAR | aerolínea | clima | sistema nacional de aviación | seguridad | L_CANCELLATION | no |
| 72 | `desviado` | BOOLEAN | Vuelo desviado | Diverted | no |
| 73 | `aterrizajes_desvio` | INTEGER | Número de aterrizajes por desvío | DivAirportLandings | no |
| 74 | `desvio_llego_destino` | BOOLEAN | El vuelo desviado llegó a su destino | DivReachedDest | no |
| 75 | `retraso_llegada_desvio_min` | INTEGER | Retraso de llegada del vuelo desviado | DivArrDelay | no |
| 76 | `aeropuerto_desvio` | VARCHAR | Primer aeropuerto de desvío | Div1Airport | no |
| 77 | `primera_salida_puerta_hhmm` | SMALLINT | Primera salida de puerta (regreso a puerta) | FirstDepTime | no |
| 78 | `tiempo_extra_puerta_min` | INTEGER | Tiempo total adicional fuera de puerta (min) | TotalAddGTime | no |
| 79 | `mayor_tiempo_extra_puerta_min` | INTEGER | Mayor tiempo adicional fuera de puerta (min) | LongestAddGTime | no |
| 80 | `regreso_a_puerta` | BOOLEAN | El avión regresó a la puerta antes de salir | derivada | no |
| 81 | `clima_origen_precip_mm` | DOUBLE | Precipitación del día (mm) en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 82 | `clima_origen_nieve_mm` | DOUBLE | Nevada del día (mm) en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 83 | `clima_origen_temp_max_c` | DOUBLE | Temperatura máxima (°C) en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 84 | `clima_origen_temp_min_c` | DOUBLE | Temperatura mínima (°C) en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 85 | `clima_origen_racha_max_ms` | DOUBLE | Ráfaga máxima de 2 min (m/s) en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 86 | `clima_origen_tormenta` | BOOLEAN | Tormenta eléctrica reportada en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 87 | `clima_origen_niebla` | BOOLEAN | Niebla reportada en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 88 | `clima_origen_adverso` | BOOLEAN | Clima adverso: lluvia >= 25.4 mm, nevada, ráfaga >= 17 m/s, tormenta, hielo, granizo o ventisca en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 89 | `clima_origen_indice_adverso` | INTEGER | Número de condiciones adversas del día (0-8) en el origen, día de salida | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 90 | `clima_destino_precip_mm` | DOUBLE | Precipitación del día (mm) en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 91 | `clima_destino_nieve_mm` | DOUBLE | Nevada del día (mm) en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 92 | `clima_destino_temp_max_c` | DOUBLE | Temperatura máxima (°C) en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 93 | `clima_destino_temp_min_c` | DOUBLE | Temperatura mínima (°C) en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 94 | `clima_destino_racha_max_ms` | DOUBLE | Ráfaga máxima de 2 min (m/s) en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 95 | `clima_destino_tormenta` | BOOLEAN | Tormenta eléctrica reportada en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 96 | `clima_destino_niebla` | BOOLEAN | Niebla reportada en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 97 | `clima_destino_adverso` | BOOLEAN | Clima adverso: lluvia >= 25.4 mm, nevada, ráfaga >= 17 m/s, tormenta, hielo, granizo o ventisca en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 98 | `clima_destino_indice_adverso` | INTEGER | Número de condiciones adversas del día (0-8) en el destino, día de llegada programada | NOAA GHCN-Daily (estación del aeropuerto) | observado (usar como aproximación del pronóstico) |
| 99 | `f_duracion_prog_invalida` | BOOLEAN | Bandera de calidad: CRSElapsedTime <= 0 (se anuló) | regla de validación | — |
| 100 | `f_tiempos_invalidos` | BOOLEAN | Bandera de calidad: rodaje o tiempo en aire inválido (se anuló) | regla de validación | — |
| 101 | `f_sin_retraso_llegada` | BOOLEAN | Bandera de calidad: operado y no desviado sin dato de retraso de llegada | regla de validación | — |
| 102 | `f_retraso_extremo` | BOOLEAN | Bandera de calidad: retraso de salida o llegada > 24 h (se conserva) | regla de validación | — |
| 103 | `f_causas_inconsistentes` | BOOLEAN | Bandera de calidad: retrasado >= 15 sin causas o causas que no suman el retraso | regla de validación | — |
| 104 | `f_cancelado_con_salida` | BOOLEAN | Bandera de calidad: cancelado después de salir de la puerta | regla de validación | — |
| 105 | `f_horario_prog_imposible` | BOOLEAN | Bandera de calidad: la llegada programada no es posterior a la salida (horario imposible en la fuente; llegadas en NULL) | regla de validación | — |
| 106 | `f_llegada_prog_no_coincide` | BOOLEAN | Bandera de calidad: la hora local de llegada reconstruida no coincide con CRSArrTime | regla de validación | — |
| 107 | `f_salida_real_no_coincide` | BOOLEAN | Bandera de calidad: la hora real de salida reconstruida no coincide con DepTime | regla de validación | — |
| 108 | `archivo_origen` | VARCHAR | Archivo zip de la BTS del que proviene la fila (linaje) | ETL | — |
| 109 | `fila_origen` | BIGINT | Número de fila en el archivo de origen (linaje) | ETL | — |
| 110 | `anio` | BIGINT | Año | ref_fechas | sí |
