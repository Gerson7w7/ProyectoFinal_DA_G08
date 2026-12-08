-- =====================================================================
-- 40 · Estandarización de fechas y zonas horarias.
-- La BTS reporta horas locales en formato hhmm (1..2400). Se construye:
--   * salida programada local (2400 = 00:00 del día siguiente) y en UTC con la
--     zona horaria IANA del aeropuerto de origen (respeta horario de verano);
--   * llegada programada UTC = salida programada UTC + duración programada,
--     y su hora local con la zona del destino (resuelve vuelos que cruzan la medianoche);
--   * salida y llegada reales = programadas + retraso (minutos).
-- Si falta la duración programada se usa CRSArrTime del mismo día (+1 si es menor).
-- C14: si la llegada programada resultante no es posterior a la salida (horario imposible
-- en la fuente), las horas de llegada quedan NULL y se marca f_horario_prog_imposible.
-- La sesión trabaja en UTC para no depender de la zona del equipo.
-- =====================================================================
SET TimeZone = 'UTC';
CREATE OR REPLACE MACRO a_ts(f, hm) AS
    CAST(f AS TIMESTAMP) + to_minutes(CAST((hm // 100) * 60 + hm % 100 AS BIGINT));      -- 2400 suma 24 h
CREATE OR REPLACE MACRO local_a_utc(tz, ts) AS timezone('UTC', timezone(tz, ts));
CREATE OR REPLACE MACRO utc_a_local(tz, ts) AS timezone(tz, timezone('UTC', ts));

CREATE OR REPLACE TABLE stg_fechas AS
WITH b AS (
    SELECT *, a_ts(fecha_vuelo, salida_prog_hhmm) AS salida_prog_local
    FROM stg_valid),
c AS (
    SELECT *, local_a_utc(tz_origen, salida_prog_local) AS salida_prog_utc FROM b),
d AS (
    SELECT *,
        coalesce(salida_prog_utc + to_minutes(duracion_prog_min::BIGINT),
                 local_a_utc(tz_destino, a_ts(fecha_vuelo, llegada_prog_hhmm)
                     + CASE WHEN llegada_prog_hhmm < salida_prog_hhmm THEN INTERVAL 1 DAY ELSE INTERVAL 0 DAY END)) AS llegada_calc_utc
    FROM c),
d2 AS (
    SELECT * EXCLUDE (llegada_calc_utc),
        CASE WHEN llegada_calc_utc > salida_prog_utc THEN llegada_calc_utc END AS llegada_prog_utc,
        coalesce(llegada_calc_utc <= salida_prog_utc, false) AS f_horario_prog_imposible
    FROM d)
SELECT *,
    utc_a_local(tz_destino, llegada_prog_utc)                                   AS llegada_prog_local,
    salida_prog_utc + to_minutes(retraso_salida_min::BIGINT)                    AS salida_real_utc,
    utc_a_local(tz_origen, salida_prog_utc + to_minutes(retraso_salida_min::BIGINT)) AS salida_real_local,
    llegada_prog_utc + to_minutes(retraso_llegada_min::BIGINT)                  AS llegada_real_utc,
    utc_a_local(tz_destino, llegada_prog_utc + to_minutes(retraso_llegada_min::BIGINT)) AS llegada_real_local,
    -- comprobaciones: la hora local reconstruida debe coincidir con la reportada por la BTS
    (hour(utc_a_local(tz_destino, llegada_prog_utc)) * 100 + minute(utc_a_local(tz_destino, llegada_prog_utc))) % 2400
        <> llegada_prog_hhmm % 2400                                             AS f_llegada_prog_no_coincide,
    (salida_real_hhmm IS NOT NULL AND retraso_salida_min IS NOT NULL AND
     (hour(utc_a_local(tz_origen, salida_prog_utc + to_minutes(retraso_salida_min::BIGINT))) * 100
      + minute(utc_a_local(tz_origen, salida_prog_utc + to_minutes(retraso_salida_min::BIGINT)))) % 2400
        <> salida_real_hhmm % 2400)                                             AS f_salida_real_no_coincide
FROM d2;
