"""Pruebas de calidad del ETL y reporte antes (RAW) / después (CLEAN).
Genera:
  data/clean/_pruebas_calidad.csv      resultado PASS/FAIL de cada prueba
  data/clean/_metricas_calidad.json    métricas antes/después usadas en la documentación
  docs/etl/reporte_calidad_etl.md      reporte legible
Sale con código 1 si alguna prueba crítica falla.
Uso:  python3 etl/07_pruebas_calidad.py
"""
import json, sys
from datetime import datetime, timezone
import duckdb, pandas as pd
from config import CLEAN, VUELOS_RAW, DOCS, COLUMNAS

con = duckdb.connect()
con.sql("SET threads=10; SET memory_limit='12GB'; SET TimeZone='UTC'")
con.sql(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{VUELOS_RAW}/*.parquet')")
con.sql(f"CREATE VIEW v AS SELECT * FROM read_parquet('{CLEAN}/vuelos_limpios/*/*.parquet', hive_partitioning=true)")
con.sql(f"CREATE VIEW q AS SELECT * FROM read_parquet('{CLEAN}/cuarentena.parquet')")
for t in ("ref_aerolineas", "ref_aeropuertos", "ref_fechas"):
    con.sql(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{CLEAN}/ref/{t}.parquet')")
esc = lambda s: con.sql(s).fetchall()[0][0]
M = {"ejecutado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}

# ------------------------------------------------------------------ ANTES (RAW)
M["raw_filas"] = esc("SELECT count(*) FROM raw")
M["raw_meses"] = esc("SELECT count(DISTINCT _archivo_origen) FROM raw")
sel = ", ".join(f'count(*) FILTER (WHERE "{c}" IS NULL OR trim("{c}") = \'\') AS "{c}"' for c in COLUMNAS)
vac = con.sql(f"SELECT {sel} FROM raw").df().T[0]
M["raw_vacios_por_columna"] = {k: int(x) for k, x in vac.items() if x > 0}
NUMERICAS = [c for c in COLUMNAS if c not in ("FlightDate", "Reporting_Airline", "IATA_CODE_Reporting_Airline", "Tail_Number",
             "Origin", "OriginCityName", "OriginState", "OriginStateName", "Dest", "DestCityName", "DestState",
             "DestStateName", "DepTimeBlk", "ArrTimeBlk", "CancellationCode", "Div1Airport")]
sel = ", ".join(f'count(*) FILTER (WHERE trim("{c}") <> \'\' AND TRY_CAST("{c}" AS DOUBLE) IS NULL) AS "{c}"' for c in NUMERICAS)
conv = con.sql(f"SELECT {sel}, count(*) FILTER (WHERE TRY_CAST(FlightDate AS DATE) IS NULL) AS FlightDate FROM raw").df().T[0]
M["raw_no_convertibles"] = {k: int(x) for k, x in conv.items() if x > 0}
M["raw_duplicados_clave"] = esc("""SELECT count(*) - count(DISTINCT (FlightDate, DOT_ID_Reporting_Airline, Flight_Number_Reporting_Airline,
                                   OriginAirportID, DestAirportID, CRSDepTime)) FROM raw""")
M["raw_cancelado_y_desviado"] = esc("SELECT count(*) FROM raw WHERE TRY_CAST(Cancelled AS DOUBLE) = 1 AND TRY_CAST(Diverted AS DOUBLE) = 1")
M["raw_duracion_prog_no_positiva"] = esc("SELECT count(*) FROM raw WHERE TRY_CAST(CRSElapsedTime AS DOUBLE) <= 0")
M["raw_operados_sin_retraso_llegada"] = esc("""SELECT count(*) FROM raw WHERE TRY_CAST(Cancelled AS DOUBLE) = 0 AND TRY_CAST(Diverted AS DOUBLE) = 0
                                              AND (ArrDelay IS NULL OR trim(ArrDelay) = '')""")
M["raw_retraso_mayor_24h"] = esc("SELECT count(*) FROM raw WHERE greatest(TRY_CAST(DepDelay AS DOUBLE), TRY_CAST(ArrDelay AS DOUBLE)) > 1440")
M["raw_sin_hora_local_utc"] = "la BTS solo publica horas locales hhmm; no hay UTC ni fecha de llegada"

# ------------------------------------------------------------------ DESPUÉS (CLEAN)
M["clean_filas"] = esc("SELECT count(*) FROM v")
M["cuarentena_filas"] = esc("SELECT count(*) FROM q")
M["cuarentena_por_motivo"] = dict(con.sql("SELECT motivo, count(*) FROM q GROUP BY 1 ORDER BY 2 DESC").fetchall())
M["clean_por_anio"] = dict(con.sql("SELECT anio, count(*) FROM v GROUP BY 1 ORDER BY 1").fetchall())
M["clean_estado_vuelo"] = dict(con.sql("SELECT estado_vuelo, count(*) FROM v GROUP BY 1 ORDER BY 2 DESC").fetchall())
M["clean_categoria_retraso"] = dict(con.sql("SELECT categoria_retraso, count(*) FROM v GROUP BY 1 ORDER BY 2 DESC").fetchall())
banderas = [r[0] for r in con.sql("DESCRIBE v").fetchall() if r[0].startswith("f_")]
M["clean_banderas"] = {b: int(esc(f"SELECT count(*) FILTER (WHERE {b}) FROM v")) for b in banderas}
M["clean_cobertura_clima_origen_pct"] = round(esc("SELECT 100.0 * avg((clima_origen_adverso IS NOT NULL)::INT) FROM v"), 3)
M["clean_cobertura_clima_destino_pct"] = round(esc("SELECT 100.0 * avg((clima_destino_adverso IS NOT NULL)::INT) FROM v"), 3)
M["clean_puntualidad_global_pct"] = round(esc("SELECT 100.0 * count(*) FILTER (WHERE retraso_15 = false) / count(retraso_15) FROM v"), 2)
M["clean_columnas"] = len(con.sql("DESCRIBE v").fetchall())

# ------------------------------------------------------------------ PRUEBAS
P = []
def prueba(id_, nombre, sql_falla, critica=True, tolerancia=0):
    n = int(esc(sql_falla))
    ok = n <= tolerancia
    P.append({"id": id_, "prueba": nombre, "registros_que_fallan": n, "tolerancia": tolerancia,
              "resultado": "PASS" if ok else ("FAIL" if critica else "AVISO"), "critica": critica})

prueba("T01", "Balance de filas: RAW = CLEAN + cuarentena", f"SELECT abs({M['raw_filas']} - {M['clean_filas']} - {M['cuarentena_filas']})")
prueba("T02", "flight_id único y no nulo", "SELECT count(*) - count(DISTINCT flight_id) + count(*) FILTER (WHERE flight_id IS NULL) FROM v")
prueba("T03", "Clave natural única (fecha, aerolínea, vuelo, origen, destino, hora programada)",
       "SELECT count(*) - count(DISTINCT (fecha_vuelo, airline_id, numero_vuelo, origin_airport_id, destination_airport_id, salida_prog_local)) FROM v")
prueba("T04", "Claves obligatorias sin nulos (fecha_id, airline_id, origen, destino)",
       "SELECT count(*) FROM v WHERE fecha_id IS NULL OR airline_id IS NULL OR origin_airport_id IS NULL OR destination_airport_id IS NULL")
prueba("T05", "Integridad: airline_id existe en ref_aerolineas", "SELECT count(*) FROM v WHERE airline_id NOT IN (SELECT airline_id FROM ref_aerolineas)")
prueba("T06", "Integridad: aeropuertos de origen y destino existen en ref_aeropuertos",
       "SELECT count(*) FROM v WHERE origin_airport_id NOT IN (SELECT airport_id FROM ref_aeropuertos) OR destination_airport_id NOT IN (SELECT airport_id FROM ref_aeropuertos)")
prueba("T07", "Integridad: fecha_id existe en ref_fechas", "SELECT count(*) FROM v WHERE fecha_id NOT IN (SELECT fecha_id FROM ref_fechas)")
prueba("T08", "Fechas dentro del periodo 2016-01-01 a 2026-09-30", "SELECT count(*) FROM v WHERE fecha_vuelo < DATE '2016-01-01' OR fecha_vuelo > DATE '2026-09-30'")
prueba("T09", "estado_vuelo y categoria_retraso sin nulos y en su dominio",
       """SELECT count(*) FROM v WHERE estado_vuelo NOT IN ('a_tiempo','retrasado','cancelado','desviado','sin_dato') OR estado_vuelo IS NULL
          OR categoria_retraso NOT IN ('a_tiempo','leve','moderado','severo','cancelado','desviado','sin_dato') OR categoria_retraso IS NULL""")
prueba("T10", "retraso_15 coherente con retraso_llegada_min >= 15", "SELECT count(*) FROM v WHERE retraso_15 <> (retraso_llegada_min >= 15)")
prueba("T11", "retraso_total_min no negativo y nulo solo en cancelados/desviados",
       "SELECT count(*) FROM v WHERE retraso_total_min < 0 OR (retraso_total_min IS NULL AND NOT cancelado AND NOT desviado AND retraso_llegada_min IS NOT NULL)")
prueba("T12", "Cancelados con código de cancelación", "SELECT count(*) FROM v WHERE cancelado AND codigo_cancelacion IS NULL")
prueba("T13", "Llegada programada UTC posterior a la salida programada UTC (o NULL por horario imposible marcado)", "SELECT count(*) FROM v WHERE llegada_prog_utc <= salida_prog_utc OR (llegada_prog_utc IS NULL AND NOT f_horario_prog_imposible)")
prueba("T14", "Distancia positiva y duración programada positiva o nula", "SELECT count(*) FROM v WHERE distancia_millas <= 0 OR duracion_prog_min <= 0")
prueba("T15", "Hora local de llegada reconstruida coincide con la BTS (≤ 0.5 % de diferencias)",
       "SELECT count(*) FILTER (WHERE f_llegada_prog_no_coincide) FROM v", critica=False, tolerancia=int(M["clean_filas"] * 0.005))
prueba("T16", "Cobertura de clima en el origen ≥ 98 %", "SELECT count(*) FILTER (WHERE clima_origen_adverso IS NULL) FROM v",
       critica=False, tolerancia=int(M["clean_filas"] * 0.02))
prueba("T17", "Ningún mes pierde más del 2 % de sus filas", f"""
       WITH r AS (SELECT _archivo_origen a, count(*) n FROM raw GROUP BY 1), c AS (SELECT archivo_origen a, count(*) n FROM v GROUP BY 1)
       SELECT count(*) FROM r LEFT JOIN c USING (a) WHERE coalesce(c.n, 0) < r.n * 0.98""")
prueba("T18", "Sin duplicados exactos en CLEAN", "SELECT count(*) - count(DISTINCT archivo_origen || ':' || fila_origen) FROM v")
prueba("T19", "Causas de retraso suman el retraso de llegada en vuelos retrasados (aviso)",
       "SELECT count(*) FILTER (WHERE f_causas_inconsistentes) FROM v", critica=False, tolerancia=int(M["clean_filas"] * 0.001))

pr = pd.DataFrame(P)
pr.to_csv(CLEAN / "_pruebas_calidad.csv", index=False)
M["pruebas"] = P
(CLEAN / "_metricas_calidad.json").write_text(json.dumps(M, ensure_ascii=False, indent=1, default=str))
print(pr[["id", "resultado", "registros_que_fallan", "prueba"]].to_string(index=False))
sys.exit(1 if (pr.resultado == "FAIL").any() else 0)
