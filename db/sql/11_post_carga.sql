-- =====================================================================
-- 11 · Después de cargar hechos (y de recrear restricciones con 03):
-- refrescar las vistas materializadas de KPI y actualizar estadísticas del planificador.
-- =====================================================================
REFRESH MATERIALIZED VIEW dw.mv_kpi_aerolinea_mes;
REFRESH MATERIALIZED VIEW dw.mv_kpi_aeropuerto_mes;
ANALYZE dw.fact_flights;
ANALYZE dw.dim_fecha;
ANALYZE dw.dim_airline;
ANALYZE dw.dim_airport;
