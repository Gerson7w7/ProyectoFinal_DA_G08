"""Carga de dw.fact_flights desde el dataset limpio en Parquet (rol: Data Engineering – Base de datos, Grupo 8).

Para cada año:
  1. cuenta las filas del Parquet (data/clean/vuelos_limpios/anio=AAAA/),
  2. vacía la partición dw.fact_flights_AAAA (la carga es idempotente: repetirla no duplica),
  3. la llena con COPY … FROM STDIN, leyendo el Parquet con DuckDB en lotes,
  4. registra el resultado en control.bitacora_carga.
Antes de cargar quita PK/FK/índices de la tabla de hechos (10_pre_carga.sql) y al final los recrea
(03_restricciones_indices.sql), refresca las vistas de KPI (11_post_carga.sql) y ejecuta validar.py.

Uso:
  python db/cargar_hechos.py                     # años de la variable ANIOS o 2016-2026
  python db/cargar_hechos.py --anios 2023-2025   # solo algunos años
  python db/cargar_hechos.py --sin-validar
"""
import argparse
import io
import os
import sys
import time

import duckdb
import pyarrow as pa
import pyarrow.csv as pacsv

from config import ANIO_FIN, ANIO_INI, COLUMNAS_HECHOS, VUELOS_DIR, conectar, ejecutar_sql, parse_anios

FILAS_POR_LOTE = 200_000


def expresion(col, tipo):
    if tipo == "VARCHAR":                      # cadenas vacías → NULL
        return f"NULLIF(TRIM(CAST({col} AS VARCHAR)), '') AS {col}"
    return f"CAST({col} AS {tipo}) AS {col}"


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def cargar_anio(duck, conn, bitacora, anio):
    ruta = VUELOS_DIR / f"anio={anio}"
    patron = (ruta / "*.parquet").as_posix()
    carga_id = bitacora.execute(
        "INSERT INTO control.bitacora_carga (anio, ruta_origen) VALUES (%s, %s) RETURNING carga_id",
        (anio, str(ruta))).fetchone()[0]
    try:
        filas_origen = duck.sql(f"SELECT count(*) FROM read_parquet('{patron}')").fetchall()[0][0]
        bitacora.execute("UPDATE control.bitacora_carga SET filas_origen = %s WHERE carga_id = %s",
                         (filas_origen, carga_id))
        log(f"  {anio}: {filas_origen:,} filas en el Parquet")

        columnas = ", ".join(c for c, _ in COLUMNAS_HECHOS)
        consulta = (f"SELECT {', '.join(expresion(c, t) for c, t in COLUMNAS_HECHOS)} "
                    f"FROM read_parquet('{patron}')")  # el ETL ya lo escribió ordenado por flight_id
        lector = duck.sql(consulta).to_arrow_reader(FILAS_POR_LOTE)
        opciones = pacsv.WriteOptions(include_header=False)

        with conn.transaction(), conn.cursor() as cur:
            cur.execute("SET LOCAL synchronous_commit = off")
            cur.execute(f"TRUNCATE dw.fact_flights_{anio}")
            enviadas = 0
            with cur.copy(f"COPY dw.fact_flights_{anio} ({columnas}) FROM STDIN WITH (FORMAT csv)") as copy:
                for lote in lector:
                    buf = io.BytesIO()
                    pacsv.write_csv(pa.Table.from_batches([lote]), buf, write_options=opciones)
                    copy.write(buf.getvalue())
                    enviadas += lote.num_rows
                    if enviadas % 2_000_000 < FILAS_POR_LOTE:
                        log(f"  {anio}: {enviadas:,} filas enviadas")
            filas_cargadas = cur.execute(f"SELECT count(*) FROM dw.fact_flights_{anio}").fetchone()[0]

        estado = "ok" if filas_cargadas == filas_origen else "error"
        mensaje = None if estado == "ok" else f"Parquet {filas_origen} ≠ cargadas {filas_cargadas}"
        bitacora.execute(
            "UPDATE control.bitacora_carga SET filas_cargadas = %s, fin = now(), estado = %s, mensaje = %s "
            "WHERE carga_id = %s", (filas_cargadas, estado, mensaje, carga_id))
        log(f"  {anio}: {filas_cargadas:,} filas cargadas → {estado}")
        return estado == "ok"
    except Exception as e:  # se registra y se sigue con el siguiente año
        bitacora.execute("UPDATE control.bitacora_carga SET fin = now(), estado = 'error', mensaje = %s "
                         "WHERE carga_id = %s", (str(e)[:2000], carga_id))
        log(f"  {anio}: ERROR {e}")
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anios", default=os.environ.get("ANIOS", f"{ANIO_INI}-{ANIO_FIN}"))
    ap.add_argument("--sin-validar", action="store_true")
    args = ap.parse_args()

    anios = parse_anios(args.anios)
    disponibles = [a for a in anios if any((VUELOS_DIR / f"anio={a}").glob("*.parquet"))]
    faltantes = sorted(set(anios) - set(disponibles))
    if faltantes:
        log(f"AVISO: no hay Parquet para {faltantes} en {VUELOS_DIR}; se omiten")
    if not disponibles:
        sys.exit(f"No se encontró ningún año para cargar en {VUELOS_DIR}")

    log(f"Años a cargar: {disponibles}")
    duck = duckdb.connect()
    t0 = time.time()
    ok = True
    # conn hace la carga (una transacción por año); bitacora escribe aparte para que el
    # registro de un error no se pierda con el ROLLBACK de la carga.
    with conectar() as conn, conectar() as bitacora:
        log("Quitando PK, FK e índices de fact_flights (10_pre_carga.sql)")
        ejecutar_sql(conn, "10_pre_carga.sql")
        try:
            for anio in disponibles:
                ok &= cargar_anio(duck, conn, bitacora, anio)
        finally:
            log("Recreando PK, FK e índices (03_restricciones_indices.sql)")
            ejecutar_sql(conn, "03_restricciones_indices.sql")
            log("Refrescando vistas de KPI y estadísticas (11_post_carga.sql)")
            ejecutar_sql(conn, "11_post_carga.sql")
    log(f"Carga terminada en {(time.time() - t0) / 60:.1f} min")

    if not args.sin_validar:
        import validar
        ok &= validar.main() == 0
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
