"""Genera el diccionario de datos del dataset limpio (docs/etl/diccionario_vuelos_limpios.csv y .md):
columna, tipo, descripción, origen (columna BTS o regla) y si el dato está disponible
ANTES de la salida del vuelo (para evitar fuga de información en el modelo predictivo).
Uso:  python3 etl/08_diccionario.py
"""
import duckdb, pandas as pd
from config import CLEAN, DOCS

# columna: (descripción, origen, disponible_antes_de_salir)
D = {
 "flight_id": ("Identificador sustituto del vuelo (orden por fecha, aerolínea, número, hora, origen, destino)", "derivada", "sí"),
 "fecha_id": ("Clave de fecha AAAAMMDD (enlaza con ref_fechas / dim_fecha)", "derivada de FlightDate", "sí"),
 "fecha_vuelo": ("Fecha local del vuelo en el origen", "FlightDate", "sí"),
 "anio": ("Año", "ref_fechas", "sí"), "trimestre": ("Trimestre 1-4", "ref_fechas", "sí"), "mes": ("Mes 1-12", "ref_fechas", "sí"),
 "nombre_mes": ("Nombre del mes en español", "ref_fechas", "sí"), "anio_mes": ("Año-mes AAAA-MM", "ref_fechas", "sí"),
 "semana_iso": ("Semana ISO 8601", "ref_fechas", "sí"), "dia_semana": ("Día de la semana 1=lunes … 7=domingo", "ref_fechas", "sí"),
 "nombre_dia": ("Nombre del día en español", "ref_fechas", "sí"), "fin_de_semana": ("Sábado o domingo", "ref_fechas", "sí"),
 "temporada": ("Estación meteorológica (dic-feb invierno, mar-may primavera, jun-ago verano, sep-nov otoño)", "ref_fechas", "sí"),
 "dia_festivo": ("Festivo federal de EE. UU. (incluye el día observado)", "ref_fechas (librería holidays)", "sí"),
 "nombre_festivo": ("Nombre del festivo", "ref_fechas", "sí"), "ventana_festiva": ("A 3 días o menos de un festivo", "ref_fechas", "sí"),
 "airline_id": ("Identificador DOT de la aerolínea (clave de dim_airline)", "DOT_ID_Reporting_Airline", "sí"),
 "aerolinea_codigo": ("Código de la aerolínea (2 caracteres)", "Reporting_Airline", "sí"),
 "numero_vuelo": ("Número de vuelo de la aerolínea", "Flight_Number_Reporting_Airline", "sí"),
 "matricula": ("Matrícula de la aeronave", "Tail_Number", "sí"),
 "origin_airport_id": ("Identificador BTS del aeropuerto de origen (clave de dim_airport)", "OriginAirportID", "sí"),
 "origen": ("Código IATA del origen", "Origin", "sí"), "origen_ciudad": ("Ciudad de origen", "OriginCityName", "sí"),
 "origen_estado": ("Estado de origen", "OriginState", "sí"), "tz_origen": ("Zona horaria IANA del origen", "ref_aeropuertos (timezonefinder)", "sí"),
 "destination_airport_id": ("Identificador BTS del aeropuerto de destino (clave de dim_airport)", "DestAirportID", "sí"),
 "destino": ("Código IATA del destino", "Dest", "sí"), "destino_ciudad": ("Ciudad de destino", "DestCityName", "sí"),
 "destino_estado": ("Estado de destino", "DestState", "sí"), "tz_destino": ("Zona horaria IANA del destino", "ref_aeropuertos", "sí"),
 "ruta": ("Par origen-destino (ej. ATL-LAX)", "derivada", "sí"),
 "origen_mercado_id": ("Mercado de ciudad del origen (agrupa aeropuertos de una ciudad)", "OriginCityMarketID", "sí"),
 "destino_mercado_id": ("Mercado de ciudad del destino", "DestCityMarketID", "sí"),
 "distancia_millas": ("Distancia entre aeropuertos (millas)", "Distance", "sí"), "distancia_km": ("Distancia en kilómetros", "derivada", "sí"),
 "grupo_distancia": ("Grupo de distancia de 250 millas", "DistanceGroup", "sí"),
 "salida_prog_local": ("Salida programada, hora local del origen", "derivada de FlightDate + CRSDepTime", "sí"),
 "salida_prog_utc": ("Salida programada en UTC", "derivada (zona horaria del origen)", "sí"),
 "salida_real_local": ("Salida real, hora local del origen (= programada + retraso)", "derivada", "no"),
 "salida_real_utc": ("Salida real en UTC", "derivada", "no"),
 "llegada_prog_local": ("Llegada programada, hora local del destino (fecha correcta aunque cruce la medianoche)", "derivada (salida UTC + CRSElapsedTime)", "sí"),
 "llegada_prog_utc": ("Llegada programada en UTC", "derivada", "sí"),
 "llegada_real_local": ("Llegada real, hora local del destino", "derivada", "no"), "llegada_real_utc": ("Llegada real en UTC", "derivada", "no"),
 "hora_salida_prog": ("Hora local programada de salida 0-23", "derivada", "sí"),
 "franja_horaria": ("madrugada (0-5), mañana (6-11), tarde (12-17), noche (18-23)", "derivada", "sí"),
 "bloque_salida": ("Bloque horario de salida programada de la BTS", "DepTimeBlk", "sí"),
 "bloque_llegada": ("Bloque horario de llegada programada de la BTS", "ArrTimeBlk", "sí"),
 "duracion_prog_min": ("Duración programada puerta a puerta (min); <= 0 se anula", "CRSElapsedTime", "sí"),
 "duracion_real_min": ("Duración real puerta a puerta (min)", "ActualElapsedTime", "no"),
 "tiempo_aire_min": ("Tiempo en el aire (min)", "AirTime", "no"),
 "taxi_salida_min": ("Rodaje de salida (min)", "TaxiOut", "no"), "taxi_llegada_min": ("Rodaje de llegada (min)", "TaxiIn", "no"),
 "retraso_salida_min": ("Retraso de salida (min, negativo = adelantado)", "DepDelay", "no"),
 "salida_retrasada_15": ("Salida con 15 min o más de retraso", "DepDel15", "no"),
 "grupo_retraso_salida": ("Grupo de retraso de salida (intervalos de 15 min)", "DepartureDelayGroups", "no"),
 "retraso_llegada_min": ("Retraso de llegada (min, negativo = adelantado)", "ArrDelay", "no"),
 "retraso_15": ("OBJETIVO: llegada con 15 min o más de retraso (NULL si cancelado/desviado)", "ArrDel15", "no (objetivo)"),
 "grupo_retraso_llegada": ("Grupo de retraso de llegada", "ArrivalDelayGroups", "no"),
 "retraso_total_min": ("Retraso total a la llegada, negativos = 0 (= suma de causas si >= 15)", "derivada de ArrDelay", "no"),
 "categoria_retraso": ("a_tiempo <15 | leve 15-44 | moderado 45-119 | severo >=120 | cancelado | desviado | sin_dato", "derivada", "no"),
 "estado_vuelo": ("a_tiempo | retrasado | cancelado | desviado | sin_dato", "derivada", "no"),
 "minutos_recuperados_en_vuelo": ("Retraso de salida − retraso de llegada", "derivada", "no"),
 "retraso_aerolinea_min": ("Minutos de retraso atribuidos a la aerolínea", "CarrierDelay", "no"),
 "retraso_clima_min": ("Minutos atribuidos a clima extremo", "WeatherDelay", "no"),
 "retraso_nas_min": ("Minutos atribuidos al sistema nacional de aviación", "NASDelay", "no"),
 "retraso_seguridad_min": ("Minutos atribuidos a seguridad", "SecurityDelay", "no"),
 "retraso_avion_tardio_min": ("Minutos por llegada tardía del avión anterior", "LateAircraftDelay", "no"),
 "causa_principal_retraso": ("Causa con más minutos en vuelos retrasados >= 15", "derivada", "no"),
 "cancelado": ("Vuelo cancelado", "Cancelled", "no"), "codigo_cancelacion": ("Código A/B/C/D", "CancellationCode", "no"),
 "causa_cancelacion": ("aerolínea | clima | sistema nacional de aviación | seguridad", "L_CANCELLATION", "no"),
 "desviado": ("Vuelo desviado", "Diverted", "no"), "aterrizajes_desvio": ("Número de aterrizajes por desvío", "DivAirportLandings", "no"),
 "desvio_llego_destino": ("El vuelo desviado llegó a su destino", "DivReachedDest", "no"),
 "retraso_llegada_desvio_min": ("Retraso de llegada del vuelo desviado", "DivArrDelay", "no"),
 "aeropuerto_desvio": ("Primer aeropuerto de desvío", "Div1Airport", "no"),
 "primera_salida_puerta_hhmm": ("Primera salida de puerta (regreso a puerta)", "FirstDepTime", "no"),
 "tiempo_extra_puerta_min": ("Tiempo total adicional fuera de puerta (min)", "TotalAddGTime", "no"),
 "mayor_tiempo_extra_puerta_min": ("Mayor tiempo adicional fuera de puerta (min)", "LongestAddGTime", "no"),
 "regreso_a_puerta": ("El avión regresó a la puerta antes de salir", "derivada", "no"),
 "archivo_origen": ("Archivo zip de la BTS del que proviene la fila (linaje)", "ETL", "—"),
 "fila_origen": ("Número de fila en el archivo de origen (linaje)", "ETL", "—"),
}
CLIMA = {"precip_mm": "Precipitación del día (mm)", "nieve_mm": "Nevada del día (mm)", "temp_max_c": "Temperatura máxima (°C)",
         "temp_min_c": "Temperatura mínima (°C)", "racha_max_ms": "Ráfaga máxima de 2 min (m/s)",
         "tormenta": "Tormenta eléctrica reportada", "niebla": "Niebla reportada",
         "adverso": "Clima adverso: lluvia >= 25.4 mm, nevada, ráfaga >= 17 m/s, tormenta, hielo, granizo o ventisca",
         "indice_adverso": "Número de condiciones adversas del día (0-8)"}
for lugar, dia in (("origen", "día de salida"), ("destino", "día de llegada programada")):
    for k, t in CLIMA.items():
        D[f"clima_{lugar}_{k}"] = (f"{t} en el {lugar}, {dia}", "NOAA GHCN-Daily (estación del aeropuerto)",
                                    "observado (usar como aproximación del pronóstico)")
B = {"f_duracion_prog_invalida": "CRSElapsedTime <= 0 (se anuló)", "f_tiempos_invalidos": "rodaje o tiempo en aire inválido (se anuló)",
     "f_sin_retraso_llegada": "operado y no desviado sin dato de retraso de llegada",
     "f_retraso_extremo": "retraso de salida o llegada > 24 h (se conserva)",
     "f_causas_inconsistentes": "retrasado >= 15 sin causas o causas que no suman el retraso",
     "f_cancelado_con_salida": "cancelado después de salir de la puerta",
     "f_horario_prog_imposible": "la llegada programada no es posterior a la salida (horario imposible en la fuente; llegadas en NULL)",
     "f_llegada_prog_no_coincide": "la hora local de llegada reconstruida no coincide con CRSArrTime",
     "f_salida_real_no_coincide": "la hora real de salida reconstruida no coincide con DepTime"}
for k, t in B.items():
    D[k] = ("Bandera de calidad: " + t, "regla de validación", "—")


def main():
    con = duckdb.connect()
    cols = con.sql(f"DESCRIBE SELECT * FROM read_parquet('{CLEAN}/vuelos_limpios/*/*.parquet', hive_partitioning=true)").fetchall()
    filas = []
    for nombre, tipo, *_ in cols:
        desc, origen, disp = D.get(nombre, ("(sin descripción)", "", ""))
        filas.append({"columna": nombre, "tipo": tipo, "descripcion": desc, "origen": origen, "disponible_antes_de_salir": disp})
    df = pd.DataFrame(filas)
    DOCS.mkdir(parents=True, exist_ok=True)
    df.to_csv(DOCS / "diccionario_vuelos_limpios.csv", index=False)
    with open(DOCS / "diccionario_vuelos_limpios.md", "w") as f:
        f.write("# Diccionario de datos — `vuelos_limpios`\n\nUna fila por vuelo programado (BTS Reporting Carrier On-Time Performance, 2016-01 a 2026-09).\n\n")
        f.write("| # | Columna | Tipo | Descripción | Origen | ¿Disponible antes de salir? |\n|---|---|---|---|---|---|\n")
        for i, r in enumerate(filas, 1):
            f.write(f"| {i} | `{r['columna']}` | {r['tipo']} | {r['descripcion']} | {r['origen']} | {r['disponible_antes_de_salir']} |\n")
    faltan = df[df.descripcion == "(sin descripción)"].columna.tolist()
    print(f"{len(df)} columnas documentadas; sin descripción: {faltan}")


if __name__ == "__main__":
    main()
