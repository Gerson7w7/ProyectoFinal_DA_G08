"""Ejecuta los scripts SQL de transformación (etl/sql/*.sql) en orden sobre una base
DuckDB de trabajo (data/etl_trabajo.duckdb) y registra conteos y tiempos por paso.
Es idempotente: cada script usa CREATE OR REPLACE y la publicación sobrescribe la salida.
Uso:  python3 etl/06_transformar.py
"""
import json, shutil, time
from datetime import datetime, timezone
import duckdb
from config import DATA, REF, CLIMA, CLEAN, MARTS, VUELOS_RAW, SQL_DIR

VARIABLES = {
    "RAW_GLOB": f"{VUELOS_RAW}/*.parquet",
    "REF_DIR": f"{CLEAN}/ref",
    "CLIMA_PARQUET": f"{CLIMA}/clima_diario.parquet",
    "CLEAN": str(CLEAN),
    "MARTS": str(MARTS),
}
# tabla que produce cada script y tabla intermedia que ya no se necesita después
PASOS = [("10_staging_tipado.sql", "stg_vuelos", None),
         ("20_duplicados.sql", "stg_dedup", "stg_vuelos"),
         ("30_validacion.sql", "stg_valid", "stg_dedup"),
         ("40_fechas_zonas_horarias.sql", "stg_fechas", "stg_valid"),
         ("50_derivadas_integracion.sql", "vuelos_limpios", "stg_fechas"),
         ("60_publicar.sql", None, None)]


def main():
    for d in (CLEAN, MARTS): d.mkdir(parents=True, exist_ok=True)
    if (CLEAN / "vuelos_limpios").exists():
        shutil.rmtree(CLEAN / "vuelos_limpios")            # republicación limpia (idempotencia)
    db = DATA / "etl_trabajo.duckdb"
    con = duckdb.connect(str(db))
    con.sql(f"SET memory_limit='12GB'; SET threads=10; SET temp_directory='{DATA / 'tmp_duckdb'}'; SET preserve_insertion_order=false; SET TimeZone='UTC'")
    bitacora = []
    for archivo, tabla, borrar in PASOS:
        sql = (SQL_DIR / archivo).read_text()
        for k, v in VARIABLES.items():
            sql = sql.replace("${" + k + "}", v)
        t0 = time.time()
        con.execute(sql)
        filas = con.sql(f"SELECT count(*) FROM {tabla}").fetchall()[0][0] if tabla else None
        cuarentena = con.sql("SELECT count(*) FROM cuarentena").fetchall()[0][0] if archivo >= "20" else 0
        if borrar:
            con.sql(f"DROP TABLE IF EXISTS {borrar}")
        bitacora.append({"paso": archivo, "tabla": tabla, "filas": filas, "cuarentena_acumulada": cuarentena,
                         "segundos": round(time.time() - t0, 1)})
        print(f"{archivo:34s} {tabla or '-':16s} {filas if filas is not None else '':>12} cuarentena={cuarentena:<6} {bitacora[-1]['segundos']} s", flush=True)
    con.sql("CHECKPOINT")
    con.close()
    (DATA / "clean" / "_bitacora_transformacion.json").write_text(json.dumps(
        {"ejecutado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "pasos": bitacora}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
