"""Descarga las tablas de referencia de la BTS ("Get Lookup Table") y el catálogo
abierto de aeropuertos de OurAirports (coordenadas). Idempotente.
Uso:  python3 etl/02_descargar_referencias.py
"""
import csv, hashlib, urllib.request
from datetime import datetime, timezone
from config import REF

# Códigos tal como aparecen en los enlaces "Get Lookup Table" de la página de la BTS
# (el nombre de la tabla va cifrado en ROT13 con mayúsculas mixtas).
LOOKUPS = {
    "L_AIRLINE_ID": "Y_NVeYVaR_VQ", "L_AIRPORT": "Y_NVecbeg", "L_AIRPORT_ID": "Y_NVecbeg_VQ",
    "L_AIRPORT_SEQ_ID": "Y_NVecbeg_fRd_VQ", "L_CANCELLATION": "Y_PNaPRYYNgVba",
    "L_CARRIER_HISTORY": "Y_PNeeVRe_UVfgbel", "L_CITY_MARKET_ID": "Y_PVgl_ZNeXRg_VQ",
    "L_DEPARRBLK": "Y_QRcNeeOYX", "L_DISTANCE_GROUP_250": "Y_QVfgNaPR_Tebhc_FID",
    "L_DIVERSIONS": "Y_QViRefVbaf", "L_MONTHS": "Y_ZbagUf", "L_ONTIME_DELAY_GROUPS": "Y_bagVZR_QRYNl_Tebhcf",
    "L_QUARTERS": "Y_dhNegRef", "L_STATE_ABR_AVIATION": "Y_fgNgR_NOe_NiVNgVba", "L_STATE_FIPS": "Y_fgNgR_SVcf",
    "L_UNIQUE_CARRIERS": "Y_haVdhR_PNeeVRef", "L_WEEKDAYS": "Y_jRRXQNlf",
    "L_WORLD_AREA_CODES": "Y_jbeYQ_NeRN_PbQRf", "L_YESNO_RESP": "Y_lRfab_eRfc",
}
BTS = "https://www.transtats.bts.gov/Download_Lookup.asp?Y11x72={}"
OURAIRPORTS = "https://davidmegginson.github.io/ourairports-data/airports.csv"


def bajar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (academic ETL)"})
    datos = urllib.request.urlopen(req, timeout=120).read()
    destino.write_bytes(datos)
    return datos


def main():
    (REF / "lookups").mkdir(parents=True, exist_ok=True)
    filas = []
    fuentes = [(n, BTS.format(c), REF / "lookups" / f"{n}.csv") for n, c in LOOKUPS.items()]
    fuentes.append(("OURAIRPORTS_airports", OURAIRPORTS, REF / "ourairports_airports.csv"))
    for nombre, url, destino in fuentes:
        datos = destino.read_bytes() if destino.exists() else bajar(url, destino)
        n = sum(1 for _ in csv.reader(datos.decode("utf-8", "replace").splitlines())) - 1
        filas.append({"tabla": nombre, "url": url, "archivo": destino.relative_to(REF).as_posix(), "filas": n,
                      "bytes": len(datos), "sha256": hashlib.sha256(datos).hexdigest(),
                      "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        print(f"{nombre:28s} {n:>7,} filas")
    with open(REF / "_manifiesto_referencias.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)


if __name__ == "__main__":
    main()
