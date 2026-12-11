-- =====================================================================
-- 01 · Esquema del modelo en estrella (PostgreSQL 16)
-- Rol: Data Engineering – Base de datos e infraestructura (Grupo 8)
--
-- Granularidad de la tabla de hechos: un vuelo programado (BTS On-Time, 2016-01 a 2026-09).
-- Esquemas:  dw      → dimensiones, hechos y vistas para BI
--            control → bitácora de cargas, resultados de validación y monitoreo
-- Se ejecuta automáticamente la primera vez que arranca el contenedor (db/init/00_inicializar.sh).
-- =====================================================================
CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS control;
COMMENT ON SCHEMA dw IS 'Modelo en estrella de vuelos BTS 2016-2026 (Grupo 8)';
COMMENT ON SCHEMA control IS 'Bitácora de cargas, validaciones y monitoreo';

-- ---------------------------------------------------------------------
-- Dimensiones (fuente: data/clean/ref/*.csv, generadas por el ETL a partir
-- de las tablas "Get Lookup Table" de la BTS, OurAirports, NOAA y holidays)
-- ---------------------------------------------------------------------
CREATE TABLE dw.dim_fecha (
    fecha_id                    INTEGER     PRIMARY KEY,              -- AAAAMMDD
    fecha                       DATE        NOT NULL UNIQUE,
    anio                        SMALLINT    NOT NULL,
    trimestre                   SMALLINT    NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    mes                         SMALLINT    NOT NULL CHECK (mes BETWEEN 1 AND 12),
    nombre_mes                  VARCHAR(12) NOT NULL,
    anio_mes                    CHAR(7)     NOT NULL,                 -- AAAA-MM
    semana_iso                  SMALLINT    NOT NULL CHECK (semana_iso BETWEEN 1 AND 53),
    anio_iso                    SMALLINT    NOT NULL,
    dia_mes                     SMALLINT    NOT NULL CHECK (dia_mes BETWEEN 1 AND 31),
    dia_semana                  SMALLINT    NOT NULL CHECK (dia_semana BETWEEN 1 AND 7),  -- 1 = lunes
    nombre_dia                  VARCHAR(10) NOT NULL,
    fin_de_semana               BOOLEAN     NOT NULL,
    temporada                   VARCHAR(10) NOT NULL,
    dia_festivo                 BOOLEAN     NOT NULL,
    nombre_festivo              TEXT,
    dias_a_festivo_mas_cercano  SMALLINT,
    ventana_festiva             BOOLEAN     NOT NULL                  -- a 3 días o menos de un festivo
);
COMMENT ON TABLE dw.dim_fecha IS 'Calendario 2016-2026 con festivos federales de EE. UU. y temporada (ref_fechas)';

CREATE TABLE dw.dim_airline (
    airline_id          INTEGER    PRIMARY KEY,                       -- DOT ID de la aerolínea
    codigo              VARCHAR(3) NOT NULL,
    codigos_historicos  TEXT,
    total_vuelos        BIGINT,                                       -- vuelos en el periodo (según el ETL)
    primera_fecha       DATE,
    ultima_fecha        DATE,
    nombre              TEXT       NOT NULL,
    nombre_comercial    TEXT
);
COMMENT ON TABLE dw.dim_airline IS 'Aerolíneas (L_AIRLINE_ID, L_UNIQUE_CARRIERS, L_CARRIER_HISTORY)';

CREATE TABLE dw.dim_airport (
    airport_id          INTEGER      PRIMARY KEY,                     -- ID de aeropuerto de la BTS
    codigo              VARCHAR(4)   NOT NULL,                        -- IATA
    ciudad              TEXT,
    estado              VARCHAR(3),
    codigos_historicos  TEXT,
    total_apariciones   BIGINT,
    primera_fecha       DATE,
    ultima_fecha        DATE,
    nombre              TEXT,
    latitud             NUMERIC(9,6),
    longitud            NUMERIC(9,6),
    icao                TEXT,
    fuente_coordenadas  TEXT,
    zona_horaria        TEXT,                                         -- zona IANA
    estacion_ghcn       VARCHAR(11),                                  -- estación NOAA usada para el clima
    dist_estacion_km    NUMERIC(7,2),
    tipo_estacion       TEXT,
    -- "lat,lon" listo para el campo geográfico de Looker Studio
    lat_lon             TEXT GENERATED ALWAYS AS (
                            CASE WHEN latitud IS NOT NULL AND longitud IS NOT NULL
                                 THEN latitud::text || ',' || longitud::text END) STORED
);
COMMENT ON TABLE dw.dim_airport IS 'Aeropuertos (L_AIRPORT_ID + OurAirports + zona horaria + estación NOAA). Dimensión de rol: origen y destino';

-- Dimensiones pequeñas tomadas directamente de "Get Lookup Table"
CREATE TABLE dw.dim_causa_cancelacion (
    codigo_cancelacion  CHAR(1) PRIMARY KEY,                          -- A, B, C, D
    descripcion_bts     TEXT    NOT NULL,
    causa_cancelacion   TEXT    NOT NULL
);
COMMENT ON TABLE dw.dim_causa_cancelacion IS 'L_CANCELLATION';

CREATE TABLE dw.dim_grupo_distancia (
    grupo_distancia  SMALLINT PRIMARY KEY,                            -- intervalos de 250 millas
    descripcion_bts  TEXT     NOT NULL
);
COMMENT ON TABLE dw.dim_grupo_distancia IS 'L_DISTANCE_GROUP_250';

CREATE TABLE dw.dim_grupo_retraso (
    grupo_retraso    SMALLINT PRIMARY KEY,                            -- intervalos de 15 min (-2 … 12)
    descripcion_bts  TEXT     NOT NULL
);
COMMENT ON TABLE dw.dim_grupo_retraso IS 'L_ONTIME_DELAY_GROUPS. Dimensión de rol: grupo de retraso de salida y de llegada';

CREATE TABLE dw.dim_bloque_horario (
    bloque_horario   VARCHAR(9) PRIMARY KEY,                          -- ej. 0700-0759
    descripcion_bts  TEXT       NOT NULL
);
COMMENT ON TABLE dw.dim_bloque_horario IS 'L_DEPARRBLK. Dimensión de rol: bloque de salida y de llegada';

-- ---------------------------------------------------------------------
-- Tabla de hechos, particionada por año (rango de fecha_id).
-- Particionar permite recargar un año de forma idempotente (TRUNCATE de su
-- partición) y que las consultas filtradas por fecha lean solo los años necesarios.
-- Las columnas deben coincidir con COLUMNAS_HECHOS de db/config.py.
-- ---------------------------------------------------------------------
CREATE TABLE dw.fact_flights (
    -- Llaves
    flight_id                    BIGINT      NOT NULL,                -- llave sustituta del ETL
    fecha_id                     INTEGER     NOT NULL,
    airline_id                   INTEGER     NOT NULL,
    origin_airport_id            INTEGER     NOT NULL,
    destination_airport_id       INTEGER     NOT NULL,
    grupo_distancia              SMALLINT,
    bloque_salida                VARCHAR(9),
    bloque_llegada               VARCHAR(9),
    grupo_retraso_salida         SMALLINT,
    grupo_retraso_llegada        SMALLINT,
    codigo_cancelacion           CHAR(1),
    -- Dimensiones degeneradas
    numero_vuelo                 INTEGER,
    matricula                    VARCHAR(10),
    ruta                         VARCHAR(9),                          -- ej. ATL-LAX
    -- Horarios (local = hora del aeropuerto; utc = UTC)
    salida_prog_local            TIMESTAMP,
    salida_real_local            TIMESTAMP,
    llegada_prog_local           TIMESTAMP,
    llegada_real_local           TIMESTAMP,
    salida_prog_utc              TIMESTAMP,
    llegada_prog_utc             TIMESTAMP,
    hora_salida_prog             SMALLINT    CHECK (hora_salida_prog BETWEEN 0 AND 23),
    franja_horaria               VARCHAR(10),
    -- Medidas
    distancia_millas             NUMERIC(7,1),
    distancia_km                 NUMERIC(8,1),
    duracion_prog_min            INTEGER,
    duracion_real_min            INTEGER,
    tiempo_aire_min              INTEGER,
    taxi_salida_min              INTEGER,
    taxi_llegada_min             INTEGER,
    retraso_salida_min           INTEGER,                             -- negativo = adelantado
    retraso_llegada_min          INTEGER,
    retraso_total_min            INTEGER,                             -- retraso de llegada con negativos = 0
    minutos_recuperados_en_vuelo INTEGER,
    retraso_aerolinea_min        INTEGER,
    retraso_clima_min            INTEGER,
    retraso_nas_min              INTEGER,
    retraso_seguridad_min        INTEGER,
    retraso_avion_tardio_min     INTEGER,
    aterrizajes_desvio           SMALLINT,
    tiempo_extra_puerta_min      INTEGER,
    -- Indicadores
    salida_retrasada_15          BOOLEAN,
    retraso_15                   BOOLEAN,                             -- llegada con 15 min o más; NULL si cancelado/desviado
    cancelado                    BOOLEAN     NOT NULL,
    desviado                     BOOLEAN     NOT NULL,
    regreso_a_puerta             BOOLEAN,
    estado_vuelo                 VARCHAR(10) NOT NULL
        CHECK (estado_vuelo IN ('a_tiempo', 'retrasado', 'cancelado', 'desviado', 'sin_dato')),
    categoria_retraso            VARCHAR(10) NOT NULL
        CHECK (categoria_retraso IN ('a_tiempo', 'leve', 'moderado', 'severo', 'cancelado', 'desviado', 'sin_dato')),
    causa_principal_retraso      VARCHAR(20),
    -- Clima observado (NOAA GHCN-Daily) en origen (día de salida) y destino (día de llegada)
    clima_origen_precip_mm       REAL,
    clima_origen_nieve_mm        REAL,
    clima_origen_temp_max_c      REAL,
    clima_origen_racha_max_ms    REAL,
    clima_origen_adverso         BOOLEAN,
    clima_origen_indice_adverso  SMALLINT,
    clima_destino_precip_mm      REAL,
    clima_destino_nieve_mm       REAL,
    clima_destino_adverso        BOOLEAN,
    clima_destino_indice_adverso SMALLINT,
    -- Banderas de calidad del ETL (filas conservadas pero marcadas)
    f_duracion_prog_invalida     BOOLEAN,
    f_tiempos_invalidos          BOOLEAN,
    f_sin_retraso_llegada        BOOLEAN,
    f_retraso_extremo            BOOLEAN,
    f_causas_inconsistentes      BOOLEAN,
    f_cancelado_con_salida       BOOLEAN,
    f_horario_prog_imposible     BOOLEAN,
    f_llegada_prog_no_coincide   BOOLEAN,
    f_salida_real_no_coincide    BOOLEAN
) PARTITION BY RANGE (fecha_id);
COMMENT ON TABLE dw.fact_flights IS 'Hechos: un vuelo programado. Particionada por año (fecha_id AAAAMMDD)';

-- Una partición por año del periodo asignado al Grupo 8 (2016-2026)
DO $$
BEGIN
    FOR a IN 2016..2026 LOOP
        EXECUTE format(
            'CREATE TABLE IF NOT EXISTS dw.fact_flights_%s PARTITION OF dw.fact_flights FOR VALUES FROM (%s) TO (%s)',
            a, a * 10000 + 101, (a + 1) * 10000 + 101);
    END LOOP;
END $$;
