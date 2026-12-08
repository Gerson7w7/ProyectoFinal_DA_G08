"""Orquestador del ETL completo (Data Engineering – Extracción y ETL, Grupo 8).
Ejecuta los pasos en orden; todos son idempotentes (se pueden repetir sin duplicar datos).
Uso:  python3 etl/run_etl.py            # todo
      python3 etl/run_etl.py --desde 06 # a partir de un paso
"""
import argparse, subprocess, sys, time
from pathlib import Path

PASOS = ["01_descargar_vuelos.py", "02_descargar_referencias.py", "03_aeropuertos.py", "04_clima.py",
         "05_calendario_referencias.py", "06_transformar.py", "07_pruebas_calidad.py", "08_diccionario.py", "09_documentacion.py"]

ap = argparse.ArgumentParser(); ap.add_argument("--desde", default="01"); args = ap.parse_args()
aqui = Path(__file__).resolve().parent
for p in PASOS:
    if p[:2] < args.desde:
        continue
    t0 = time.time(); print(f"\n=== {p} ===", flush=True)
    r = subprocess.run([sys.executable, str(aqui / p)], cwd=aqui)
    print(f"--- {p}: código {r.returncode} en {time.time() - t0:.0f} s", flush=True)
    if r.returncode != 0:
        sys.exit(r.returncode)
