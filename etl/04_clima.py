"""Descarga el clima diario (NOAA GHCN-Daily, API de NCEI) de la estación asignada a cada
aeropuerto y construye data/clima/clima_diario.parquet (una fila por aeropuerto y día).
Idempotente: cada estación se guarda en data/clima/estaciones/ y no se vuelve a pedir.
Uso:  python3 etl/04_clima.py [--workers 4]
"""
import argparse, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import duckdb, pandas as pd
from config import REF, CLIMA

API = ("https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries&stations={st}"
       "&startDate=2016-01-01&endDate=2026-09-30&units=metric&format=csv&dataTypes=" +
       "PRCP,SNOW,SNWD,TMAX,TMIN,AWND,WSF2,WT01,WT02,WT03,WT04,WT05,WT06,WT08,WT09,WT11")
DIR = CLIMA / "estaciones"


def bajar(st):
    ruta = DIR / f"{st}.csv"
    if ruta.exists():
        return st, "cache"
    for i in range(4):
        try:
            datos = urllib.request.urlopen(urllib.request.Request(API.format(st=st), headers={"User-Agent": "academic ETL"}), timeout=180).read()
            ruta.write_bytes(datos)
            return st, f"{datos.count(b'\n') - 1} días"
        except Exception as e:
            if i == 3:
                return st, f"ERROR {e}"
            time.sleep(5 * (i + 1))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4); args = ap.parse_args()
    DIR.mkdir(parents=True, exist_ok=True)
    aero = pd.read_parquet(REF / "aeropuertos.parquet")
    estaciones = sorted(aero.estacion_ghcn.dropna().unique())
    print(f"{len(estaciones)} estaciones")
    with ThreadPoolExecutor(args.workers) as ex:
        for fut in as_completed([ex.submit(bajar, s) for s in estaciones]):
            st, msg = fut.result()
            if msg.startswith("ERROR"): print(st, msg)

    con = duckdb.connect()
    con.register("aero", aero[["airport_id", "codigo", "estacion_ghcn", "dist_estacion_km"]])
    # Todas las columnas se leen como texto: no todas las estaciones reportan todos los elementos.
    con.sql(f"""
    CREATE OR REPLACE TABLE est AS
    SELECT * FROM read_csv('{DIR}/*.csv', union_by_name=true, all_varchar=true, header=true)""")
    cols = {r[0] for r in con.sql("DESCRIBE est").fetchall()}
    def num(c): return f'TRY_CAST("{c}" AS DOUBLE)' if c in cols else "NULL::DOUBLE"
    def flag(*cs): return "(" + " OR ".join(f'coalesce(trim("{c}") = \'1\', false)' for c in cs if c in cols) + ")" if any(c in cols for c in cs) else "false"
    con.sql(f"""
    CREATE OR REPLACE TABLE clima AS
    SELECT a.airport_id, a.codigo, a.estacion_ghcn AS estacion, a.dist_estacion_km,
           CAST(e."DATE" AS DATE) AS fecha,
           {num('PRCP')} AS precip_mm, {num('SNOW')} AS nieve_mm, {num('SNWD')} AS nieve_suelo_mm,
           {num('TMAX')} AS temp_max_c, {num('TMIN')} AS temp_min_c,
           {num('AWND')} AS viento_medio_ms, {num('WSF2')} AS racha_max_ms,
           {flag('WT03')} AS tormenta_electrica, {flag('WT01', 'WT02')} AS niebla,
           {flag('WT04', 'WT06')} AS hielo, {flag('WT05')} AS granizo, {flag('WT09')} AS ventisca,
           {flag('WT08')} AS humo_bruma, {flag('WT11')} AS viento_fuerte_reportado
    FROM est e JOIN aero a ON a.estacion_ghcn = e."STATION" """)
    con.sql("""
    CREATE OR REPLACE TABLE clima AS
    SELECT *,
      coalesce(precip_mm >= 25.4, false)                         AS lluvia_fuerte,      -- ≥ 1 pulgada en el día
      coalesce(nieve_mm > 0, false)                              AS nevada,
      coalesce(racha_max_ms >= 17.0, false) OR viento_fuerte_reportado AS viento_fuerte, -- ráfaga ≥ 61 km/h
      coalesce(temp_max_c >= 35, false)                          AS calor_extremo,
      coalesce(temp_min_c <= -15, false)                         AS frio_extremo
    FROM clima""")
    con.sql("""
    CREATE OR REPLACE TABLE clima AS
    SELECT *,
      (lluvia_fuerte::INT + nevada::INT + viento_fuerte::INT + tormenta_electrica::INT + hielo::INT
       + granizo::INT + ventisca::INT + niebla::INT) AS indice_clima_adverso,
      (lluvia_fuerte OR nevada OR viento_fuerte OR tormenta_electrica OR hielo OR granizo OR ventisca) AS clima_adverso
    FROM clima""")
    con.sql(f"COPY (SELECT * FROM clima ORDER BY airport_id, fecha) TO '{CLIMA}/clima_diario.parquet' (FORMAT parquet, COMPRESSION zstd)")
    print(con.sql("""SELECT count(*) filas, count(DISTINCT airport_id) aeropuertos, min(fecha), max(fecha),
                     round(avg((precip_mm IS NOT NULL)::INT)*100,1) pct_precip, round(avg((temp_max_c IS NOT NULL)::INT)*100,1) pct_tmax,
                     round(avg((racha_max_ms IS NOT NULL)::INT)*100,1) pct_racha, round(avg(clima_adverso::INT)*100,1) pct_adverso
                     FROM clima""").df().to_string())


if __name__ == "__main__":
    main()
