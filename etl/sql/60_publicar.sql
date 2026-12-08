-- =====================================================================
-- 60 · Publicación: dataset limpio (Parquet particionado por año), cuarentena
-- y tablas agregadas (marts) para el dashboard de Looker Studio.
-- Puntualidad = vuelos con llegada < 15 min / vuelos operados con dato de llegada.
-- =====================================================================
COPY (SELECT * FROM vuelos_limpios ORDER BY flight_id)
  TO '${CLEAN}/vuelos_limpios' (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (anio), OVERWRITE_OR_IGNORE true, FILENAME_PATTERN 'vuelos_{i}');
COPY cuarentena TO '${CLEAN}/cuarentena.parquet' (FORMAT parquet, COMPRESSION zstd);

COPY (
  SELECT anio, anio_mes, mes, airline_id, aerolinea_codigo,
         count(*) AS vuelos_programados,
         count(*) FILTER (WHERE NOT cancelado) AS vuelos_operados,
         count(*) FILTER (WHERE cancelado) AS cancelados, count(*) FILTER (WHERE desviado) AS desviados,
         count(*) FILTER (WHERE retraso_15) AS retrasados_15,
         round(100.0 * count(*) FILTER (WHERE retraso_15 = false) / nullif(count(retraso_15), 0), 2) AS pct_puntualidad,
         round(100.0 * count(*) FILTER (WHERE cancelado) / count(*), 2) AS pct_cancelacion,
         round(avg(retraso_llegada_min), 2) AS retraso_llegada_promedio_min,
         round(avg(retraso_salida_min), 2) AS retraso_salida_promedio_min,
         round(avg(retraso_total_min) FILTER (WHERE retraso_15), 2) AS retraso_promedio_de_retrasados_min,
         sum(retraso_aerolinea_min) AS min_causa_aerolinea, sum(retraso_clima_min) AS min_causa_clima,
         sum(retraso_nas_min) AS min_causa_sistema_nacional, sum(retraso_seguridad_min) AS min_causa_seguridad,
         sum(retraso_avion_tardio_min) AS min_causa_avion_tardio,
         round(avg(duracion_prog_min), 1) AS duracion_prog_promedio_min, round(avg(duracion_real_min), 1) AS duracion_real_promedio_min
  FROM vuelos_limpios GROUP BY ALL ORDER BY anio_mes, aerolinea_codigo)
  TO '${MARTS}/mart_mensual_aerolinea.csv' (HEADER);

COPY (
  SELECT v.anio, v.anio_mes, v.origin_airport_id AS airport_id, v.origen AS codigo, a.nombre, v.origen_ciudad AS ciudad, v.origen_estado AS estado,
         a.lat, a.lon,
         count(*) AS salidas_programadas, count(*) FILTER (WHERE NOT cancelado) AS salidas_operadas,
         count(*) FILTER (WHERE cancelado) AS cancelados, count(*) FILTER (WHERE salida_retrasada_15) AS salidas_retrasadas_15,
         round(100.0 * count(*) FILTER (WHERE salida_retrasada_15 = false) / nullif(count(salida_retrasada_15), 0), 2) AS pct_puntualidad_salida,
         round(100.0 * count(*) FILTER (WHERE retraso_15 = false) / nullif(count(retraso_15), 0), 2) AS pct_puntualidad_llegada,
         round(avg(retraso_salida_min), 2) AS retraso_salida_promedio_min,
         round(avg(taxi_salida_min), 2) AS taxi_salida_promedio_min,
         count(*) FILTER (WHERE clima_origen_adverso) AS vuelos_con_clima_adverso
  FROM vuelos_limpios v LEFT JOIN aero a ON a.airport_id = v.origin_airport_id
  GROUP BY ALL ORDER BY anio_mes, codigo)
  TO '${MARTS}/mart_mensual_aeropuerto.csv' (HEADER);

COPY (
  SELECT anio, aerolinea_codigo, categoria_retraso, count(*) AS vuelos
  FROM vuelos_limpios GROUP BY ALL ORDER BY anio, aerolinea_codigo, categoria_retraso)
  TO '${MARTS}/mart_distribucion_retrasos.csv' (HEADER);

COPY (
  SELECT anio, least(greatest(retraso_llegada_min // 15 * 15, -60), 300) AS intervalo_retraso_min, count(*) AS vuelos
  FROM vuelos_limpios WHERE retraso_llegada_min IS NOT NULL GROUP BY ALL ORDER BY anio, intervalo_retraso_min)
  TO '${MARTS}/mart_histograma_retraso_llegada.csv' (HEADER);

COPY (
  SELECT anio, dia_semana, nombre_dia, hora_salida_prog, franja_horaria, count(*) AS vuelos,
         round(100.0 * count(*) FILTER (WHERE retraso_15 = false) / nullif(count(retraso_15), 0), 2) AS pct_puntualidad,
         round(avg(retraso_llegada_min), 2) AS retraso_llegada_promedio_min
  FROM vuelos_limpios GROUP BY ALL ORDER BY anio, dia_semana, hora_salida_prog)
  TO '${MARTS}/mart_hora_dia.csv' (HEADER);

COPY (
  SELECT fecha_vuelo, anio, mes, dia_festivo, nombre_festivo, ventana_festiva, temporada,
         count(*) AS vuelos, count(*) FILTER (WHERE cancelado) AS cancelados,
         round(100.0 * count(*) FILTER (WHERE retraso_15 = false) / nullif(count(retraso_15), 0), 2) AS pct_puntualidad,
         round(100.0 * avg(clima_origen_adverso::INT), 2) AS pct_vuelos_clima_adverso_origen
  FROM vuelos_limpios GROUP BY ALL ORDER BY fecha_vuelo)
  TO '${MARTS}/mart_diario_calendario_clima.csv' (HEADER);
