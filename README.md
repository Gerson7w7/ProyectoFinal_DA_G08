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

## Datos pesados
El dataset limpio completo (`data/clean/vuelos_limpios/`, ~4.1 GB en Parquet particionado por año) y los datos crudos **no** están en el repositorio. Se comparten por Drive o se regeneran con:

```bash
pip install -r etl/requirements.txt
python3 etl/run_etl.py
```

Resultado: 69,560,964 filas crudas → 69,560,947 limpias + 17 en cuarentena; 19/19 pruebas de calidad aprobadas.
