-- =====================================================================
-- 02 · Carga de dimensiones con COPY desde data/clean/ref/*.csv
-- Los CSV se montan en el contenedor en /datos/ref (ver docker-compose.yml).
-- Es re-ejecutable: carga en tablas temporales y hace UPSERT (INSERT … ON CONFLICT),
-- así nunca se vacía una dimensión referenciada por la tabla de hechos.
--   docker compose exec db psql -U postgres -d vuelos_dw -f /sql/02_carga_dimensiones.sql
-- =====================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- dim_fecha ----------
CREATE TEMP TABLE tmp_fecha (LIKE dw.dim_fecha) ON COMMIT DROP;
COPY tmp_fecha (fecha, fecha_id, anio, trimestre, mes, nombre_mes, anio_mes, semana_iso, anio_iso, dia_mes,
                dia_semana, nombre_dia, fin_de_semana, temporada, dia_festivo, nombre_festivo,
                dias_a_festivo_mas_cercano, ventana_festiva)
FROM '/datos/ref/ref_fechas.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

INSERT INTO dw.dim_fecha SELECT * FROM tmp_fecha
ON CONFLICT (fecha_id) DO UPDATE SET
    fecha = EXCLUDED.fecha, anio = EXCLUDED.anio, trimestre = EXCLUDED.trimestre, mes = EXCLUDED.mes,
    nombre_mes = EXCLUDED.nombre_mes, anio_mes = EXCLUDED.anio_mes, semana_iso = EXCLUDED.semana_iso,
    anio_iso = EXCLUDED.anio_iso, dia_mes = EXCLUDED.dia_mes, dia_semana = EXCLUDED.dia_semana,
    nombre_dia = EXCLUDED.nombre_dia, fin_de_semana = EXCLUDED.fin_de_semana, temporada = EXCLUDED.temporada,
    dia_festivo = EXCLUDED.dia_festivo, nombre_festivo = EXCLUDED.nombre_festivo,
    dias_a_festivo_mas_cercano = EXCLUDED.dias_a_festivo_mas_cercano, ventana_festiva = EXCLUDED.ventana_festiva;

-- ---------- dim_airline ----------
CREATE TEMP TABLE tmp_airline (LIKE dw.dim_airline) ON COMMIT DROP;
COPY tmp_airline (airline_id, codigo, codigos_historicos, total_vuelos, primera_fecha, ultima_fecha, nombre, nombre_comercial)
FROM '/datos/ref/ref_aerolineas.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

INSERT INTO dw.dim_airline SELECT * FROM tmp_airline
ON CONFLICT (airline_id) DO UPDATE SET
    codigo = EXCLUDED.codigo, codigos_historicos = EXCLUDED.codigos_historicos, total_vuelos = EXCLUDED.total_vuelos,
    primera_fecha = EXCLUDED.primera_fecha, ultima_fecha = EXCLUDED.ultima_fecha,
    nombre = EXCLUDED.nombre, nombre_comercial = EXCLUDED.nombre_comercial;

-- ---------- dim_airport (lat_lon es columna generada, no se carga) ----------
CREATE TEMP TABLE tmp_airport (
    airport_id INTEGER, codigo VARCHAR(4), ciudad TEXT, estado VARCHAR(3), codigos_historicos TEXT,
    total_apariciones BIGINT, primera_fecha DATE, ultima_fecha DATE, nombre TEXT,
    latitud NUMERIC(9,6), longitud NUMERIC(9,6), icao TEXT, fuente_coordenadas TEXT, zona_horaria TEXT,
    estacion_ghcn VARCHAR(11), dist_estacion_km NUMERIC(7,2), tipo_estacion TEXT
) ON COMMIT DROP;
COPY tmp_airport FROM '/datos/ref/ref_aeropuertos.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

INSERT INTO dw.dim_airport (airport_id, codigo, ciudad, estado, codigos_historicos, total_apariciones, primera_fecha,
                            ultima_fecha, nombre, latitud, longitud, icao, fuente_coordenadas, zona_horaria,
                            estacion_ghcn, dist_estacion_km, tipo_estacion)
SELECT * FROM tmp_airport
ON CONFLICT (airport_id) DO UPDATE SET
    codigo = EXCLUDED.codigo, ciudad = EXCLUDED.ciudad, estado = EXCLUDED.estado,
    codigos_historicos = EXCLUDED.codigos_historicos, total_apariciones = EXCLUDED.total_apariciones,
    primera_fecha = EXCLUDED.primera_fecha, ultima_fecha = EXCLUDED.ultima_fecha, nombre = EXCLUDED.nombre,
    latitud = EXCLUDED.latitud, longitud = EXCLUDED.longitud, icao = EXCLUDED.icao,
    fuente_coordenadas = EXCLUDED.fuente_coordenadas, zona_horaria = EXCLUDED.zona_horaria,
    estacion_ghcn = EXCLUDED.estacion_ghcn, dist_estacion_km = EXCLUDED.dist_estacion_km,
    tipo_estacion = EXCLUDED.tipo_estacion;

-- ---------- Lookups de la BTS ----------
CREATE TEMP TABLE tmp_causa (LIKE dw.dim_causa_cancelacion) ON COMMIT DROP;
COPY tmp_causa FROM '/datos/ref/ref_causas_cancelacion.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
INSERT INTO dw.dim_causa_cancelacion SELECT * FROM tmp_causa
ON CONFLICT (codigo_cancelacion) DO UPDATE SET
    descripcion_bts = EXCLUDED.descripcion_bts, causa_cancelacion = EXCLUDED.causa_cancelacion;

CREATE TEMP TABLE tmp_distancia (LIKE dw.dim_grupo_distancia) ON COMMIT DROP;
COPY tmp_distancia FROM '/datos/ref/ref_grupos_distancia.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
INSERT INTO dw.dim_grupo_distancia SELECT * FROM tmp_distancia
ON CONFLICT (grupo_distancia) DO UPDATE SET descripcion_bts = EXCLUDED.descripcion_bts;

CREATE TEMP TABLE tmp_retraso (LIKE dw.dim_grupo_retraso) ON COMMIT DROP;
COPY tmp_retraso FROM '/datos/ref/ref_grupos_retraso.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
INSERT INTO dw.dim_grupo_retraso SELECT * FROM tmp_retraso
ON CONFLICT (grupo_retraso) DO UPDATE SET descripcion_bts = EXCLUDED.descripcion_bts;

CREATE TEMP TABLE tmp_bloque (LIKE dw.dim_bloque_horario) ON COMMIT DROP;
COPY tmp_bloque FROM '/datos/ref/ref_bloques_horarios.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
INSERT INTO dw.dim_bloque_horario SELECT * FROM tmp_bloque
ON CONFLICT (bloque_horario) DO UPDATE SET descripcion_bts = EXCLUDED.descripcion_bts;

COMMIT;

-- Resumen de la carga
SELECT 'dim_fecha' AS tabla, count(*) AS filas FROM dw.dim_fecha
UNION ALL SELECT 'dim_airline', count(*) FROM dw.dim_airline
UNION ALL SELECT 'dim_airport', count(*) FROM dw.dim_airport
UNION ALL SELECT 'dim_causa_cancelacion', count(*) FROM dw.dim_causa_cancelacion
UNION ALL SELECT 'dim_grupo_distancia', count(*) FROM dw.dim_grupo_distancia
UNION ALL SELECT 'dim_grupo_retraso', count(*) FROM dw.dim_grupo_retraso
UNION ALL SELECT 'dim_bloque_horario', count(*) FROM dw.dim_bloque_horario;
