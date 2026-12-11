# Proyecto Final – Análisis de Datos (Grupo 8)

Vuelos domésticos de EE. UU. (BTS On-Time Performance), 2016-01 a 2026-09, con metodología CRISP-DM.

## Estructura
| Carpeta | Contenido |
|---|---|
| `etl/` | Pipeline de extracción y transformación (Python + DuckDB). Ver `etl/README.md`. |
| `docs/etl/` | Resumen de transformaciones, reporte de calidad, diccionario de datos y guía de entrega al equipo (`LEEME_entrega_equipo.md`). |
| `data/clean/ref/` | Tablas de referencia/dimensiones (fechas, aerolíneas, aeropuertos, causas, grupos). |
| `data/clean/muestra/` | Muestras del dataset limpio (julio 2025 completo y 50k filas aleatorias). |
| `data/marts/` | Agregados listos para dashboard (aerolínea, aeropuerto, hora, calendario/clima). |
| `data/clima/` | Clima diario por aeropuerto (NOAA GHCN-Daily). |
| `db/` + `docker-compose.yml` | Modelo en estrella en PostgreSQL 16 con Docker: esquema, carga (COPY), validación y monitoreo. Ver `db/README.md`. |
| `docs/db/` | Diagrama físico, decisiones del modelo, manual técnico de instalación, manual de operación y reporte de validación. |

## Datos pesados
El dataset limpio completo (`data/clean/vuelos_limpios/`, ~4.1 GB en Parquet particionado por año) y los datos crudos **no** están en el repositorio. El dataset limpio está en Drive: **[vuelos_limpios (Google Drive)](https://drive.google.com/drive/folders/1Z41M_DIOibXy6aneXgYjWjf1KjwVF9qE?usp=drive_link)**. Descarga la carpeta completa y colócala en `data/clean/vuelos_limpios/` sin renombrar las subcarpetas `anio=AAAA`. Los datos crudos no se comparten; se regeneran junto con todo lo demás con:

```bash
pip install -r etl/requirements.txt
python3 etl/run_etl.py
```

Resultado: 69,560,964 filas crudas → 69,560,947 limpias + 17 en cuarentena; 19/19 pruebas de calidad aprobadas.

## Base de datos (modelo en estrella)
Requiere Docker Desktop y el dataset limpio en `data/clean/vuelos_limpios/`.

```bash
cp .env.example .env
docker compose up -d
docker compose --profile carga run --rm cargador
```

Crea en PostgreSQL `fact_flights` (particionada por año) y 7 dimensiones (fecha, aerolínea, aeropuerto y lookups de la BTS),
carga los datos y ejecuta 21 validaciones de integridad. Detalle en [docs/db/manual_instalacion.md](docs/db/manual_instalacion.md).
