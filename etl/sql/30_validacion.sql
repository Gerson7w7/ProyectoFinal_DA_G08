-- =====================================================================
-- 30 · Reglas de validación.
--  Cuarentena (el registro no se puede usar):
--    C03 sin fecha, aerolínea, origen o destino; C04 aeropuerto sin zona horaria;
--    C05 marcado a la vez como cancelado y desviado; C06 distancia nula o <= 0.
--  Corrección + bandera (el registro se conserva):
--    C07 duración programada <= 0 -> NULL;  C08 tiempos de rodaje/aire negativos -> NULL.
--  Solo bandera (se conserva el valor):
--    C09 operado y no desviado sin retraso de llegada; C10 retraso > 24 h;
--    C11 retraso >= 15 min sin causas o con causas que no suman el retraso;
--    C12 cancelado con hora de salida registrada (regresó a puerta).
-- =====================================================================
CREATE OR REPLACE TABLE aero AS SELECT * FROM read_parquet('${REF_DIR}/ref_aeropuertos.parquet');

CREATE OR REPLACE TABLE stg_valid AS
SELECT v.*,
    CASE
      WHEN v.fecha_vuelo IS NULL OR v.airline_id IS NULL OR v.origin_airport_id IS NULL OR v.destination_airport_id IS NULL THEN 'C03 falta una clave obligatoria'
      WHEN ao.zona_horaria IS NULL OR ad.zona_horaria IS NULL THEN 'C04 aeropuerto sin zona horaria'
      WHEN coalesce(v.cancelado, false) AND coalesce(v.desviado, false) THEN 'C05 cancelado y desviado a la vez'
      WHEN v.distancia_millas IS NULL OR v.distancia_millas <= 0 THEN 'C06 distancia nula o no positiva'
    END AS motivo_cuarentena,
    ao.zona_horaria AS tz_origen, ad.zona_horaria AS tz_destino
FROM stg_dedup v
LEFT JOIN aero ao ON ao.airport_id = v.origin_airport_id
LEFT JOIN aero ad ON ad.airport_id = v.destination_airport_id;

INSERT INTO cuarentena
SELECT motivo_cuarentena, left(motivo_cuarentena, 3), _archivo_origen, _fila_origen,
       concat_ws(' | ', fecha_vuelo, aerolinea_codigo, numero_vuelo, origen, destino)
FROM stg_valid WHERE motivo_cuarentena IS NOT NULL;

CREATE OR REPLACE TABLE stg_valid AS
SELECT * EXCLUDE (motivo_cuarentena, duracion_prog_min, taxi_salida_min, taxi_llegada_min, tiempo_aire_min),
    CASE WHEN duracion_prog_min > 0 THEN duracion_prog_min END AS duracion_prog_min,
    CASE WHEN taxi_salida_min >= 0 THEN taxi_salida_min END AS taxi_salida_min,
    CASE WHEN taxi_llegada_min >= 0 THEN taxi_llegada_min END AS taxi_llegada_min,
    CASE WHEN tiempo_aire_min > 0 THEN tiempo_aire_min END AS tiempo_aire_min,
    coalesce(duracion_prog_min <= 0, false)                                        AS f_duracion_prog_invalida,
    coalesce(taxi_salida_min < 0 OR taxi_llegada_min < 0 OR tiempo_aire_min <= 0, false) AS f_tiempos_invalidos,
    (NOT coalesce(cancelado, false) AND NOT coalesce(desviado, false) AND retraso_llegada_min IS NULL) AS f_sin_retraso_llegada,
    coalesce(greatest(retraso_salida_min, retraso_llegada_min) > 1440, false)      AS f_retraso_extremo,
    (coalesce(llegada_retrasada_15, false) AND (retraso_aerolinea_min IS NULL OR
        abs(coalesce(retraso_aerolinea_min,0) + coalesce(retraso_clima_min,0) + coalesce(retraso_nas_min,0)
            + coalesce(retraso_seguridad_min,0) + coalesce(retraso_avion_tardio_min,0) - retraso_llegada_min) > 1)) AS f_causas_inconsistentes,
    (coalesce(cancelado, false) AND salida_real_hhmm IS NOT NULL)                  AS f_cancelado_con_salida
FROM stg_valid WHERE motivo_cuarentena IS NULL;
