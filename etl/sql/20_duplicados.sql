-- =====================================================================
-- 20 · Duplicados.
--  a) exactos: todas las columnas de negocio iguales  -> se conserva 1.
--  b) por clave natural (fecha, aerolínea, número de vuelo, origen, destino,
--     hora programada): se conserva el registro con más información operativa
--     (no cancelado, con hora real) y el resto va a cuarentena con su motivo.
-- =====================================================================
CREATE OR REPLACE TABLE cuarentena (
    motivo VARCHAR, regla VARCHAR, archivo_origen VARCHAR, fila_origen BIGINT, detalle VARCHAR);

CREATE OR REPLACE TABLE stg_dedup AS
SELECT * EXCLUDE (rn_exacto, rn_clave), rn_clave FROM (
    SELECT *,
        -- huella de 64 bits de todas las columnas de negocio (los NULL cuentan como iguales)
        row_number() OVER (PARTITION BY hash(*COLUMNS(* EXCLUDE (_archivo_origen, _fila_origen))) ORDER BY _archivo_origen, _fila_origen) AS rn_exacto,
        row_number() OVER (PARTITION BY fecha_vuelo, airline_id, numero_vuelo, origin_airport_id, destination_airport_id, salida_prog_hhmm
                           ORDER BY coalesce(cancelado, true), (salida_real_hhmm IS NULL), _archivo_origen, _fila_origen) AS rn_clave
    FROM stg_vuelos)
WHERE rn_exacto = 1;

INSERT INTO cuarentena
SELECT 'duplicado por clave natural', 'C02', _archivo_origen, _fila_origen,
       concat_ws(' | ', fecha_vuelo, aerolinea_codigo, numero_vuelo, origen, destino, salida_prog_hhmm)
FROM stg_dedup WHERE rn_clave > 1;

CREATE OR REPLACE TABLE stg_dedup AS SELECT * EXCLUDE (rn_clave) FROM stg_dedup WHERE rn_clave = 1;
