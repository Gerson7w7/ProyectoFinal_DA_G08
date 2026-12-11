"""Configuración común de la base de datos (rol: Data Engineering – Base de datos e infraestructura, Grupo 8).

La conexión usa las variables estándar de PostgreSQL (PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE).
Dentro de Docker las define docker-compose.yml; fuera de Docker se toman de .env si existe.
"""
import os
import re
from pathlib import Path

import psycopg

DB_DIR = Path(__file__).resolve().parent
RAIZ = DB_DIR.parent
SQL_DIR = DB_DIR / "sql"


def _cargar_env():
    """Lee .env de la raíz del proyecto (solo claves que no estén ya definidas)."""
    env = RAIZ / ".env"
    if env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                clave, valor = linea.split("=", 1)
                os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


_cargar_env()
os.environ.setdefault("PGHOST", "localhost")
os.environ.setdefault("PGPORT", os.environ.get("PG_PORT", "5432"))
os.environ.setdefault("PGUSER", os.environ.get("POSTGRES_USER", "postgres"))
os.environ.setdefault("PGDATABASE", os.environ.get("POSTGRES_DB", "vuelos_dw"))
if "POSTGRES_PASSWORD" in os.environ:
    os.environ.setdefault("PGPASSWORD", os.environ["POSTGRES_PASSWORD"])

VUELOS_DIR = Path(os.environ.get("VUELOS_DIR", RAIZ / "data" / "clean" / "vuelos_limpios"))
MARTS_DIR = Path(os.environ.get("MARTS_DIR", RAIZ / "data" / "marts"))
DOCS_DIR = Path(os.environ.get("DOCS_DIR", RAIZ / "docs" / "db"))

# Periodo asignado al Grupo 8 (una partición por año en dw.fact_flights)
ANIO_INI, ANIO_FIN = 2016, 2026

# Columnas de dw.fact_flights y su tipo en DuckDB al leer el Parquet.
# Deben coincidir (mismo orden) con db/sql/01_esquema.sql.
COLUMNAS_HECHOS = [
    ("flight_id", "BIGINT"), ("fecha_id", "INTEGER"), ("airline_id", "INTEGER"),
    ("origin_airport_id", "INTEGER"), ("destination_airport_id", "INTEGER"),
    ("grupo_distancia", "SMALLINT"), ("bloque_salida", "VARCHAR"), ("bloque_llegada", "VARCHAR"),
    ("grupo_retraso_salida", "SMALLINT"), ("grupo_retraso_llegada", "SMALLINT"), ("codigo_cancelacion", "VARCHAR"),
    ("numero_vuelo", "INTEGER"), ("matricula", "VARCHAR"), ("ruta", "VARCHAR"),
    ("salida_prog_local", "TIMESTAMP"), ("salida_real_local", "TIMESTAMP"),
    ("llegada_prog_local", "TIMESTAMP"), ("llegada_real_local", "TIMESTAMP"),
    ("salida_prog_utc", "TIMESTAMP"), ("llegada_prog_utc", "TIMESTAMP"),
    ("hora_salida_prog", "SMALLINT"), ("franja_horaria", "VARCHAR"),
    ("distancia_millas", "DOUBLE"), ("distancia_km", "DOUBLE"),
    ("duracion_prog_min", "INTEGER"), ("duracion_real_min", "INTEGER"), ("tiempo_aire_min", "INTEGER"),
    ("taxi_salida_min", "INTEGER"), ("taxi_llegada_min", "INTEGER"),
    ("retraso_salida_min", "INTEGER"), ("retraso_llegada_min", "INTEGER"), ("retraso_total_min", "INTEGER"),
    ("minutos_recuperados_en_vuelo", "INTEGER"),
    ("retraso_aerolinea_min", "INTEGER"), ("retraso_clima_min", "INTEGER"), ("retraso_nas_min", "INTEGER"),
    ("retraso_seguridad_min", "INTEGER"), ("retraso_avion_tardio_min", "INTEGER"),
    ("aterrizajes_desvio", "SMALLINT"), ("tiempo_extra_puerta_min", "INTEGER"),
    ("salida_retrasada_15", "BOOLEAN"), ("retraso_15", "BOOLEAN"), ("cancelado", "BOOLEAN"),
    ("desviado", "BOOLEAN"), ("regreso_a_puerta", "BOOLEAN"),
    ("estado_vuelo", "VARCHAR"), ("categoria_retraso", "VARCHAR"), ("causa_principal_retraso", "VARCHAR"),
    ("clima_origen_precip_mm", "DOUBLE"), ("clima_origen_nieve_mm", "DOUBLE"),
    ("clima_origen_temp_max_c", "DOUBLE"), ("clima_origen_racha_max_ms", "DOUBLE"),
    ("clima_origen_adverso", "BOOLEAN"), ("clima_origen_indice_adverso", "SMALLINT"),
    ("clima_destino_precip_mm", "DOUBLE"), ("clima_destino_nieve_mm", "DOUBLE"),
    ("clima_destino_adverso", "BOOLEAN"), ("clima_destino_indice_adverso", "SMALLINT"),
    ("f_duracion_prog_invalida", "BOOLEAN"), ("f_tiempos_invalidos", "BOOLEAN"),
    ("f_sin_retraso_llegada", "BOOLEAN"), ("f_retraso_extremo", "BOOLEAN"),
    ("f_causas_inconsistentes", "BOOLEAN"), ("f_cancelado_con_salida", "BOOLEAN"),
    ("f_horario_prog_imposible", "BOOLEAN"), ("f_llegada_prog_no_coincide", "BOOLEAN"),
    ("f_salida_real_no_coincide", "BOOLEAN"),
]


def conectar(autocommit=True):
    return psycopg.connect(autocommit=autocommit, application_name="g08_db")


def ejecutar_sql(conn, nombre):
    """Ejecuta un script de db/sql/ (sin metacomandos de psql)."""
    sql = (SQL_DIR / nombre).read_text(encoding="utf-8")
    conn.execute(sql)


def parse_anios(texto):
    """'2016-2026' o '2019,2023-2025' → lista ordenada de años dentro del periodo."""
    anios = set()
    for parte in re.split(r"[,\s]+", texto.strip()):
        if not parte:
            continue
        if "-" in parte:
            ini, fin = (int(x) for x in parte.split("-", 1))
            anios.update(range(ini, fin + 1))
        else:
            anios.add(int(parte))
    fuera = sorted(a for a in anios if not ANIO_INI <= a <= ANIO_FIN)
    if fuera:
        raise ValueError(f"Años fuera del periodo {ANIO_INI}-{ANIO_FIN}: {fuera}")
    return sorted(anios)
