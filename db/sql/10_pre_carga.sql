-- =====================================================================
-- 10 · Antes de cargar hechos: quitar PK, llaves foráneas e índices de fact_flights.
-- Cargar 69 M filas sin índices y crearlos al final es varias veces más rápido.
-- db/cargar_hechos.py lo ejecuta automáticamente y al terminar vuelve a correr
-- 03_restricciones_indices.sql. Las dimensiones conservan sus llaves.
-- =====================================================================
ALTER TABLE dw.fact_flights
    DROP CONSTRAINT IF EXISTS fk_fact_fecha,
    DROP CONSTRAINT IF EXISTS fk_fact_aerolinea,
    DROP CONSTRAINT IF EXISTS fk_fact_origen,
    DROP CONSTRAINT IF EXISTS fk_fact_destino,
    DROP CONSTRAINT IF EXISTS fk_fact_grupo_distancia,
    DROP CONSTRAINT IF EXISTS fk_fact_bloque_salida,
    DROP CONSTRAINT IF EXISTS fk_fact_bloque_llegada,
    DROP CONSTRAINT IF EXISTS fk_fact_grupo_ret_salida,
    DROP CONSTRAINT IF EXISTS fk_fact_grupo_ret_llegada,
    DROP CONSTRAINT IF EXISTS fk_fact_causa_cancelacion,
    DROP CONSTRAINT IF EXISTS pk_fact_flights;

DROP INDEX IF EXISTS dw.ix_fact_aerolinea;
DROP INDEX IF EXISTS dw.ix_fact_origen;
DROP INDEX IF EXISTS dw.ix_fact_destino;
DROP INDEX IF EXISTS dw.brin_fact_fecha;
