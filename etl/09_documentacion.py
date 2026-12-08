"""Genera la documentación del ETL a partir de las métricas reales de la última ejecución:
  docs/etl/resumen_transformaciones_etl.md   (resumen ETL, linaje y reglas)
  docs/etl/reporte_calidad_etl.md            (antes / después y pruebas)
Uso:  python3 etl/09_documentacion.py
"""
import csv, json
from config import RAW, REF, CLIMA, CLEAN, DOCS

M = json.loads((CLEAN / "_metricas_calidad.json").read_text())
B = json.loads((CLEAN / "_bitacora_transformacion.json").read_text())
man = list(csv.DictReader(open(RAW / "_manifiesto_vuelos.csv")))
ref = list(csv.DictReader(open(REF / "_manifiesto_referencias.csv")))
n = lambda x: f"{int(x):,}"
pct = lambda a, b: f"{100 * a / b:.2f} %"
RAWN, CL, QN = M["raw_filas"], M["clean_filas"], M["cuarentena_filas"]

reglas = [
 ("C01", "Tipado", "Texto de la BTS a fecha, entero, decimal o booleano (`TRY_CAST`); lo no convertible queda NULL y se cuenta.", "corregir"),
 ("C02", "Duplicados", "Exactos (huella de todas las columnas) → se conserva 1. Por clave natural (fecha, aerolínea, vuelo, origen, destino, hora programada) → se conserva el registro operado y el resto va a cuarentena.", "cuarentena"),
 ("C03", "Claves obligatorias", "Sin fecha, aerolínea, origen o destino → cuarentena.", "cuarentena"),
 ("C04", "Zona horaria", "Aeropuerto sin zona horaria (no se puede pasar a UTC) → cuarentena.", "cuarentena"),
 ("C05", "Estado contradictorio", "Cancelado y desviado a la vez → cuarentena.", "cuarentena"),
 ("C06", "Distancia", "Distancia nula o ≤ 0 → cuarentena.", "cuarentena"),
 ("C07", "Duración programada", "`CRSElapsedTime` ≤ 0 → NULL + bandera.", "corregir"),
 ("C08", "Tiempos operativos", "Rodaje o tiempo en aire negativos → NULL + bandera.", "corregir"),
 ("C09", "Retraso faltante", "Vuelo operado sin retraso de llegada → se conserva con estado `sin_dato`.", "conservar"),
 ("C10", "Retraso extremo", "Retraso > 24 h → se conserva con bandera (es un valor real posible).", "conservar"),
 ("C11", "Causas", "Retrasado ≥ 15 min sin causas o con causas que no suman el retraso → bandera.", "conservar"),
 ("C12", "Regreso a puerta", "Cancelado con hora de salida → bandera (regresó a puerta).", "conservar"),
 ("C14", "Horario imposible", "Llegada programada no posterior a la salida → horas de llegada NULL + bandera.", "corregir"),
 ("C13", "Nulos estructurales", "Retrasos y causas NULL en cancelados, o causas NULL en vuelos a tiempo: son correctos, no se imputan.", "conservar"),
]

with open(DOCS / "resumen_transformaciones_etl.md", "w") as f:
    f.write(f"""# Resumen de transformaciones ETL — Grupo 8 (2016-2026)

**Rol:** Data Engineering – Extracción y ETL · **Herramientas:** Python 3, DuckDB, Parquet · **Ejecución:** {M['ejecutado_utc']}

## 1. Fuentes
| Fuente | Contenido | Volumen | Acceso |
|---|---|---|---|
| BTS · Reporting Carrier On-Time Performance (1987-present) | Un registro por vuelo programado de aerolíneas de EE. UU. | {len(man)} archivos mensuales (2016-01 a 2026-09), {n(RAWN)} filas | Archivos `PREZIP` mensuales de transtats.bts.gov |
| BTS · Get Lookup Table | {len(ref) - 1} tablas de referencia (aerolíneas, aeropuertos, causas, grupos…) | ver `data/ref/_manifiesto_referencias.csv` | `Download_Lookup.asp` |
| OurAirports | Coordenadas de aeropuertos | 1 archivo | davidmegginson.github.io/ourairports-data |
| NOAA NCEI · GHCN-Daily | Clima diario por estación (lluvia, nieve, temperatura, viento, fenómenos) | estaciones de primer orden de cada aeropuerto | API `access/services/data/v1` |
| Librería `holidays` | Festivos federales de EE. UU. con día observado | 2016-2026 | Python |

2026 es parcial: la BTS publica con rezago y el último mes disponible al 08/12/2026 era septiembre (octubre devolvía 404).
Cada archivo descargado queda registrado con URL, fecha, tamaño, SHA-256 y filas (`data/raw/_manifiesto_vuelos.csv`, `data/ref/_manifiesto_referencias.csv`).

## 2. Arquitectura y linaje
```
BTS zip (mensual) ──01──► RAW Parquet (65 columnas, texto) ─┐
Lookups BTS ───────02──► data/ref/lookups/*.csv ────────────┤
OurAirports + timezonefinder ─03──► ref_aeropuertos (coordenadas, zona horaria, estación NOAA)
NOAA GHCN-Daily ───04──► clima_diario.parquet (aeropuerto × día)
Calendario + holidays ─05──► ref_fechas, ref_aerolineas, lookups traducidos
                     06 (SQL en DuckDB): 10 tipado → 20 duplicados → 30 validación → 40 fechas/UTC → 50 derivadas + clima → 60 publicación
                     07 pruebas de calidad · 08 diccionario · 09 esta documentación
Salida: data/clean/vuelos_limpios/anio=AAAA/*.parquet + cuarentena.parquet + ref/*.parquet + data/marts/*.csv
```
Cada fila limpia conserva `archivo_origen` y `fila_origen`, que apuntan al registro exacto del archivo de la BTS.
Todo el proceso es idempotente: se ejecuta con `python3 etl/run_etl.py` y produce el mismo resultado.

## 3. Conteos por paso
| Paso | Tabla | Filas | Cuarentena acumulada | Segundos |
|---|---|---|---|---|
""")
    for p in B["pasos"]:
        f.write(f"| {p['paso']} | {p['tabla'] or '—'} | {n(p['filas']) if p['filas'] is not None else '—'} | {n(p['cuarentena_acumulada'])} | {p['segundos']} |\n")
    f.write(f"""
**Balance:** RAW {n(RAWN)} = CLEAN {n(CL)} + cuarentena {n(QN)}.

## 4. Reglas de limpieza
| Regla | Tema | Tratamiento | Acción |
|---|---|---|---|
""")
    for r in reglas:
        f.write(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |\n")
    f.write("""
## 5. Estandarización de fechas y zonas horarias
- La BTS publica horas **locales** en formato `hhmm` (1 a 2400) y una sola fecha (la de salida). No hay UTC ni fecha de llegada.
- Se asignó a cada aeropuerto su zona horaria IANA a partir de sus coordenadas (`timezonefinder`); así se respetan el horario de verano y los estados sin él (Arizona, Hawái).
- `salida_prog_utc` = fecha + `CRSDepTime` en la zona del origen (2400 = 00:00 del día siguiente).
- `llegada_prog_utc` = `salida_prog_utc` + `CRSElapsedTime`; su hora local en la zona del destino da la **fecha correcta de llegada** aunque el vuelo cruce la medianoche o husos horarios.
- Salidas y llegadas reales = programadas + retraso. Se verificó que la hora local reconstruida coincide con la de la BTS (prueba T15).

## 6. Columnas derivadas
`retraso_total_min`, `categoria_retraso`, `estado_vuelo`, `causa_principal_retraso`, `retraso_15` (objetivo del modelo), `semana_iso`, `trimestre`, `temporada`, `dia_festivo`, `nombre_festivo`, `ventana_festiva`, `hora_salida_prog`, `franja_horaria`, `ruta`, `distancia_km`, `minutos_recuperados_en_vuelo`, `regreso_a_puerta`, horas locales y UTC, y 18 columnas de clima (origen y destino). Definiciones completas en `diccionario_vuelos_limpios.md`.

## 7. Integración del clima
Cada aeropuerto se asoció con la estación GHCN de primer orden (ASOS del aeropuerto) más cercana, a 30 km o menos; si no había, con la estación más cercana con datos de lluvia y temperatura 2016-2026, a 50 km o menos. El clima del origen se une por el día local de salida y el del destino por el día local de llegada programada. La unión es 1 a 1: una estación por aeropuerto y una fila por estación y día, así que el número de vuelos no cambia (lo verifica la prueba T01).

## 8. Salidas para el equipo
| Archivo | Uso |
|---|---|
| `data/clean/vuelos_limpios/anio=AAAA/*.parquet` | Dataset final (una fila por vuelo); carga de `fact_flights` y modelado |
| `data/clean/ref/ref_aerolineas`, `ref_aeropuertos`, `ref_fechas` (+ lookups) | `dim_airline`, `dim_airport`, `dim_fecha` y dimensiones de apoyo |
| `data/clean/cuarentena.parquet` | Registros excluidos con su motivo |
| `data/marts/*.csv` | Tablas agregadas para Looker Studio |
| `docs/etl/diccionario_vuelos_limpios.md` | Diccionario de datos, incluida la disponibilidad antes de la salida |
""")

with open(DOCS / "reporte_calidad_etl.md", "w") as f:
    f.write(f"""# Reporte de calidad del ETL — antes y después

Ejecución: {M['ejecutado_utc']}

## Antes (RAW, {n(RAWN)} filas, {M['raw_meses']} meses)
| Hallazgo | Registros | % |
|---|---|---|
| Duplicados por clave natural | {n(M['raw_duplicados_clave'])} | {pct(M['raw_duplicados_clave'], RAWN)} |
| Cancelado y desviado a la vez | {n(M['raw_cancelado_y_desviado'])} | {pct(M['raw_cancelado_y_desviado'], RAWN)} |
| Duración programada ≤ 0 | {n(M['raw_duracion_prog_no_positiva'])} | {pct(M['raw_duracion_prog_no_positiva'], RAWN)} |
| Operados sin retraso de llegada | {n(M['raw_operados_sin_retraso_llegada'])} | {pct(M['raw_operados_sin_retraso_llegada'], RAWN)} |
| Retraso > 24 h | {n(M['raw_retraso_mayor_24h'])} | {pct(M['raw_retraso_mayor_24h'], RAWN)} |
| Valores no convertibles a número o fecha | {n(sum(M['raw_no_convertibles'].values()))} | — |
| Horas en UTC o fecha de llegada | no existen | — |

**Campos vacíos en RAW** (la mayoría son nulos estructurales: causas solo existen si el vuelo llegó con ≥ 15 min; datos de desvío solo en desviados):

| Columna | Vacíos | % |
|---|---|---|
""")
    for k, v in sorted(M["raw_vacios_por_columna"].items(), key=lambda x: -x[1]):
        f.write(f"| {k} | {n(v)} | {pct(v, RAWN)} |\n")
    f.write(f"""
## Después (CLEAN, {n(CL)} filas, {M['clean_columnas']} columnas)
**Cuarentena: {n(QN)} filas ({pct(QN, RAWN)})**

| Motivo | Filas |
|---|---|
""")
    for k, v in M["cuarentena_por_motivo"].items():
        f.write(f"| {k} | {n(v)} |\n")
    f.write("\n| Estado del vuelo | Vuelos | % |\n|---|---|---|\n")
    for k, v in M["clean_estado_vuelo"].items():
        f.write(f"| {k} | {n(v)} | {pct(v, CL)} |\n")
    f.write("\n| Bandera de calidad (registro conservado) | Vuelos |\n|---|---|\n")
    for k, v in M["clean_banderas"].items():
        f.write(f"| `{k}` | {n(v)} |\n")
    f.write(f"""
- Cobertura de clima en el origen: **{M['clean_cobertura_clima_origen_pct']} %**; en el destino: **{M['clean_cobertura_clima_destino_pct']} %**.
- Puntualidad global (llegada < 15 min sobre vuelos con dato): **{M['clean_puntualidad_global_pct']} %**.

## Pruebas automáticas
| ID | Prueba | Fallan | Tolerancia | Resultado |
|---|---|---|---|---|
""")
    for p in M["pruebas"]:
        f.write(f"| {p['id']} | {p['prueba']} | {n(p['registros_que_fallan'])} | {n(p['tolerancia'])} | **{p['resultado']}** |\n")
print("documentación generada en", DOCS)
