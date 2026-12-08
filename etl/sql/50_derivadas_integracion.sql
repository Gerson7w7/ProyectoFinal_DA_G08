-- =====================================================================
-- 50 · Columnas derivadas e integración con calendario y clima.
-- Definiciones acordadas con el grupo:
--   estado_vuelo      : a_tiempo | retrasado | cancelado | desviado | sin_dato
--   retraso_total_min : minutos de retraso a la llegada, negativos = 0 (= ArrDelayMinutes);
--                       para vuelos retrasados >= 15 min coincide con la suma de las 5 causas.
--   categoria_retraso : a_tiempo (<15) | leve (15-44) | moderado (45-119) | severo (>=120) | cancelado | desviado | sin_dato
--   retraso_15        : variable objetivo del modelo (llegada con 15 min o más), NULL si no aplica.
-- Clima: día local de salida en el origen y día local de llegada programada en el destino.
-- =====================================================================
CREATE OR REPLACE TABLE ref_fechas AS SELECT * FROM read_parquet('${REF_DIR}/ref_fechas.parquet');
CREATE OR REPLACE TABLE clima AS SELECT * FROM read_parquet('${CLIMA_PARQUET}');

CREATE OR REPLACE TABLE vuelos_limpios AS
WITH x AS (
SELECT v.*,
    CASE WHEN cancelado THEN 'cancelado' WHEN desviado THEN 'desviado'
         WHEN retraso_llegada_min IS NULL THEN 'sin_dato'
         WHEN retraso_llegada_min >= 15 THEN 'retrasado' ELSE 'a_tiempo' END                AS estado_vuelo,
    CASE WHEN NOT cancelado AND NOT desviado THEN greatest(retraso_llegada_min, 0) END     AS retraso_total_min,
    CASE WHEN cancelado THEN 'cancelado' WHEN desviado THEN 'desviado'
         WHEN retraso_llegada_min IS NULL THEN 'sin_dato'
         WHEN retraso_llegada_min < 15 THEN 'a_tiempo' WHEN retraso_llegada_min < 45 THEN 'leve'
         WHEN retraso_llegada_min < 120 THEN 'moderado' ELSE 'severo' END                  AS categoria_retraso,
    CASE WHEN coalesce(llegada_retrasada_15, false) AND retraso_aerolinea_min IS NOT NULL THEN
         CASE greatest(retraso_aerolinea_min, retraso_clima_min, retraso_nas_min, retraso_seguridad_min, retraso_avion_tardio_min)
              WHEN retraso_avion_tardio_min THEN 'avion_tardio' WHEN retraso_aerolinea_min THEN 'aerolinea'
              WHEN retraso_nas_min THEN 'sistema_nacional' WHEN retraso_clima_min THEN 'clima' ELSE 'seguridad' END
    END                                                                                    AS causa_principal_retraso
FROM stg_fechas v)
SELECT
    row_number() OVER (ORDER BY x.fecha_vuelo, x.aerolinea_codigo, x.numero_vuelo, x.salida_prog_local, x.origen, x.destino) AS flight_id,
    f.fecha_id, x.fecha_vuelo,
    f.anio, f.trimestre, f.mes, f.nombre_mes, f.anio_mes, f.semana_iso, f.dia_semana, f.nombre_dia, f.fin_de_semana,
    f.temporada, f.dia_festivo, f.nombre_festivo, f.ventana_festiva,
    x.airline_id, x.aerolinea_codigo, x.numero_vuelo, x.matricula,
    x.origin_airport_id, x.origen, x.origen_ciudad, x.origen_estado, x.tz_origen,
    x.destination_airport_id, x.destino, x.destino_ciudad, x.destino_estado, x.tz_destino,
    x.origen || '-' || x.destino AS ruta, x.origen_mercado_id, x.destino_mercado_id,
    x.distancia_millas, round(x.distancia_millas * 1.609344, 1) AS distancia_km, x.grupo_distancia,
    -- programado vs. real (horas locales y UTC)
    x.salida_prog_local, x.salida_prog_utc, x.salida_real_local, x.salida_real_utc,
    x.llegada_prog_local, x.llegada_prog_utc, x.llegada_real_local, x.llegada_real_utc,
    hour(x.salida_prog_local) AS hora_salida_prog,
    CASE WHEN hour(x.salida_prog_local) < 6 THEN 'madrugada' WHEN hour(x.salida_prog_local) < 12 THEN 'mañana'
         WHEN hour(x.salida_prog_local) < 18 THEN 'tarde' ELSE 'noche' END AS franja_horaria,
    x.bloque_salida, x.bloque_llegada,
    x.duracion_prog_min, x.duracion_real_min, x.tiempo_aire_min, x.taxi_salida_min, x.taxi_llegada_min,
    -- desempeño
    x.retraso_salida_min, x.salida_retrasada_15, x.grupo_retraso_salida,
    x.retraso_llegada_min, x.llegada_retrasada_15 AS retraso_15, x.grupo_retraso_llegada,
    x.retraso_total_min, x.categoria_retraso, x.estado_vuelo,
    x.retraso_salida_min - x.retraso_llegada_min AS minutos_recuperados_en_vuelo,
    -- causas
    x.retraso_aerolinea_min, x.retraso_clima_min, x.retraso_nas_min, x.retraso_seguridad_min, x.retraso_avion_tardio_min,
    x.causa_principal_retraso,
    -- cancelaciones y desvíos
    x.cancelado, x.codigo_cancelacion,
    CASE x.codigo_cancelacion WHEN 'A' THEN 'aerolínea' WHEN 'B' THEN 'clima' WHEN 'C' THEN 'sistema nacional de aviación' WHEN 'D' THEN 'seguridad' END AS causa_cancelacion,
    x.desviado, x.aterrizajes_desvio, x.desvio_llego_destino, x.retraso_llegada_desvio_min, x.aeropuerto_desvio,
    -- regreso a puerta en el origen
    x.primera_salida_puerta_hhmm, x.tiempo_extra_puerta_min, x.mayor_tiempo_extra_puerta_min,
    (x.tiempo_extra_puerta_min > 0) AS regreso_a_puerta,
    -- clima en el origen (día de salida) y en el destino (día de llegada programada)
    co.precip_mm AS clima_origen_precip_mm, co.nieve_mm AS clima_origen_nieve_mm, co.temp_max_c AS clima_origen_temp_max_c,
    co.temp_min_c AS clima_origen_temp_min_c, co.racha_max_ms AS clima_origen_racha_max_ms,
    co.tormenta_electrica AS clima_origen_tormenta, co.niebla AS clima_origen_niebla,
    co.clima_adverso AS clima_origen_adverso, co.indice_clima_adverso AS clima_origen_indice_adverso,
    cd.precip_mm AS clima_destino_precip_mm, cd.nieve_mm AS clima_destino_nieve_mm, cd.temp_max_c AS clima_destino_temp_max_c,
    cd.temp_min_c AS clima_destino_temp_min_c, cd.racha_max_ms AS clima_destino_racha_max_ms,
    cd.tormenta_electrica AS clima_destino_tormenta, cd.niebla AS clima_destino_niebla,
    cd.clima_adverso AS clima_destino_adverso, cd.indice_clima_adverso AS clima_destino_indice_adverso,
    -- banderas de calidad
    x.f_duracion_prog_invalida, x.f_tiempos_invalidos, x.f_sin_retraso_llegada, x.f_retraso_extremo,
    x.f_causas_inconsistentes, x.f_cancelado_con_salida, x.f_horario_prog_imposible, x.f_llegada_prog_no_coincide, x.f_salida_real_no_coincide,
    -- linaje
    x._archivo_origen AS archivo_origen, x._fila_origen AS fila_origen
FROM x
LEFT JOIN ref_fechas f ON f.fecha = x.fecha_vuelo
LEFT JOIN clima co ON co.airport_id = x.origin_airport_id      AND co.fecha = x.fecha_vuelo
LEFT JOIN clima cd ON cd.airport_id = x.destination_airport_id AND cd.fecha = CAST(x.llegada_prog_local AS DATE);
