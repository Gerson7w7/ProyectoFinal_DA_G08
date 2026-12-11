-- =====================================================================
-- 20 · Validación de integridad del modelo en estrella
-- Devuelve UNA fila: cada columna es un conteo de casos problemáticos (0 = correcto),
-- salvo filas_hechos. db/validar.py la ejecuta, la traduce a pruebas V02-V19 y
-- agrega el conteo contra el Parquet (V01) y el cuadre contra los marts (V20-V21).
-- Las comprobaciones sobre hechos se hacen en un solo recorrido de la tabla.
-- =====================================================================
WITH h AS (
    SELECT
        count(*) AS filas_hechos,
        count(*) - count(DISTINCT f.flight_id) AS flight_id_duplicados,
        count(*) FILTER (WHERE f.fecha_id IS NULL OR f.airline_id IS NULL
                            OR f.origin_airport_id IS NULL OR f.destination_airport_id IS NULL) AS claves_nulas,
        -- Integridad referencial (huérfanos)
        count(*) FILTER (WHERE df.fecha_id IS NULL)   AS huerfanos_fecha,
        count(*) FILTER (WHERE da.airline_id IS NULL) AS huerfanos_aerolinea,
        count(*) FILTER (WHERE ao.airport_id IS NULL) AS huerfanos_origen,
        count(*) FILTER (WHERE ad.airport_id IS NULL) AS huerfanos_destino,
        count(*) FILTER (WHERE (f.grupo_distancia       IS NOT NULL AND gd.grupo_distancia    IS NULL)
                            OR (f.bloque_salida         IS NOT NULL AND bs.bloque_horario     IS NULL)
                            OR (f.bloque_llegada        IS NOT NULL AND bl.bloque_horario     IS NULL)
                            OR (f.grupo_retraso_salida  IS NOT NULL AND rs.grupo_retraso      IS NULL)
                            OR (f.grupo_retraso_llegada IS NOT NULL AND rl.grupo_retraso      IS NULL)
                            OR (f.codigo_cancelacion    IS NOT NULL AND cc.codigo_cancelacion IS NULL)) AS huerfanos_lookups,
        -- Reglas de negocio
        count(*) FILTER (WHERE f.fecha_id NOT BETWEEN 20160101 AND 20260930) AS fuera_de_periodo,
        count(*) FILTER (WHERE (f.cancelado AND f.codigo_cancelacion IS NULL)
                            OR (NOT f.cancelado AND f.codigo_cancelacion IS NOT NULL)) AS cancelacion_incoherente,
        count(*) FILTER (WHERE f.retraso_15 IS NOT NULL AND (f.cancelado OR f.desviado)) AS retraso15_en_cancelados_desviados,
        count(*) FILTER (WHERE f.retraso_15 IS NOT NULL
                           AND f.retraso_15 IS DISTINCT FROM (f.retraso_llegada_min >= 15)) AS retraso15_incoherente,
        count(*) FILTER (WHERE (f.cancelado AND f.estado_vuelo <> 'cancelado')
                            OR (f.retraso_15 AND f.estado_vuelo <> 'retrasado')
                            OR (f.retraso_15 = false AND f.estado_vuelo <> 'a_tiempo')) AS estado_incoherente,
        count(*) FILTER (WHERE f.distancia_millas <= 0) AS distancia_no_positiva,
        count(*) FILTER (WHERE f.llegada_prog_utc <= f.salida_prog_utc) AS llegada_antes_de_salida
    FROM dw.fact_flights f
    LEFT JOIN dw.dim_fecha             df ON df.fecha_id           = f.fecha_id
    LEFT JOIN dw.dim_airline           da ON da.airline_id         = f.airline_id
    LEFT JOIN dw.dim_airport           ao ON ao.airport_id         = f.origin_airport_id
    LEFT JOIN dw.dim_airport           ad ON ad.airport_id         = f.destination_airport_id
    LEFT JOIN dw.dim_grupo_distancia   gd ON gd.grupo_distancia    = f.grupo_distancia
    LEFT JOIN dw.dim_bloque_horario    bs ON bs.bloque_horario     = f.bloque_salida
    LEFT JOIN dw.dim_bloque_horario    bl ON bl.bloque_horario     = f.bloque_llegada
    LEFT JOIN dw.dim_grupo_retraso     rs ON rs.grupo_retraso      = f.grupo_retraso_salida
    LEFT JOIN dw.dim_grupo_retraso     rl ON rl.grupo_retraso      = f.grupo_retraso_llegada
    LEFT JOIN dw.dim_causa_cancelacion cc ON cc.codigo_cancelacion = f.codigo_cancelacion
)
SELECT h.*,
       -- Restricciones declaradas
       1  - (SELECT count(*) FROM pg_constraint
             WHERE conrelid = 'dw.fact_flights'::regclass AND contype = 'p') AS falta_pk_hechos,
       10 - (SELECT count(*) FROM pg_constraint
             WHERE conrelid = 'dw.fact_flights'::regclass AND contype = 'f') AS fk_faltantes,
       -- Dimensiones
       (SELECT count(*) FROM dw.dim_fecha
        WHERE to_char(fecha, 'YYYYMMDD')::int <> fecha_id)                AS dim_fecha_inconsistente,
       (SELECT count(*) FROM dw.dim_airport WHERE lat_lon IS NULL)         AS aeropuertos_sin_coordenadas
FROM h;
