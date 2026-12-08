"""Construye la tabla de aeropuertos usados en los vuelos: identificador BTS, código,
nombre, ciudad, estado, coordenadas (OurAirports), zona horaria IANA (timezonefinder)
y estación meteorológica GHCN-Daily más cercana (NOAA).
Salida: data/ref/aeropuertos.parquet y .csv
Uso:  python3 etl/03_aeropuertos.py
"""
import math, urllib.request
import duckdb, pandas as pd
from timezonefinder import TimezoneFinder
from config import REF, CLIMA, VUELOS_RAW

NOAA = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/"
PREFIJOS_AEROPUERTO = ("USW", "RQW", "VQW", "GQW", "CQW", "AQW")   # estaciones de primer orden (aeropuertos)


def cache(nombre):
    ruta = CLIMA / nombre
    if not ruta.exists():
        CLIMA.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(NOAA + nombre, ruta)
    return ruta


def estaciones_ghcn():
    st = pd.read_fwf(cache("ghcnd-stations.txt"), header=None, colspecs=[(0, 11), (12, 20), (21, 30), (41, 71)],
                     names=["station", "lat", "lon", "name"])
    inv = pd.read_fwf(cache("ghcnd-inventory.txt"), header=None, colspecs=[(0, 11), (31, 35), (36, 40), (41, 45)],
                      names=["station", "element", "first", "last"])
    ok = inv[(inv.element.isin(["PRCP", "TMAX"])) & (inv["first"] <= 2016) & (inv["last"] >= 2026)]
    ok = ok.groupby("station").element.nunique()
    st = st[st.station.isin(ok[ok == 2].index)].copy()          # con lluvia y temperatura 2016-2026
    st["primer_orden"] = st.station.str.startswith(PREFIJOS_AEROPUERTO)
    return st.reset_index(drop=True)


def haversine(lat1, lon1, lat2, lon2):
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(a))


def main():
    con = duckdb.connect()
    usados = con.sql(f"""
        WITH v AS (
          SELECT OriginAirportID AS id, Origin AS codigo, OriginCityName AS ciudad, OriginState AS estado, FlightDate AS f
          FROM read_parquet('{VUELOS_RAW}/*.parquet')
          UNION ALL
          SELECT DestAirportID, Dest, DestCityName, DestState, FlightDate FROM read_parquet('{VUELOS_RAW}/*.parquet'))
        SELECT TRY_CAST(id AS INTEGER) AS airport_id,
               arg_max(codigo, f) AS codigo, arg_max(ciudad, f) AS ciudad, arg_max(estado, f) AS estado,
               string_agg(DISTINCT codigo, '|') AS codigos_historicos, count(*) AS apariciones,
               min(f) AS primera_fecha, max(f) AS ultima_fecha
        FROM v GROUP BY 1""").df()

    lk = pd.read_csv(REF / "lookups" / "L_AIRPORT_ID.csv", dtype=str, encoding="latin-1")   # la BTS publica en Latin-1
    lk["airport_id"] = lk.Code.astype(int)
    lk["nombre"] = lk.Description.str.split(": ", n=1).str[1]
    usados = usados.merge(lk[["airport_id", "nombre"]], on="airport_id", how="left")

    oa = pd.read_csv(REF / "ourairports_airports.csv", dtype=str, keep_default_na=False)
    oa = oa[oa.type.isin(["large_airport", "medium_airport", "small_airport", "seaplane_base", "heliport"])]
    oa["rango"] = oa.type.map({"large_airport": 0, "medium_airport": 1, "small_airport": 2, "seaplane_base": 3, "heliport": 4})
    por_iata = oa[oa.iata_code != ""].sort_values("rango").drop_duplicates("iata_code").set_index("iata_code")
    por_local = oa[(oa.iso_country == "US") & (oa.local_code != "")].sort_values("rango").drop_duplicates("local_code").set_index("local_code")
    por_ident = oa.drop_duplicates("ident").set_index("ident", drop=False)
    # Aeropuertos sin entrada en OurAirports (cerrados): coordenadas tomadas manualmente de la ficha pública del aeropuerto.
    MANUAL = {"ISN": (48.1781, -103.6422, "KISN", "manual (Sloulin Field, cerrado en 2019)")}

    def coords(cod):
        for fuente, tabla, clave in (("ourairports_iata", por_iata, cod), ("ourairports_local_code", por_local, cod),
                                     ("ourairports_ident_K", por_ident, "K" + cod)):
            if clave in tabla.index:
                r = tabla.loc[clave]
                return float(r.latitude_deg), float(r.longitude_deg), r.ident, fuente
        if cod in MANUAL:
            return MANUAL[cod]
        return None, None, None, "sin_coordenadas"

    usados[["lat", "lon", "icao_o_ident", "fuente_coordenadas"]] = usados.codigo.apply(lambda c: pd.Series(coords(c)))
    tf = TimezoneFinder()
    usados["zona_horaria"] = [tf.timezone_at(lat=a, lng=o) if pd.notna(a) else None for a, o in zip(usados.lat, usados.lon)]

    st = estaciones_ghcn()
    est, dist, tipo = [], [], []
    for a, o in zip(usados.lat, usados.lon):
        if pd.isna(a):
            est.append(None); dist.append(None); tipo.append(None); continue
        cand = st[(st.lat.between(a - 1, a + 1)) & (st.lon.between(o - 1.5, o + 1.5))].copy()
        if cand.empty:
            est.append(None); dist.append(None); tipo.append(None); continue
        cand["d"] = [haversine(a, o, x, y) for x, y in zip(cand.lat, cand.lon)]
        primer = cand[cand.primer_orden & (cand.d <= 30)]
        mejor = (primer if not primer.empty else cand).nsmallest(1, "d").iloc[0]
        if mejor.d > 50:
            est.append(None); dist.append(None); tipo.append(None); continue
        est.append(mejor.station); dist.append(round(mejor.d, 2)); tipo.append("primer_orden" if mejor.primer_orden else "cercana")
    usados["estacion_ghcn"], usados["dist_estacion_km"], usados["tipo_estacion"] = est, dist, tipo

    usados = usados.sort_values("apariciones", ascending=False)
    usados.to_parquet(REF / "aeropuertos.parquet", index=False)
    usados.to_csv(REF / "aeropuertos.csv", index=False)
    n = len(usados); vu = usados.apariciones.sum()
    print(f"aeropuertos usados: {n}")
    print(f"con coordenadas: {usados.lat.notna().sum()} ({usados.loc[usados.lat.notna(), 'apariciones'].sum() / vu:.2%} de las apariciones)")
    print(f"con zona horaria: {usados.zona_horaria.notna().sum()}")
    print(f"con estación GHCN: {usados.estacion_ghcn.notna().sum()} ({usados.loc[usados.estacion_ghcn.notna(), 'apariciones'].sum() / vu:.2%} de las apariciones)")
    print(usados[usados.lat.isna()][["airport_id", "codigo", "ciudad", "apariciones"]].to_string())


if __name__ == "__main__":
    main()
