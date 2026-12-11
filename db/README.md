# Base de datos — Modelo en estrella en PostgreSQL (Grupo 8 · Data Engineering: Base de datos e infraestructura)

Implementa en PostgreSQL 16 (Docker) el modelo en estrella de los vuelos de la BTS 2016-2026.
Las dimensiones se cargan con `COPY` y la tabla de hechos con DuckDB → `COPY`. Al final se valida la
integridad y se deja un plan de monitoreo.

## Ejecutar
```bash
cp .env.example .env          # y cambiar las contraseñas
docker compose up -d                                  # base + esquema + dimensiones
docker compose --profile carga run --rm cargador      # hechos + índices + KPI + validación
```
Guía completa: [manual de instalación](../docs/db/manual_instalacion.md) · [manual de operación y monitoreo](../docs/db/manual_operacion.md) · [modelo en estrella](../docs/db/modelo_estrella.md)

## Archivos
| Archivo | Qué hace |
|---|---|
| `../docker-compose.yml` | Servicios `db` (PostgreSQL 16), `cargador` (perfil `carga`) y `pgadmin` (perfil `admin`) |
| `init/00_inicializar.sh` | Primer arranque: ejecuta los scripts `01` a `05` |
| `sql/01_esquema.sql` | Esquemas `dw` y `control`, 7 dimensiones y `fact_flights` particionada por año |
| `sql/02_carga_dimensiones.sql` | **Carga de dimensiones con COPY** desde `data/clean/ref/*.csv` (UPSERT, se puede volver a ejecutar) |
| `sql/03_restricciones_indices.sql` | PK, 10 FK e índices de la tabla de hechos |
| `sql/04_vistas_bi.sql` | `vw_vuelos` y las vistas materializadas de KPI por aerolínea y por aeropuerto |
| `sql/05_control_monitoreo.sql` | Bitácora, historial de validaciones, vistas de monitoreo y alertas, rol `lector_bi` |
| `sql/10_pre_carga.sql` / `sql/11_post_carga.sql` | Quitar restricciones antes de la carga masiva / refrescar KPI y estadísticas después |
| `sql/20_validaciones.sql` | Integridad referencial y reglas de negocio en un solo recorrido de la tabla de hechos |
| `sql/21_monitoreo.sql` | Revisión del operador (alertas, frescura, volumen, calidad, tamaño) |
| `cargar_hechos.py` | **Carga de hechos**: Parquet → DuckDB → `COPY` por año (idempotente), con bitácora |
| `validar.py` | Pruebas V01-V21, incluido el cuadre contra `data/marts`. Escribe `docs/db/reporte_validacion.md` |
| `diagrama.py` | Genera `docs/db/diagrama_modelo_estrella.svg` desde el SQL |
| `config.py` | Conexión, rutas y lista de columnas de la tabla de hechos |
| `cargador/` | Dockerfile y dependencias del cargador |

## Validaciones
| Código | Prueba | Severidad |
|---|---|---|
| V01 | Filas cargadas = filas del Parquet, por año | error |
| V02-V04 | PK declarada, `flight_id` único, 10 FK declaradas | error |
| V05-V10 | Claves sin nulos y sin huérfanos en las 7 dimensiones | error |
| V11-V12 | Fechas dentro del periodo; `dim_fecha` coherente | error |
| V13-V18 | Reglas de negocio: cancelación, `retraso_15`, `estado_vuelo`, distancia, horarios | advertencia |
| V19 | Aeropuertos sin coordenadas | advertencia |
| V20-V21 | KPI de la base = marts del ETL (aerolínea-mes y aeropuerto-mes) | error |
