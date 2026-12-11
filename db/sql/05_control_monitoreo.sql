-- =====================================================================
-- 05 · Bitácora de cargas, resultados de validación, vistas de monitoreo y roles
-- Si se vuelve a ejecutar 04_vistas_bi.sql, ejecutar también este script
-- (las vistas de monitoreo dependen de las vistas materializadas).
-- =====================================================================

CREATE TABLE IF NOT EXISTS control.bitacora_carga (
    carga_id        BIGSERIAL PRIMARY KEY,
    anio            SMALLINT    NOT NULL,
    ruta_origen     TEXT        NOT NULL,
    filas_origen    BIGINT,                     -- filas del Parquet
    filas_cargadas  BIGINT,                     -- filas en la partición al terminar
    inicio          TIMESTAMPTZ NOT NULL DEFAULT now(),
    fin             TIMESTAMPTZ,
    estado          VARCHAR(12) NOT NULL DEFAULT 'en_proceso'
                    CHECK (estado IN ('en_proceso', 'ok', 'error')),
    mensaje         TEXT
);
COMMENT ON TABLE control.bitacora_carga IS 'Una fila por año cargado en dw.fact_flights (escrita por db/cargar_hechos.py)';

CREATE TABLE IF NOT EXISTS control.resultados_validacion (
    ejecucion   TIMESTAMPTZ NOT NULL,
    codigo      VARCHAR(5)  NOT NULL,
    prueba      TEXT        NOT NULL,
    severidad   VARCHAR(12) NOT NULL,           -- error | advertencia
    valor       BIGINT,                         -- casos encontrados (0 = correcto)
    resultado   VARCHAR(12) NOT NULL,           -- OK | FALLA | ADVERTENCIA
    PRIMARY KEY (ejecucion, codigo)
);
COMMENT ON TABLE control.resultados_validacion IS 'Historial de validaciones (escrito por db/validar.py)';

-- ---------------------------------------------------------------------
-- Monitoreo (se consultan en conjunto con control.vw_alertas)
-- ---------------------------------------------------------------------

-- Frescura: último mes con datos y meses de rezago respecto a hoy.
-- La BTS publica con 2-3 meses de rezago, así que más de 4 meses indica que falta una carga.
CREATE OR REPLACE VIEW control.vw_frescura AS
WITH ultimo AS (SELECT max(anio_mes) AS ultimo_mes FROM dw.mv_kpi_aerolinea_mes),
     carga  AS (SELECT max(fin) FILTER (WHERE estado = 'ok') AS ultima_carga_ok,
                       max(inicio) AS ultimo_intento FROM control.bitacora_carga)
SELECT u.ultimo_mes,
       (extract(year FROM current_date) * 12 + extract(month FROM current_date))
     - (substr(u.ultimo_mes, 1, 4)::int * 12 + substr(u.ultimo_mes, 6, 2)::int) AS meses_de_rezago,
       c.ultima_carga_ok, c.ultimo_intento
FROM ultimo u CROSS JOIN carga c;

-- Volumen: vuelos por mes frente al promedio de los 12 meses anteriores.
CREATE OR REPLACE VIEW control.vw_volumen_mensual AS
WITH m AS (SELECT anio_mes, sum(vuelos_programados) AS vuelos
           FROM dw.mv_kpi_aerolinea_mes GROUP BY anio_mes),
     p AS (SELECT anio_mes, vuelos,
                  avg(vuelos) OVER (ORDER BY anio_mes ROWS BETWEEN 12 PRECEDING AND 1 PRECEDING) AS promedio_12m
           FROM m)
SELECT anio_mes, vuelos, round(promedio_12m) AS promedio_12m_previos,
       round(vuelos / nullif(promedio_12m, 0), 3) AS razon,
       CASE WHEN promedio_12m IS NULL THEN 'SIN_HISTORIA'
            WHEN vuelos < 0.7 * promedio_12m THEN 'BAJO'
            WHEN vuelos > 1.3 * promedio_12m THEN 'ALTO'
            ELSE 'OK' END AS estado
FROM p;

-- Calidad: porcentaje de vuelos operados sin dato de llegada, cancelaciones y cobertura de clima.
CREATE OR REPLACE VIEW control.vw_calidad_mensual AS
SELECT anio_mes,
       sum(vuelos_programados) AS vuelos,
       round(100.0 * sum(operados_sin_dato_llegada) / nullif(sum(vuelos_operados), 0), 3) AS pct_operados_sin_dato_llegada,
       round(100.0 * sum(cancelados) / nullif(sum(vuelos_programados), 0), 2)             AS pct_cancelados,
       round(100.0 * sum(vuelos_con_clima_origen) / nullif(sum(vuelos_programados), 0), 2) AS pct_con_clima_origen
FROM dw.mv_kpi_aerolinea_mes
GROUP BY anio_mes;

-- Tamaño en disco de cada tabla (incluye índices)
CREATE OR REPLACE VIEW control.vw_tamano_tablas AS
SELECT n.nspname AS esquema, c.relname AS tabla, c.reltuples::bigint AS filas_estimadas,
       pg_size_pretty(pg_total_relation_size(c.oid)) AS tamano,
       pg_total_relation_size(c.oid) AS bytes
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname IN ('dw', 'control') AND c.relkind IN ('r', 'm')
ORDER BY bytes DESC;

-- Alertas activas: si esta vista devuelve filas, hay algo que atender (ver manual de operación).
CREATE OR REPLACE VIEW control.vw_alertas AS
-- 1. Datos desactualizados
SELECT 'FRESCURA' AS tipo, 'ADVERTENCIA' AS nivel,
       format('Último mes cargado %s (%s meses de rezago)', ultimo_mes, meses_de_rezago) AS detalle
FROM control.vw_frescura WHERE meses_de_rezago > 4 OR ultimo_mes IS NULL
UNION ALL
-- 2. Volumen anómalo en los 3 últimos meses cargados
SELECT 'VOLUMEN', 'ADVERTENCIA',
       format('%s: %s vuelos (%s del promedio de 12 meses) → %s', anio_mes, vuelos, razon, estado)
FROM (SELECT * FROM control.vw_volumen_mensual ORDER BY anio_mes DESC LIMIT 3) v
WHERE estado IN ('BAJO', 'ALTO')
UNION ALL
-- 3. Calidad: más de 1 % de vuelos operados sin dato de llegada en los 3 últimos meses
SELECT 'CALIDAD', 'ADVERTENCIA',
       format('%s: %s %% de vuelos operados sin dato de llegada', anio_mes, pct_operados_sin_dato_llegada)
FROM (SELECT * FROM control.vw_calidad_mensual ORDER BY anio_mes DESC LIMIT 3) q
WHERE pct_operados_sin_dato_llegada > 1
UNION ALL
-- 4. Cargas fallidas o colgadas (último intento de cada año)
SELECT 'CARGA', 'ERROR',
       format('Año %s: estado %s desde %s. %s', anio, estado, inicio, coalesce(mensaje, ''))
FROM (SELECT DISTINCT ON (anio) * FROM control.bitacora_carga ORDER BY anio, inicio DESC) b
WHERE estado = 'error' OR (estado = 'en_proceso' AND inicio < now() - interval '6 hours')
UNION ALL
-- 5. Pruebas fallidas en la última validación
SELECT 'VALIDACION', CASE WHEN resultado = 'FALLA' THEN 'ERROR' ELSE 'ADVERTENCIA' END,
       format('%s %s: %s casos', codigo, prueba, valor)
FROM control.resultados_validacion
WHERE ejecucion = (SELECT max(ejecucion) FROM control.resultados_validacion)
  AND resultado <> 'OK';

-- ---------------------------------------------------------------------
-- Rol de solo lectura para BI / analistas. Se crea sin login; para usarlo:
--   ALTER ROLE lector_bi WITH LOGIN PASSWORD '...';
-- ---------------------------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'lector_bi') THEN
        CREATE ROLE lector_bi NOLOGIN;
    END IF;
END $$;
GRANT USAGE ON SCHEMA dw, control TO lector_bi;
GRANT SELECT ON ALL TABLES IN SCHEMA dw, control TO lector_bi;
ALTER DEFAULT PRIVILEGES IN SCHEMA dw GRANT SELECT ON TABLES TO lector_bi;
ALTER DEFAULT PRIVILEGES IN SCHEMA control GRANT SELECT ON TABLES TO lector_bi;
