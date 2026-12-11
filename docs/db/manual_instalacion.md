# Manual técnico de instalación — Base de datos del modelo en estrella

Proyecto Final Análisis de Datos · Grupo 8 · Rol: Data Engineering – Base de datos e infraestructura

## 1. Qué se instala

| Componente | Imagen / herramienta | Función |
|---|---|---|
| `db` | `postgres:16` | Base de datos con el modelo en estrella (esquemas `dw` y `control`) |
| `cargador` | Imagen propia (`python:3.12-slim` + DuckDB + PyArrow + psycopg) | Lee el Parquet limpio y carga `fact_flights` con `COPY`. Después valida |
| `pgadmin` (opcional) | `dpage/pgadmin4:8` | Administración web en http://localhost:5050 |

```
data/clean/ref/*.csv ──COPY──► dimensiones ┐
                                           ├─► PostgreSQL (vuelos_db) ──► vistas KPI ──► BI / análisis
data/clean/vuelos_limpios/*.parquet ──DuckDB → COPY──► fact_flights (particionada por año)
```

## 2. Requisitos

| Recurso | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows 10/11 con WSL 2, macOS o Linux | — |
| Docker | Docker Desktop 4.x (Docker Compose v2) | — |
| RAM asignada a Docker | 4 GB (cargando pocos años) | 8 GB |
| Disco libre | 10 GB (1-2 años) | **40 GB** para los 11 años (≈ 25 GB de base + índices + espacio temporal) |
| Datos | `vuelos_limpios` de Drive (≈ 4.1 GB) | — |

> En Windows, Docker Desktop debe usar el backend WSL 2. La RAM se ajusta en
> *Settings → Resources* o en `%UserProfile%\.wslconfig`.

## 3. Instalación paso a paso

### 3.1 Clonar el repositorio
```bash
git clone https://github.com/Gerson7w7/ProyectoFinal_DA_G08.git
```
```bash
cd ProyectoFinal_DA_G08
```

### 3.2 Descargar el dataset limpio
Descarga la carpeta **vuelos_limpios** de Drive (enlace en el `README.md`) y colócala en
`data/clean/vuelos_limpios/`, sin renombrar las subcarpetas `anio=2016` … `anio=2026`.
Si la guardas en otra ruta, indícala en `VUELOS_HOST_DIR` (paso 3.3).

Comprueba que estén los 11 años:
```bash
ls data/clean/vuelos_limpios
```

### 3.3 Configurar las variables
```bash
cp .env.example .env
```
Edita `.env`:
- `POSTGRES_PASSWORD` y `PGADMIN_PASSWORD`: pon contraseñas propias. El archivo `.env` no se sube a GitHub.
- `ANIOS`: años que se cargarán, por ejemplo `2016-2026`, `2023-2025` o `2019,2025`.
- `VUELOS_HOST_DIR`: ruta del dataset si no está en `./data/clean/vuelos_limpios`.

### 3.4 Levantar la base de datos
```bash
docker compose up -d
```
La primera vez, `db/init/00_inicializar.sh` ejecuta en orden:

| Script | Qué hace |
|---|---|
| `01_esquema.sql` | Crea los esquemas `dw` y `control`, las 7 dimensiones y `fact_flights` con 11 particiones (2016-2026) |
| `02_carga_dimensiones.sql` | Carga las dimensiones con `COPY` desde `data/clean/ref/*.csv` |
| `03_restricciones_indices.sql` | Crea la PK, las 10 FK y los índices |
| `04_vistas_bi.sql` | Crea `vw_vuelos` y las vistas materializadas de KPI |
| `05_control_monitoreo.sql` | Crea la bitácora, el historial de validaciones, las vistas de monitoreo y el rol `lector_bi` |

Revisa el log y espera a que aparezca `Base inicializada`:
```bash
docker compose logs db
```

### 3.5 Cargar la tabla de hechos
```bash
docker compose --profile carga run --rm cargador
```
La primera vez se construye la imagen del cargador (1-2 min). Después, por cada año:
cuenta las filas del Parquet, vacía la partición, la llena con `COPY` y lo anota en `control.bitacora_carga`.
Al final recrea la PK, las FK y los índices, refresca las vistas de KPI y ejecuta las 21 validaciones.

Tiempo estimado: 3-6 min por año, más 15-30 min para índices, vistas y validación con los 11 años
(depende del disco y de la RAM).

Para cargar solo algunos años sin editar `.env`:
```bash
docker compose --profile carga run --rm cargador python cargar_hechos.py --anios 2024-2025
```

### 3.6 Verificar
El cargador termina con una tabla de pruebas V01-V21. El mismo resultado queda en
`docs/db/reporte_validacion.md`. Para comprobarlo a mano:
```bash
docker compose exec db psql -U postgres -d vuelos_dw -c "SELECT * FROM control.vw_tamano_tablas;"
```
```bash
docker compose exec db psql -U postgres -d vuelos_dw -c "SELECT anio, sum(vuelos_programados) FROM dw.mv_kpi_aerolinea_mes GROUP BY 1 ORDER BY 1;"
```

## 4. Conectarse a la base

| Parámetro | Valor |
|---|---|
| Host | `localhost` (desde otro contenedor de Compose: `db`) |
| Puerto | `5432` (o el valor de `PG_PORT`) |
| Base | `vuelos_dw` |
| Usuario / contraseña | los de `.env` |

- **psql**: `docker compose exec db psql -U postgres -d vuelos_dw`
- **pgAdmin**: `docker compose --profile admin up -d pgadmin`, abre http://localhost:5050 y registra un servidor con host `db`.
- **DBeaver / Power BI / Python**: usa los parámetros de la tabla. Para analistas, activa el usuario de solo lectura:
  ```bash
  docker compose exec db psql -U postgres -d vuelos_dw -c "ALTER ROLE lector_bi WITH LOGIN PASSWORD 'clave_lector';"
  ```
- **Looker Studio**: su conector de PostgreSQL solo llega a servidores públicos en internet. Con la base local,
  el dashboard usa los marts (`data/marts/*.csv`), que la validación V20-V21 confirma que cuadran con la base.
  También se pueden exportar las vistas de KPI a CSV:
  ```bash
  docker compose exec db psql -U postgres -d vuelos_dw -c "\copy (SELECT * FROM dw.mv_kpi_aeropuerto_mes) TO '/tmp/kpi_aeropuerto.csv' CSV HEADER"
  ```
  ```bash
  docker compose cp db:/tmp/kpi_aeropuerto.csv ./kpi_aeropuerto.csv
  ```

## 5. Ejecutar sin Docker (opcional)
Con un PostgreSQL 16 local y Python 3.10+:
```bash
pip install -r db/cargador/requirements.txt
```
1. Crea la base `vuelos_dw` y ejecuta con `psql` los scripts `01` a `05` de `db/sql/`. Antes, cambia en `02_carga_dimensiones.sql`
   la ruta `/datos/ref/` por la ruta absoluta de `data/clean/ref/`.
2. Define `PGPASSWORD` (o `POSTGRES_PASSWORD` en `.env`) y ejecuta `python db/cargar_hechos.py`.

## 6. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `POSTGRES_PASSWORD … Define POSTGRES_PASSWORD` | No existe `.env` | `cp .env.example .env` y edítalo |
| `port is already allocated` | Ya hay un PostgreSQL usando el puerto 5432 | Cambia `PG_PORT=5433` en `.env` |
| Las tablas no existen o los cambios en `db/sql` no se aplican | Los scripts de `init` solo corren con el volumen vacío | `docker compose down -v` (borra la base) y `docker compose up -d` |
| `AVISO: no hay Parquet para [...]` | Faltan años en `VUELOS_HOST_DIR` | Descarga la carpeta completa de Drive o ajusta `ANIOS` |
| `could not extend file` / `No space left on device` | Falta disco | Libera espacio, carga menos años o amplía el disco de Docker |
| El cargador termina con `FALLA` | Una validación de severidad *error* no pasó | Revisa `docs/db/reporte_validacion.md` y el [manual de operación](manual_operacion.md) §4 |
| `COPY … Permission denied` en `/datos/ref` | Docker no puede leer la carpeta del proyecto | En Docker Desktop: *Settings → Resources → File sharing* |

## 7. Desinstalar
```bash
docker compose --profile carga --profile admin down
```
Para borrar también los datos de la base (volumen `pgdata`), agrega `-v`. Esa acción no se puede deshacer:
```bash
docker compose --profile carga --profile admin down -v
```
