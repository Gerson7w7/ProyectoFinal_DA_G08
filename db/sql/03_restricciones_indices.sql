-- =====================================================================
-- 03 · Llave primaria, llaves foráneas e índices de la tabla de hechos
-- Se ejecuta al inicializar la base y otra vez al final de cada carga
-- (db/cargar_hechos.py quita estas restricciones antes del COPY con 10_pre_carga.sql
-- y las recrea aquí: validar 69 M filas de una vez es mucho más rápido que fila por fila).
-- =====================================================================

-- Unicidad: en una tabla particionada la PK debe incluir la llave de partición.
-- flight_id ya es único por sí solo (lo comprueba la validación V03).
ALTER TABLE dw.fact_flights ADD CONSTRAINT pk_fact_flights PRIMARY KEY (flight_id, fecha_id);

-- Integridad referencial con las 7 dimensiones (10 llaves foráneas: aeropuerto, grupo de
-- retraso y bloque horario son dimensiones de rol y se usan dos veces cada una)
ALTER TABLE dw.fact_flights
    ADD CONSTRAINT fk_fact_fecha            FOREIGN KEY (fecha_id)               REFERENCES dw.dim_fecha (fecha_id),
    ADD CONSTRAINT fk_fact_aerolinea        FOREIGN KEY (airline_id)             REFERENCES dw.dim_airline (airline_id),
    ADD CONSTRAINT fk_fact_origen           FOREIGN KEY (origin_airport_id)      REFERENCES dw.dim_airport (airport_id),
    ADD CONSTRAINT fk_fact_destino          FOREIGN KEY (destination_airport_id) REFERENCES dw.dim_airport (airport_id),
    ADD CONSTRAINT fk_fact_grupo_distancia  FOREIGN KEY (grupo_distancia)        REFERENCES dw.dim_grupo_distancia (grupo_distancia),
    ADD CONSTRAINT fk_fact_bloque_salida    FOREIGN KEY (bloque_salida)          REFERENCES dw.dim_bloque_horario (bloque_horario),
    ADD CONSTRAINT fk_fact_bloque_llegada   FOREIGN KEY (bloque_llegada)         REFERENCES dw.dim_bloque_horario (bloque_horario),
    ADD CONSTRAINT fk_fact_grupo_ret_salida FOREIGN KEY (grupo_retraso_salida)   REFERENCES dw.dim_grupo_retraso (grupo_retraso),
    ADD CONSTRAINT fk_fact_grupo_ret_llegada FOREIGN KEY (grupo_retraso_llegada) REFERENCES dw.dim_grupo_retraso (grupo_retraso),
    ADD CONSTRAINT fk_fact_causa_cancelacion FOREIGN KEY (codigo_cancelacion)    REFERENCES dw.dim_causa_cancelacion (codigo_cancelacion);

-- Índices para los filtros del dashboard (aerolínea, aeropuerto, fecha).
-- Los datos se cargan ordenados por flight_id (que sigue la fecha), por eso un BRIN
-- sobre fecha_id es suficiente y ocupa unos pocos KB.
CREATE INDEX ix_fact_aerolinea ON dw.fact_flights (airline_id, fecha_id);
CREATE INDEX ix_fact_origen    ON dw.fact_flights (origin_airport_id, fecha_id);
CREATE INDEX ix_fact_destino   ON dw.fact_flights (destination_airport_id, fecha_id);
CREATE INDEX brin_fact_fecha   ON dw.fact_flights USING brin (fecha_id);
