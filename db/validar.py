"""Validación de integridad de la base de datos (rol: Data Engineering – Base de datos, Grupo 8).

V01       filas cargadas = filas del Parquet, por año (control.bitacora_carga)
V02-V19   integridad y reglas del modelo en estrella (db/sql/20_validaciones.sql)
V20-V21   cuadre de los KPI de la base contra los marts del ETL (data/marts/*.csv)
Guarda los resultados en control.resultados_validacion y escribe docs/db/reporte_validacion.md.
Devuelve código 1 si falla alguna prueba de severidad "error".

Uso:  python db/validar.py
"""
import csv
import sys
from collections import defaultdict
from datetime import datetime, timezone

from psycopg.rows import dict_row

from config import DOCS_DIR, MARTS_DIR, SQL_DIR, conectar

# (código, descripción, métrica de 20_validaciones.sql, severidad)
PRUEBAS_SQL = [
    ("V02", "Llave primaria de fact_flights declarada", "falta_pk_hechos", "error"),
    ("V03", "flight_id único en toda la tabla de hechos", "flight_id_duplicados", "error"),
    ("V04", "Las 10 llaves foráneas están declaradas", "fk_faltantes", "error"),
    ("V05", "Claves obligatorias sin nulos (fecha, aerolínea, origen, destino)", "claves_nulas", "error"),
    ("V06", "Integridad: fecha_id existe en dim_fecha", "huerfanos_fecha", "error"),
    ("V07", "Integridad: airline_id existe en dim_airline", "huerfanos_aerolinea", "error"),
    ("V08", "Integridad: aeropuerto de origen existe en dim_airport", "huerfanos_origen", "error"),
    ("V09", "Integridad: aeropuerto de destino existe en dim_airport", "huerfanos_destino", "error"),
    ("V10", "Integridad: lookups BTS (distancia, bloques, grupos de retraso, cancelación)", "huerfanos_lookups", "error"),
    ("V11", "Fechas dentro del periodo 2016-01-01 a 2026-09-30", "fuera_de_periodo", "error"),
    ("V12", "dim_fecha: fecha_id coincide con la fecha", "dim_fecha_inconsistente", "error"),
    ("V13", "Cancelado ⇔ tiene código de cancelación", "cancelacion_incoherente", "advertencia"),
    ("V14", "retraso_15 es NULL en cancelados y desviados", "retraso15_en_cancelados_desviados", "advertencia"),
    ("V15", "retraso_15 coincide con retraso_llegada_min >= 15", "retraso15_incoherente", "advertencia"),
    ("V16", "estado_vuelo coherente con cancelado y retraso_15", "estado_incoherente", "advertencia"),
    ("V17", "Distancia positiva", "distancia_no_positiva", "advertencia"),
    ("V18", "Llegada programada posterior a la salida (UTC)", "llegada_antes_de_salida", "advertencia"),
    ("V19", "Aeropuertos sin coordenadas (no aparecen en el mapa)", "aeropuertos_sin_coordenadas", "advertencia"),
]


def resultado(valor, severidad):
    if valor == 0:
        return "OK"
    return "FALLA" if severidad == "error" else "ADVERTENCIA"


def conteo_por_anio(cur):
    """V01: compara filas por año en fact_flights contra la última carga correcta del Parquet."""
    cur.execute("""
        WITH real AS (SELECT fecha_id / 10000 AS anio, count(*) AS filas_bd FROM dw.fact_flights GROUP BY 1),
             parquet AS (SELECT DISTINCT ON (anio) anio, filas_origen
                         FROM control.bitacora_carga WHERE filas_origen IS NOT NULL
                         ORDER BY anio, inicio DESC)
        SELECT coalesce(r.anio, p.anio) AS anio, p.filas_origen AS filas_parquet, coalesce(r.filas_bd, 0) AS filas_bd
        FROM real r FULL JOIN parquet p ON p.anio = r.anio ORDER BY 1""")
    detalle = cur.fetchall()
    descuadres = sum(1 for d in detalle if d["filas_parquet"] != d["filas_bd"])
    return descuadres, detalle


def leer_mart(nombre, llave, medidas, anios):
    ruta = MARTS_DIR / nombre
    if not ruta.exists():
        return None
    total = defaultdict(lambda: [0] * len(medidas))
    with open(ruta, encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            if int(fila["anio"]) in anios:
                k = (fila["anio_mes"], int(fila[llave]))
                for i, m in enumerate(medidas):
                    total[k][i] += int(fila[m] or 0)
    return total


def cuadre(cur, vista, llave_vista, mart, llave_mart, medidas, anios):
    """Cuenta combinaciones (mes, llave) cuyos conteos difieren entre la base y el mart."""
    esperado = leer_mart(mart, llave_mart, medidas, anios)
    if esperado is None:
        return None
    cur.execute(f"SELECT anio_mes, {llave_vista} AS k, {', '.join(medidas)} FROM dw.{vista}")
    bd = {(r["anio_mes"], r["k"]): [r[m] for m in medidas] for r in cur.fetchall()}
    return sum(1 for k in set(bd) | set(esperado) if bd.get(k) != esperado.get(k))


def escribir_reporte(ejecucion, filas, detalle_anios, metricas):
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    fallas = sum(r[5] == "FALLA" for r in filas)
    adv = sum(r[5] == "ADVERTENCIA" for r in filas)
    lineas = [
        "# Reporte de validación de la base de datos",
        "",
        f"Generado por `db/validar.py` el {ejecucion:%Y-%m-%d %H:%M} UTC. "
        f"Filas en `dw.fact_flights`: **{metricas['filas_hechos']:,}**.",
        "",
        f"Resultado: **{len(filas) - fallas - adv} OK · {fallas} con falla · {adv} con advertencia** "
        f"de {len(filas)} pruebas.",
        "",
        "| Código | Prueba | Severidad | Casos | Resultado |",
        "|---|---|---|---:|---|",
    ]
    lineas += [f"| {c} | {p} | {s} | {'' if v is None else f'{v:,}'} | {r} |" for _, c, p, s, v, r in filas]
    lineas += ["", "## Filas por año (V01)", "", "| Año | Filas en el Parquet | Filas en la base | ¿Cuadra? |",
               "|---|---:|---:|---|"]
    for d in detalle_anios:
        fp = "—" if d["filas_parquet"] is None else f"{d['filas_parquet']:,}"
        lineas.append(f"| {d['anio']} | {fp} | {d['filas_bd']:,} | "
                      f"{'sí' if d['filas_parquet'] == d['filas_bd'] else 'NO'} |")
    lineas += ["", "Las advertencias (V13-V19) señalan casos que vienen así de la fuente y que el ETL conservó "
               "con banderas `f_*`; no rompen la integridad del modelo.", ""]
    (DOCS_DIR / "reporte_validacion.md").write_text("\n".join(lineas), encoding="utf-8")


def main():
    ejecucion = datetime.now(timezone.utc).replace(microsecond=0)
    print("Validando la base de datos (puede tardar varios minutos con el dataset completo)…", flush=True)
    with conectar() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute((SQL_DIR / "20_validaciones.sql").read_text(encoding="utf-8"))
        metricas = cur.fetchone()
        descuadres, detalle_anios = conteo_por_anio(cur)
        anios = {d["anio"] for d in detalle_anios if d["filas_bd"] > 0}

        filas = [(ejecucion, "V01", "Filas cargadas = filas del Parquet (por año)", "error", descuadres,
                  resultado(descuadres, "error"))]
        for codigo, prueba, metrica, severidad in PRUEBAS_SQL:
            v = metricas[metrica]
            filas.append((ejecucion, codigo, prueba, severidad, v, resultado(v, severidad)))

        for codigo, prueba, args in [
            ("V20", "Cuadre con mart_mensual_aerolinea (vuelos, cancelados, desviados, retrasados)",
             ("mv_kpi_aerolinea_mes", "airline_id", "mart_mensual_aerolinea.csv", "airline_id",
              ["vuelos_programados", "cancelados", "desviados", "retrasados_15"])),
            ("V21", "Cuadre con mart_mensual_aeropuerto (salidas, cancelados, salidas retrasadas)",
             ("mv_kpi_aeropuerto_mes", "airport_id", "mart_mensual_aeropuerto.csv", "airport_id",
              ["salidas_programadas", "cancelados", "salidas_retrasadas_15"])),
        ]:
            v = cuadre(cur, *args, anios)
            if v is None:
                filas.append((ejecucion, codigo, prueba + " — mart no encontrado", "advertencia", None, "ADVERTENCIA"))
            else:
                filas.append((ejecucion, codigo, prueba, "error", v, resultado(v, "error")))

        cur.executemany("INSERT INTO control.resultados_validacion "
                        "(ejecucion, codigo, prueba, severidad, valor, resultado) VALUES (%s, %s, %s, %s, %s, %s)",
                        filas)

    for _, c, p, _, v, r in filas:
        print(f"  {c} {r:<11} {'' if v is None else v:>10}  {p}")
    escribir_reporte(ejecucion, filas, detalle_anios, metricas)
    print(f"Reporte: {DOCS_DIR / 'reporte_validacion.md'}")
    return 1 if any(r[5] == "FALLA" for r in filas) else 0


if __name__ == "__main__":
    sys.exit(main())
