-- =====================================================================
-- 04 · Vistas para BI y análisis
-- vw_vuelos             → hechos + atributos de las dimensiones (consultas ad hoc)
-- mv_kpi_aerolinea_mes  → KPI mensuales por aerolínea (mismas fórmulas que data/marts)
-- mv_kpi_aeropuerto_mes → KPI mensuales por aeropuerto de origen, con lat/lon para el mapa
-- Las vistas materializadas se refrescan al final de cada carga (11_post_carga.sql).
-- Puntualidad = vuelos con retraso_15 = false / vuelos con retraso_15 no nulo.
-- =====================================================================

CREATE OR REPLACE VIEW dw.vw_vuelos AS
SELECT f.flight_id, f.fecha_id, d.fecha, d.anio, d.trimestre, d.mes, d.nombre_mes, d.anio_mes, d.dia_semana,
       d.nombre_dia, d.temporada, d.dia_festivo, d.ventana_festiva,
       f.airline_id, al.codigo AS aerolinea_codigo, al.nombre AS aerolinea,
       f.origin_airport_id, ao.codigo AS origen, ao.ciudad AS origen_ciudad, ao.estado AS origen_estado,
       ao.lat_lon AS origen_lat_lon,
       f.destination_airport_id, ad.codigo AS destino, ad.ciudad AS destino_ciudad, ad.estado AS destino_estado,
       ad.lat_lon AS destino_lat_lon,
       f.ruta, f.numero_vuelo, f.matricula,
       f.salida_prog_local, f.salida_real_local, f.llegada_prog_local, f.llegada_real_local,
       f.hora_salida_prog, f.franja_horaria, f.bloque_salida,
       f.distancia_millas, f.distancia_km, gd.descripcion_bts AS grupo_distancia,
       f.duracion_prog_min, f.duracion_real_min,
       f.retraso_salida_min, f.retraso_llegada_min, f.retraso_total_min,
       f.salida_retrasada_15, f.retraso_15, f.estado_vuelo, f.categoria_retraso, f.causa_principal_retraso,
       f.retraso_aerolinea_min, f.retraso_clima_min, f.retraso_nas_min, f.retraso_seguridad_min,
       f.retraso_avion_tardio_min,
       f.cancelado, cc.causa_cancelacion, f.desviado,
       f.clima_origen_adverso, f.clima_origen_indice_adverso, f.clima_destino_adverso, f.clima_destino_indice_adverso
FROM dw.fact_flights f
JOIN dw.dim_fecha   d  ON d.fecha_id    = f.fecha_id
JOIN dw.dim_airline al ON al.airline_id = f.airline_id
JOIN dw.dim_airport ao ON ao.airport_id = f.origin_airport_id
JOIN dw.dim_airport ad ON ad.airport_id = f.destination_airport_id
LEFT JOIN dw.dim_grupo_distancia   gd ON gd.grupo_distancia    = f.grupo_distancia
LEFT JOIN dw.dim_causa_cancelacion cc ON cc.codigo_cancelacion = f.codigo_cancelacion;
COMMENT ON VIEW dw.vw_vuelos IS 'Vuelos con los atributos de todas las dimensiones';

DROP MATERIALIZED VIEW IF EXISTS dw.mv_kpi_aerolinea_mes CASCADE;
CREATE MATERIALIZED VIEW dw.mv_kpi_aerolinea_mes AS
SELECT d.anio, d.anio_mes, d.mes, f.airline_id, al.codigo AS aerolinea_codigo, al.nombre AS aerolinea,
       count(*)                                                     AS vuelos_programados,
       count(*) FILTER (WHERE NOT f.cancelado)                      AS vuelos_operados,
       count(*) FILTER (WHERE f.cancelado)                          AS cancelados,
       count(*) FILTER (WHERE f.desviado)                           AS desviados,
       count(*) FILTER (WHERE f.retraso_15)                         AS retrasados_15,
       count(f.retraso_15)                                          AS vuelos_con_dato_llegada,
       count(*) FILTER (WHERE NOT f.cancelado AND NOT f.desviado AND f.retraso_15 IS NULL) AS operados_sin_dato_llegada,
       count(f.clima_origen_adverso)                                AS vuelos_con_clima_origen,
       round(100.0 * count(*) FILTER (WHERE f.retraso_15 = false) / nullif(count(f.retraso_15), 0), 2) AS pct_puntualidad,
       round(100.0 * count(*) FILTER (WHERE f.cancelado) / count(*), 2) AS pct_cancelacion,
       round(avg(f.retraso_llegada_min), 2)                         AS retraso_llegada_promedio_min,
       round(avg(f.retraso_salida_min), 2)                          AS retraso_salida_promedio_min,
       round(avg(f.retraso_total_min) FILTER (WHERE f.retraso_15), 2) AS retraso_promedio_de_retrasados_min,
       sum(f.retraso_aerolinea_min)                                 AS min_causa_aerolinea,
       sum(f.retraso_clima_min)                                     AS min_causa_clima,
       sum(f.retraso_nas_min)                                       AS min_causa_sistema_nacional,
       sum(f.retraso_seguridad_min)                                 AS min_causa_seguridad,
       sum(f.retraso_avion_tardio_min)                              AS min_causa_avion_tardio,
       round(avg(f.duracion_prog_min), 1)                           AS duracion_prog_promedio_min,
       round(avg(f.duracion_real_min), 1)                           AS duracion_real_promedio_min
FROM dw.fact_flights f
JOIN dw.dim_fecha   d  ON d.fecha_id    = f.fecha_id
JOIN dw.dim_airline al ON al.airline_id = f.airline_id
GROUP BY d.anio, d.anio_mes, d.mes, f.airline_id, al.codigo, al.nombre;
CREATE UNIQUE INDEX ux_mv_kpi_aerolinea_mes ON dw.mv_kpi_aerolinea_mes (anio_mes, airline_id);
COMMENT ON MATERIALIZED VIEW dw.mv_kpi_aerolinea_mes IS 'KPI mensuales por aerolínea (equivale a data/marts/mart_mensual_aerolinea.csv)';

DROP MATERIALIZED VIEW IF EXISTS dw.mv_kpi_aeropuerto_mes CASCADE;
CREATE MATERIALIZED VIEW dw.mv_kpi_aeropuerto_mes AS
SELECT d.anio, d.anio_mes, f.origin_airport_id AS airport_id, ap.codigo, ap.nombre, ap.ciudad, ap.estado,
       ap.latitud, ap.longitud, ap.lat_lon,
       count(*)                                                     AS salidas_programadas,
       count(*) FILTER (WHERE NOT f.cancelado)                      AS salidas_operadas,
       count(*) FILTER (WHERE f.cancelado)                          AS cancelados,
       count(*) FILTER (WHERE f.salida_retrasada_15)                AS salidas_retrasadas_15,
       round(100.0 * count(*) FILTER (WHERE f.salida_retrasada_15 = false) / nullif(count(f.salida_retrasada_15), 0), 2) AS pct_puntualidad_salida,
       round(100.0 * count(*) FILTER (WHERE f.retraso_15 = false) / nullif(count(f.retraso_15), 0), 2) AS pct_puntualidad_llegada,
       round(avg(f.retraso_salida_min), 2)                          AS retraso_salida_promedio_min,
       round(avg(f.taxi_salida_min), 2)                             AS taxi_salida_promedio_min,
       count(*) FILTER (WHERE f.clima_origen_adverso)               AS vuelos_con_clima_adverso
FROM dw.fact_flights f
JOIN dw.dim_fecha   d  ON d.fecha_id    = f.fecha_id
JOIN dw.dim_airport ap ON ap.airport_id = f.origin_airport_id
GROUP BY d.anio, d.anio_mes, f.origin_airport_id, ap.codigo, ap.nombre, ap.ciudad, ap.estado,
         ap.latitud, ap.longitud, ap.lat_lon;
CREATE UNIQUE INDEX ux_mv_kpi_aeropuerto_mes ON dw.mv_kpi_aeropuerto_mes (anio_mes, airport_id);
COMMENT ON MATERIALIZED VIEW dw.mv_kpi_aeropuerto_mes IS 'KPI mensuales por aeropuerto de origen (equivale a data/marts/mart_mensual_aeropuerto.csv)';
