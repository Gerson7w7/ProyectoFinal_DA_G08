"""Descarga los archivos mensuales de la BTS (Reporting Carrier On-Time Performance)
y los convierte a Parquet (capa RAW, columnas seleccionadas como texto).

Idempotente: omite los meses que ya tienen Parquet. Registra la procedencia de cada
archivo en data/raw/_manifiesto_vuelos.csv (URL, fecha, tamaño, SHA-256, filas).
Uso:  python3 etl/01_descargar_vuelos.py [--workers 4]
"""
import argparse, csv, hashlib, sys, time, zipfile, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import duckdb
from config import ZIP_DIR, VUELOS_RAW, RAW, BTS_ZIP, COLUMNAS, meses

MANIFIESTO = RAW / "_manifiesto_vuelos.csv"
CAMPOS = ["anio", "mes", "url", "archivo_zip", "bytes_zip", "sha256_zip", "fecha_descarga_utc",
          "archivo_csv", "columnas_csv", "filas", "archivo_parquet", "segundos"]


def descargar(url, destino, intentos=4):
    for i in range(intentos):
        try:
            tmp = destino.with_suffix(".part")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (academic ETL)"})
            with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            if not zipfile.is_zipfile(tmp):
                raise ValueError("respuesta no es un zip")
            tmp.rename(destino)
            return
        except Exception as e:            # reintento con espera creciente
            if i == intentos - 1:
                raise
            time.sleep(5 * (i + 1))


def procesar(anio, mes):
    t0 = time.time()
    url = BTS_ZIP.format(anio=anio, mes=mes)
    zpath = ZIP_DIR / f"On_Time_{anio}_{mes}.zip"
    ppath = VUELOS_RAW / f"vuelos_{anio}_{mes:02d}.parquet"
    if ppath.exists():
        return None
    if not zpath.exists():
        descargar(url, zpath)
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    with zipfile.ZipFile(zpath) as z, tempfile.TemporaryDirectory() as td:
        nombre_csv = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        z.extract(nombre_csv, td)
        ruta_csv = Path(td) / nombre_csv
        con = duckdb.connect()
        cols_csv = [r[0] for r in con.sql(
            f"DESCRIBE SELECT * FROM read_csv('{ruta_csv}', all_varchar=true, header=true)").fetchall()]
        faltan = [c for c in COLUMNAS if c not in cols_csv]
        sel = ", ".join(f'"{c}"' if c in cols_csv else f'NULL::VARCHAR AS "{c}"' for c in COLUMNAS)
        tmp_parquet = ppath.with_suffix(".tmp")
        con.sql(f"""
            COPY (SELECT {sel}, '{zpath.name}' AS _archivo_origen,
                         row_number() OVER () AS _fila_origen
                  FROM read_csv('{ruta_csv}', all_varchar=true, header=true))
            TO '{tmp_parquet}' (FORMAT parquet, COMPRESSION zstd)""")
        filas = con.sql(f"SELECT count(*) FROM read_parquet('{tmp_parquet}')").fetchall()[0][0]
        con.close()
        tmp_parquet.rename(ppath)
    if faltan:
        print(f"  aviso {anio}-{mes:02d}: columnas ausentes {faltan}", flush=True)
    return {"anio": anio, "mes": mes, "url": url, "archivo_zip": zpath.name, "bytes_zip": zpath.stat().st_size,
            "sha256_zip": sha, "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "archivo_csv": nombre_csv, "columnas_csv": len(cols_csv), "filas": filas,
            "archivo_parquet": ppath.name, "segundos": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    for d in (ZIP_DIR, VUELOS_RAW): d.mkdir(parents=True, exist_ok=True)
    nuevo = not MANIFIESTO.exists()
    pendientes = list(meses())
    print(f"{len(pendientes)} meses en el periodo", flush=True)
    errores = []
    with open(MANIFIESTO, "a", newline="") as f, ThreadPoolExecutor(args.workers) as ex:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if nuevo: w.writeheader()
        futs = {ex.submit(procesar, a, m): (a, m) for a, m in pendientes}
        for fut in as_completed(futs):
            a, m = futs[fut]
            try:
                r = fut.result()
                if r:
                    w.writerow(r); f.flush()
                    print(f"ok {a}-{m:02d}: {r['filas']:,} filas ({r['segundos']} s)", flush=True)
            except Exception as e:
                errores.append((a, m, str(e)))
                print(f"ERROR {a}-{m:02d}: {e}", flush=True)
    print("terminado; errores:", errores, flush=True)
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
