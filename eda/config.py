"""Rutas, conexión a DuckDB y estilo de gráficas que usan los notebooks del EDA.
Dataset completo: variable de entorno EDA_DATOS_VUELOS o, si no está, data/clean/vuelos_limpios/.
Si no se encuentra, se usa la muestra de julio 2025 de data/clean/muestra/.
"""
from __future__ import annotations

import os
from pathlib import Path

import duckdb
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DIR_EDA = Path(__file__).resolve().parent
DIR_REPO = DIR_EDA.parent
DIR_DATA = DIR_REPO / "data"
DIR_FIG = DIR_EDA / "figuras"
DIR_RES = DIR_EDA / "resultados"
DIR_FIG.mkdir(exist_ok=True)
DIR_RES.mkdir(exist_ok=True)

RUTA_VUELOS = Path(os.environ.get("EDA_DATOS_VUELOS", DIR_DATA / "clean" / "vuelos_limpios"))
RUTA_MUESTRA = DIR_DATA / "clean" / "muestra" / "vuelos_limpios_2025_07.parquet"
RUTA_REF = DIR_DATA / "clean" / "ref"
RUTA_CLIMA = DIR_DATA / "clima" / "clima_diario.parquet"

# colores de las categorías acordadas
ORDEN_CATEGORIAS = ["a_tiempo", "leve", "moderado", "severo", "cancelado", "desviado", "sin_dato"]
COLORES_CATEGORIAS = {
    "a_tiempo": "#2a9d8f", "leve": "#e9c46a", "moderado": "#f4a261", "severo": "#e76f51",
    "cancelado": "#6d597a", "desviado": "#457b9d", "sin_dato": "#adb5bd",
}
# expresiones SQL que se repiten (retraso_15 es NULL en cancelados y desviados, avg los ignora)
PCT_RETRASO = "round(100.0*avg(retraso_15::INT), 2)"
PCT_PUNTUALIDAD = "round(100.0*count(*) FILTER (WHERE NOT retraso_15)/count(retraso_15), 2)"
PCT_CANCELADOS = "round(100.0*avg(cancelado::INT), 2)"
METRICAS = f"""count(*) AS vuelos, {PCT_RETRASO} AS pct_retraso_15, {PCT_CANCELADOS} AS pct_cancelados,
  round(avg(retraso_llegada_min), 2) AS retraso_llegada_medio,
  round(100.0*avg((categoria_retraso='severo')::INT), 2) AS pct_severo"""
# minutos de retraso por vuelo operado: los adelantos cuentan como 0
MIN_RETRASO_POR_VUELO = "round(avg(greatest(retraso_llegada_min, 0)), 2)"

FESTIVOS_ES = {
    "New Year's Day": "Año Nuevo", "Martin Luther King Jr. Day": "Martin Luther King", "Washington's Birthday": "Día de Washington",
    "Memorial Day": "Memorial Day", "Juneteenth National Independence Day": "Juneteenth", "Independence Day": "Día de la Independencia",
    "Labor Day": "Día del Trabajo", "Columbus Day": "Día de Colón", "Veterans Day": "Día de los Veteranos",
    "Thanksgiving": "Acción de Gracias", "Thanksgiving Day": "Acción de Gracias", "Christmas Day": "Navidad",
}
TIPOS_AEROPUERTO_ES = {"large_airport": "grande", "medium_airport": "mediano", "small_airport": "pequeño",
                       "seaplane_base": "base de hidroaviones", "sin dato": "sin dato"}
NOMBRES_DIA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
NOMBRES_MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def conectar(memoria: str = "8GB") -> tuple[duckdb.DuckDBPyConnection, str]:
    """Crea las vistas vuelos, aeropuertos, aerolineas y clima. Devuelve (con, fuente)."""
    con = duckdb.connect()
    con.execute("SET enable_progress_bar=false")
    con.execute("SET enable_progress_bar_print=false")
    con.execute(f"SET memory_limit='{memoria}'")
    con.execute("SET preserve_insertion_order=false")
    archivos = sorted(RUTA_VUELOS.glob("anio=*/*.parquet")) if RUTA_VUELOS.exists() else []
    if archivos:
        patron = str(RUTA_VUELOS / "anio=*" / "*.parquet")
        con.execute(f"CREATE VIEW vuelos AS SELECT * FROM read_parquet('{patron}', hive_partitioning=true)")
        fuente = "completo"
    else:
        print(f"No se encontró {RUTA_VUELOS}, se usa la muestra {RUTA_MUESTRA.name}")
        con.execute(f"CREATE VIEW vuelos AS SELECT * FROM read_parquet('{RUTA_MUESTRA}')")
        fuente = "muestra_2025_07"
    con.execute(f"CREATE VIEW aeropuertos AS SELECT * FROM read_parquet('{RUTA_REF / 'ref_aeropuertos.parquet'}')")
    con.execute(f"CREATE VIEW aerolineas AS SELECT * FROM read_parquet('{RUTA_REF / 'ref_aerolineas.parquet'}')")
    con.execute(f"CREATE VIEW clima AS SELECT * FROM read_parquet('{RUTA_CLIMA}')")
    n = con.execute("SELECT count(*) FROM vuelos").fetchone()[0]
    print(f"Datos: {fuente}, {n:,} vuelos")
    return con, fuente


def registrar_ref(con: duckdb.DuckDBPyConnection) -> None:
    """Vistas de las tablas de referencia que no crea conectar(): fechas, bloques, grupos, causas y OurAirports."""
    con.execute(f"CREATE OR REPLACE VIEW fechas AS SELECT * FROM read_parquet('{RUTA_REF / 'ref_fechas.parquet'}')")
    con.execute(f"CREATE OR REPLACE VIEW bloques AS SELECT * FROM read_csv('{RUTA_REF / 'ref_bloques_horarios.csv'}')")
    con.execute(f"CREATE OR REPLACE VIEW g_retraso AS SELECT * FROM read_csv('{RUTA_REF / 'ref_grupos_retraso.csv'}')")
    con.execute(f"CREATE OR REPLACE VIEW g_distancia AS SELECT * FROM read_csv('{RUTA_REF / 'ref_grupos_distancia.csv'}')")
    con.execute(f"CREATE OR REPLACE VIEW causas_canc AS SELECT * FROM read_csv('{RUTA_REF / 'ref_causas_cancelacion.csv'}')")
    con.execute(f"CREATE OR REPLACE VIEW oa AS SELECT * FROM read_csv('{DIR_DATA / 'ref' / 'ourairports_airports.csv'}')")


def vista_codigo_actual(con: duckdb.DuckDBPyConnection) -> None:
    """Vista vuelos_c: igual a vuelos, pero origen, destino y ruta con el código actual del catálogo.
    El aeropuerto 14027 pasó de PBI a DJT en agosto de 2026 y agrupar por el código de los vuelos lo parte en dos."""
    con.execute("""CREATE OR REPLACE VIEW vuelos_c AS
        SELECT v.* REPLACE (o.codigo AS origen, d.codigo AS destino, o.codigo || '-' || d.codigo AS ruta)
        FROM vuelos v JOIN aeropuertos o ON o.airport_id = v.origin_airport_id
                      JOIN aeropuertos d ON d.airport_id = v.destination_airport_id""")


def q(con: duckdb.DuckDBPyConnection, sql: str) -> pd.DataFrame:
    """Consulta a DataFrame (solo para resultados ya agregados)."""
    return con.execute(sql).df()


def estilo() -> None:
    """Estilo común de las gráficas."""
    matplotlib.rcParams.update({
        "figure.figsize": (11, 5.5), "figure.dpi": 110, "savefig.dpi": 130,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.labelsize": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "font.family": "DejaVu Sans",
    })
    sns.set_palette("deep")


def guardar_fig(fig: plt.Figure, nombre: str) -> Path:
    """PNG en eda/figuras/."""
    ruta = DIR_FIG / f"{nombre}.png"
    fig.savefig(ruta, bbox_inches="tight", facecolor="white")
    return ruta


def guardar_tabla(df: pd.DataFrame, nombre: str) -> Path:
    """CSV en eda/resultados/ (de aquí salen las cifras del informe)."""
    ruta = DIR_RES / f"{nombre}.csv"
    df.to_csv(ruta, index=False)
    return ruta


def fmt_miles(x, _pos=None) -> str:
    return f"{x:,.0f}"


def wilson(x, n, z: float = 1.96):
    """Intervalo de Wilson al 95 % para una proporción, en %. Sirve con arrays de pandas o numpy."""
    import numpy as np
    x = np.asarray(x, dtype=float); n = np.asarray(n, dtype=float)
    p = x / n
    centro = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    margen = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return 100 * (centro - margen), 100 * (centro + margen)


def nota_fuente(ax, texto: str = "Fuente: BTS On-Time Performance (vuelos_limpios). Retraso = llegada con 15 min o más.") -> None:
    """Pie de fuente pequeño debajo del gráfico."""
    ax.annotate(texto, xy=(0, -0.13), xycoords="axes fraction", fontsize=7.5, color="#555555", va="top")
