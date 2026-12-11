-- =====================================================================
-- 21 · Consultas de monitoreo para el operador (ver docs/db/manual_operacion.md)
--   docker compose exec db psql -U postgres -d vuelos_dw -f /sql/21_monitoreo.sql
-- =====================================================================
\echo '== Alertas activas (vacío = todo en orden) =='
SELECT * FROM control.vw_alertas;

\echo '== Frescura =='
SELECT * FROM control.vw_frescura;

\echo '== Últimas cargas por año =='
SELECT DISTINCT ON (anio) anio, estado, filas_origen, filas_cargadas, inicio, fin,
       round(extract(epoch FROM fin - inicio) / 60, 1) AS minutos, mensaje
FROM control.bitacora_carga ORDER BY anio, inicio DESC;

\echo '== Volumen de los últimos 6 meses =='
SELECT * FROM control.vw_volumen_mensual ORDER BY anio_mes DESC LIMIT 6;

\echo '== Calidad de los últimos 6 meses =='
SELECT * FROM control.vw_calidad_mensual ORDER BY anio_mes DESC LIMIT 6;

\echo '== Última validación =='
SELECT codigo, prueba, severidad, valor, resultado
FROM control.resultados_validacion
WHERE ejecucion = (SELECT max(ejecucion) FROM control.resultados_validacion)
ORDER BY codigo;

\echo '== Tamaño de las tablas =='
SELECT esquema, tabla, filas_estimadas, tamano FROM control.vw_tamano_tablas;

\echo '== Conexiones activas =='
SELECT usename, application_name, state, now() - query_start AS duracion, left(query, 80) AS consulta
FROM pg_stat_activity WHERE datname = current_database() AND pid <> pg_backend_pid();
