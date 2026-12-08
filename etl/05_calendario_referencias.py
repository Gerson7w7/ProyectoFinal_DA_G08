"""Genera las tablas de referencia limpias que usan el ETL y el modelo en estrella:
  - ref_fechas: calendario 2016-2026 con semana ISO, trimestre, temporada y festivos federales de EE. UU.
  - ref_aerolineas: aerolíneas presentes en los vuelos con su nombre oficial (L_AIRLINE_ID / L_UNIQUE_CARRIERS).
  - ref_aeropuertos: copia de data/ref/aeropuertos.parquet (coordenadas, zona horaria, estación).
  - ref_causas_cancelacion, ref_grupos_retraso, ref_grupos_distancia, ref_bloques_horarios: lookups traducidos.
Salida: data/clean/ref/*.parquet  (+ .csv para el equipo de BI)
Uso:  python3 etl/05_calendario_referencias.py
"""
import duckdb, holidays, pandas as pd
from config import REF, CLEAN, VUELOS_RAW, ANIO_INI, ANIO_FIN

SALIDA = CLEAN / "ref"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
TEMPORADA = {12: "invierno", 1: "invierno", 2: "invierno", 3: "primavera", 4: "primavera", 5: "primavera",
             6: "verano", 7: "verano", 8: "verano", 9: "otoño", 10: "otoño", 11: "otoño"}


def lookup(nombre):
    return pd.read_csv(REF / "lookups" / f"{nombre}.csv", dtype=str, encoding="latin-1")


def guardar(df, nombre):
    df.to_parquet(SALIDA / f"{nombre}.parquet", index=False)
    df.to_csv(SALIDA / f"{nombre}.csv", index=False)
    print(f"{nombre:26s} {len(df):>6,} filas")


def calendario():
    fest = holidays.US(years=range(ANIO_INI, ANIO_FIN + 1), observed=True)   # festivos federales (incluye el día observado)
    f = pd.DataFrame({"fecha": pd.date_range(f"{ANIO_INI}-01-01", f"{ANIO_FIN}-12-31", freq="D")})
    f["fecha_id"] = f.fecha.dt.strftime("%Y%m%d").astype(int)
    f["anio"] = f.fecha.dt.year
    f["trimestre"] = f.fecha.dt.quarter
    f["mes"] = f.fecha.dt.month
    f["nombre_mes"] = f.mes.map(lambda m: MESES[m - 1])
    f["anio_mes"] = f.fecha.dt.strftime("%Y-%m")
    iso = f.fecha.dt.isocalendar()
    f["semana_iso"], f["anio_iso"] = iso.week.astype(int), iso.year.astype(int)
    f["dia_mes"] = f.fecha.dt.day
    f["dia_semana"] = f.fecha.dt.day_of_week + 1                      # 1 = lunes … 7 = domingo (igual que la BTS)
    f["nombre_dia"] = f.dia_semana.map(lambda d: DIAS[d - 1])
    f["fin_de_semana"] = f.dia_semana >= 6
    f["temporada"] = f.mes.map(TEMPORADA)
    f["dia_festivo"] = f.fecha.dt.date.map(lambda d: d in fest)
    f["nombre_festivo"] = f.fecha.dt.date.map(lambda d: fest.get(d))
    # ventana de viaje alrededor de un festivo (±3 días), donde suele subir la demanda
    fechas_fest = f.loc[f.dia_festivo, "fecha"]
    f["dias_a_festivo_mas_cercano"] = f.fecha.map(lambda d: int((fechas_fest - d).dt.days.abs().min()))
    f["ventana_festiva"] = f.dias_a_festivo_mas_cercano <= 3
    f["fecha"] = f.fecha.dt.date
    return f


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    guardar(calendario(), "ref_fechas")

    con = duckdb.connect()
    usadas = con.sql(f"""
        SELECT TRY_CAST(DOT_ID_Reporting_Airline AS INTEGER) AS airline_id,
               arg_max(Reporting_Airline, FlightDate) AS codigo, string_agg(DISTINCT Reporting_Airline, '|') AS codigos_historicos,
               count(*) AS vuelos, min(FlightDate) AS primera_fecha, max(FlightDate) AS ultima_fecha
        FROM read_parquet('{VUELOS_RAW}/*.parquet') GROUP BY 1""").df()
    la = lookup("L_AIRLINE_ID"); la["airline_id"] = la.Code.astype(int)
    la["nombre"] = la.Description.str.rsplit(": ", n=1).str[0]
    uc = lookup("L_UNIQUE_CARRIERS").rename(columns={"Code": "codigo", "Description": "nombre_comercial"})
    aer = usadas.merge(la[["airline_id", "nombre"]], on="airline_id", how="left").merge(uc, on="codigo", how="left")
    guardar(aer.sort_values("vuelos", ascending=False), "ref_aerolineas")

    guardar(pd.read_parquet(REF / "aeropuertos.parquet"), "ref_aeropuertos")

    canc = lookup("L_CANCELLATION").rename(columns={"Code": "codigo_cancelacion", "Description": "descripcion_bts"})
    canc["causa_cancelacion"] = canc.codigo_cancelacion.map({"A": "aerolínea", "B": "clima", "C": "sistema nacional de aviación", "D": "seguridad"})
    guardar(canc, "ref_causas_cancelacion")
    g = lookup("L_ONTIME_DELAY_GROUPS").rename(columns={"Code": "grupo_retraso", "Description": "descripcion_bts"})
    guardar(g, "ref_grupos_retraso")
    d = lookup("L_DISTANCE_GROUP_250").rename(columns={"Code": "grupo_distancia", "Description": "descripcion_bts"})
    guardar(d, "ref_grupos_distancia")
    b = lookup("L_DEPARRBLK").rename(columns={"Code": "bloque_horario", "Description": "descripcion_bts"})
    guardar(b, "ref_bloques_horarios")


if __name__ == "__main__":
    main()
