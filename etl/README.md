# ETL — Vuelos BTS 2016-2026 (Grupo 8 · Data Engineering: Extracción y ETL)

Pipeline reproducible e idempotente en Python + DuckDB que descarga, limpia, integra y publica
los vuelos de la BTS (Reporting Carrier On-Time Performance) con tablas de referencia,
zonas horarias, festivos y clima diario de NOAA.

## Ejecutar
```bash
pip install -r etl/requirements.txt
python3 etl/run_etl.py              # todo (≈ 1.5 h: la descarga de la BTS es lo más lento)
python3 etl/run_etl.py --desde 06   # solo transformación, pruebas y documentación (≈ 20 min)
```
Requisitos: Python 3.10+, ~40 GB libres durante la ejecución (la base de trabajo DuckDB es temporal), 16 GB de RAM recomendados.

## Pasos
| Script | Qué hace | Salida |
|---|---|---|
| `01_descargar_vuelos.py` | Descarga los 129 meses (2016-01 a 2026-09) de la BTS y los pasa a Parquet (65 columnas como texto) | `data/raw/vuelos/`, `_manifiesto_vuelos.csv` |
| `02_descargar_referencias.py` | 19 tablas *Get Lookup Table* de la BTS + coordenadas de OurAirports | `data/ref/` |
| `03_aeropuertos.py` | Aeropuertos usados con coordenadas, zona horaria IANA y estación NOAA | `data/ref/aeropuertos.parquet` |
| `04_clima.py` | Clima diario NOAA GHCN-Daily por aeropuerto y banderas de clima adverso | `data/clima/clima_diario.parquet` |
| `05_calendario_referencias.py` | Calendario con festivos de EE. UU., aerolíneas y lookups traducidos | `data/clean/ref/` |
| `06_transformar.py` + `sql/10…60` | Tipado, duplicados, validación, UTC, derivadas, clima y publicación | `data/clean/`, `data/marts/` |
| `07_pruebas_calidad.py` | 19 pruebas automáticas y métricas antes/después | `data/clean/_pruebas_calidad.csv` |
| `08_diccionario.py` | Diccionario de datos | `docs/etl/diccionario_vuelos_limpios.*` |
| `09_documentacion.py` | Resumen ETL y reporte de calidad | `docs/etl/*.md` |
