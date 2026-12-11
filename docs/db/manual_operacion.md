# Manual de operación y plan de monitoreo — Base de datos del modelo en estrella

Proyecto Final Análisis de Datos · Grupo 8 · Rol: Data Engineering – Base de datos e infraestructura

En este manual se usa `psql` como abreviatura de `docker compose exec db psql -U postgres -d vuelos_dw`.

## 1. Arquitectura y responsables

```
BTS + NOAA ─► ETL (etl/run_etl.py) ─► Parquet limpio + ref CSV ─► cargador (db/cargar_hechos.py) ─► PostgreSQL
                                                                                                  ├─► vistas KPI ─► BI
                                                                                                  └─► control.* (bitácora, validaciones, alertas)
```

| Componente | Responsable | Ubicación |
|---|---|---|
| ETL y dataset limpio | Data Engineering – Extracción y ETL | `etl/`, `data/clean/` |
| Base de datos, carga, validación y monitoreo | Data Engineering – Base de datos e infraestructura | `db/`, `docker-compose.yml`, `docs/db/` |
| Dashboard y KPI | BI Analyst | Looker Studio, `data/marts/` |
| Documentación y versionado | Data Administrator | `docs/` |

## 2. Operaciones de rutina

| Operación | Comando | Cuándo |
|---|---|---|
| Arrancar / detener | `docker compose up -d` / `docker compose stop` | Al empezar / terminar de trabajar |
| Estado del contenedor | `docker compose ps` (debe decir `healthy`) | Antes de usar la base |
| Revisión de monitoreo | `psql -f /sql/21_monitoreo.sql` | Después de cada carga y una vez por semana |
| Cargar o recargar años | `docker compose --profile carga run --rm cargador python cargar_hechos.py --anios 2026` | Cuando el ETL publica datos nuevos |
| Solo validar | `docker compose --profile carga run --rm cargador python validar.py` | Después de cualquier cambio manual |
| Actualizar dimensiones | `psql -f /sql/02_carga_dimensiones.sql` | Si el ETL regenera `data/clean/ref/` |
| Refrescar KPI | `psql -f /sql/11_post_carga.sql` | Si se modifican hechos a mano |
| Respaldo | ver §5 | Antes de recargas grandes o de entregar |
| Regenerar el diagrama | `python db/diagrama.py` | Si cambia `01_esquema.sql` o `03_restricciones_indices.sql` |

### 2.1 Incorporar un mes o año nuevo
1. El ETL regenera `data/clean/vuelos_limpios/anio=AAAA/` (por ejemplo, cuando la BTS publica octubre de 2026).
2. Si el año nuevo está fuera de 2016-2026, crea su partición:
   ```sql
   CREATE TABLE dw.fact_flights_2027 PARTITION OF dw.fact_flights FOR VALUES FROM (20270101) TO (20280101);
   ```
   Agrega también las fechas a `dim_fecha` (desde `ref_fechas.csv`), cambia `ANIO_FIN` en `db/config.py`
   y amplía el periodo en la regla `fuera_de_periodo` de `20_validaciones.sql`.
3. Recarga solo ese año: `… cargar_hechos.py --anios 2026`. La recarga es **idempotente**: vacía la partición
   y la vuelve a llenar, así que repetirla no duplica filas.
4. Revisa la salida de la validación y `control.vw_alertas`.

### 2.2 Qué hace el cargador (orden y motivo)
| Paso | Script | Motivo |
|---|---|---|
| 1 | `10_pre_carga.sql` | Quita PK, FK e índices. Insertar sin índices es varias veces más rápido |
| 2 | `COPY` por año | Una transacción por año. Si falla, ese año queda como estaba y se anota `error` en la bitácora |
| 3 | `03_restricciones_indices.sql` | Recrea la PK y las FK, lo que valida de una vez la integridad de todas las filas, y los índices |
| 4 | `11_post_carga.sql` | Refresca las vistas de KPI y actualiza las estadísticas |
| 5 | `validar.py` | Ejecuta las 21 pruebas, guarda el historial y escribe `docs/db/reporte_validacion.md` |

Mientras corre la carga, la tabla de hechos no tiene índices. Por eso **no conviene consultar la base durante la carga**.

## 3. Plan de monitoreo

Todo se consulta con `SELECT * FROM control.vw_alertas;`. **Si no devuelve filas, todo está en orden.**

| # | Indicador | Vista / tabla | Umbral de alerta | Frecuencia | Acción |
|---|---|---|---|---|---|
| M1 | **Disponibilidad**: contenedor arriba y aceptando conexiones | `docker compose ps` (healthcheck `pg_isready`) | Estado distinto de `healthy` | Antes de cada uso | `docker compose logs db`; reiniciar (`docker compose restart db`) |
| M2 | **Frescura**: último mes cargado | `control.vw_frescura` | Más de 4 meses de rezago (la BTS publica con 2-3) | Mensual | Ejecutar el ETL del mes nuevo y recargar el año (§2.1) |
| M3 | **Volumen**: vuelos del mes frente al promedio de los 12 meses previos | `control.vw_volumen_mensual` | Razón < 0.7 o > 1.3 en los 3 últimos meses | Después de cada carga | Comparar con el Parquet y con la BTS. Puede ser real (por ejemplo, abril de 2020 por COVID-19) |
| M4 | **Calidad**: % de vuelos operados sin dato de llegada | `control.vw_calidad_mensual` | > 1 % en los 3 últimos meses | Después de cada carga | Revisar las banderas `f_sin_retraso_llegada` y el reporte de calidad del ETL |
| M5 | **Cobertura de clima** | `control.vw_calidad_mensual.pct_con_clima_origen` | Caída de más de 5 puntos respecto al mes anterior (se revisa a mano, no genera alerta automática) | Mensual | Revisar las estaciones NOAA (`etl/04_clima.py`) |
| M6 | **Cargas**: fallidas o colgadas | `control.bitacora_carga` | `estado = 'error'` o `en_proceso` por más de 6 h | Después de cada carga | Leer `mensaje` y volver a cargar ese año |
| M7 | **Integridad**: última validación | `control.resultados_validacion` | Cualquier `FALLA` | Después de cada carga | Ver §4 |
| M8 | **Espacio en disco** | `control.vw_tamano_tablas` y `docker system df` | Menos de 10 GB libres | Semanal | `VACUUM`, borrar imágenes viejas (`docker image prune`) o ampliar el disco |
| M9 | **Consultas lentas o bloqueos** | `pg_stat_activity` (incluida en `21_monitoreo.sql`) | Consultas activas por más de 30 min | A demanda | `SELECT pg_cancel_backend(pid);` |

**Cómo se reciben las alertas.** Es un proyecto académico sin servidor permanente, así que la revisión es
manual con `21_monitoreo.sql` después de cada carga. En producción se programaría la misma consulta
(`cron` o una tarea de GitHub Actions) para que envíe un correo cuando `vw_alertas` devuelva filas.

## 4. Gestión de incidentes

| Validación que falla | Significado | Qué hacer |
|---|---|---|
| V01 (filas ≠ Parquet) | La carga de un año quedó incompleta | Ver `control.bitacora_carga` y volver a cargar ese año |
| V02 / V04 (faltan PK o FK) | `03_restricciones_indices.sql` no terminó, por ejemplo porque se interrumpió la carga | `psql -f /sql/10_pre_carga.sql` y después `psql -f /sql/03_restricciones_indices.sql` |
| V03 (flight_id duplicado) | El Parquet trae duplicados o un año se cargó en dos particiones | Revisar la prueba T02 del ETL y recargar |
| V05-V10 (huérfanos) | Falta una fila en una dimensión: el ETL agregó una aerolínea o un aeropuerto nuevos | Ejecutar `02_carga_dimensiones.sql` con los CSV actualizados y luego recrear las restricciones |
| V11 (fuera de periodo) | Se cargó un mes fuera de 2016-01 a 2026-09 | Confirmar si es intencional (§2.1) |
| V20-V21 (no cuadra con los marts) | La base y los marts vienen de ejecuciones distintas del ETL | Recargar desde el mismo Parquet que generó los marts |
| Advertencias V13-V19 | Casos de la fuente que el ETL conservó y marcó | Documentarlas en el informe de calidad. No bloquean la entrega |

**Reversión (rollback).** Cada año se carga en una sola transacción, así que una carga fallida no deja datos
a medias en ese año. Para volver a un estado anterior completo se restaura el respaldo (§5).

## 5. Respaldo y restauración
```bash
docker compose exec db pg_dump -U postgres -d vuelos_dw -Fc -f /tmp/vuelos_dw.dump
```
```bash
docker compose cp db:/tmp/vuelos_dw.dump ./respaldos/vuelos_dw_AAAAMMDD.dump
```
Restaurar en una base vacía:
```bash
docker compose cp ./respaldos/vuelos_dw_AAAAMMDD.dump db:/tmp/r.dump
```
```bash
docker compose exec db pg_restore -U postgres -d vuelos_dw --clean --if-exists -j 4 /tmp/r.dump
```
Con los 11 años, el respaldo ocupa unos 5-8 GB y no se sube a GitHub. Otra opción es reconstruir todo
desde cero (Parquet + scripts), que es lo que garantiza la reproducibilidad.

## 6. Mantenimiento
- `autovacuum` está activo por defecto. Después de recargas grandes conviene ejecutar `psql -c "VACUUM ANALYZE dw.fact_flights;"`.
- Para actualizar PostgreSQL entre versiones mayores (16 → 17) se hace `pg_dump`, se cambia la imagen y se ejecuta `pg_restore`. No basta con cambiar la etiqueta de la imagen.
- Los cambios al esquema se versionan en `db/sql/` (Git). Después de cambiar `01`-`05` hay que recrear la base
  (`docker compose down -v` + `up -d` + carga) o aplicar a mano el `ALTER` equivalente y documentarlo en el commit.

## 7. Seguridad
- Las credenciales solo están en `.env`, que está en `.gitignore`. Nunca se suben a GitHub.
- Para consultar se usa el rol `lector_bi`, que solo puede leer `dw` y `control`. El usuario `postgres` se reserva para la carga.
- El puerto 5432 solo se publica en la máquina local. Para exponer la base a internet (por ejemplo, para Looker Studio)
  se necesitaría un servidor administrado con TLS y una lista de IP permitidas. Está fuera del alcance de este proyecto.
