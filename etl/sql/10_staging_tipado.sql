-- =====================================================================
-- 10 · Staging: tipado de la capa RAW (todo texto) a tipos correctos.
-- Los valores que no se pueden convertir quedan NULL; su conteo se mide en
-- qa_conversion (script 06) para el informe de calidad.
-- =====================================================================
CREATE OR REPLACE MACRO hhmm(x) AS TRY_CAST(NULLIF(trim(x), '') AS SMALLINT);
CREATE OR REPLACE MACRO num(x)  AS TRY_CAST(NULLIF(trim(x), '') AS DOUBLE);
CREATE OR REPLACE MACRO ent(x)  AS TRY_CAST(TRY_CAST(NULLIF(trim(x), '') AS DOUBLE) AS INTEGER);
CREATE OR REPLACE MACRO bol(x)  AS TRY_CAST(TRY_CAST(NULLIF(trim(x), '') AS DOUBLE) AS INTEGER) = 1;
CREATE OR REPLACE MACRO txt(x)  AS NULLIF(trim(x), '');

CREATE OR REPLACE TABLE stg_vuelos AS
SELECT
    TRY_CAST(FlightDate AS DATE)                       AS fecha_vuelo,
    ent(Year) AS anio_bts, ent(Month) AS mes_bts, ent(DayOfWeek) AS dia_semana_bts,
    txt(Reporting_Airline)                             AS aerolinea_codigo,
    ent(DOT_ID_Reporting_Airline)                      AS airline_id,
    txt(Tail_Number)                                   AS matricula,
    ent(Flight_Number_Reporting_Airline)               AS numero_vuelo,
    ent(OriginAirportID) AS origin_airport_id, txt(Origin) AS origen, txt(OriginCityName) AS origen_ciudad, txt(OriginState) AS origen_estado,
    ent(DestAirportID)   AS destination_airport_id, txt(Dest) AS destino, txt(DestCityName) AS destino_ciudad, txt(DestState) AS destino_estado,
    ent(OriginCityMarketID) AS origen_mercado_id, ent(DestCityMarketID) AS destino_mercado_id,
    hhmm(CRSDepTime) AS salida_prog_hhmm, hhmm(DepTime) AS salida_real_hhmm,
    hhmm(CRSArrTime) AS llegada_prog_hhmm, hhmm(ArrTime) AS llegada_real_hhmm,
    hhmm(WheelsOff)  AS despegue_hhmm,    hhmm(WheelsOn) AS aterrizaje_hhmm,
    ent(DepDelay) AS retraso_salida_min, ent(DepDelayMinutes) AS retraso_salida_pos_min, bol(DepDel15) AS salida_retrasada_15,
    ent(DepartureDelayGroups) AS grupo_retraso_salida, txt(DepTimeBlk) AS bloque_salida,
    ent(TaxiOut) AS taxi_salida_min, ent(TaxiIn) AS taxi_llegada_min,
    ent(ArrDelay) AS retraso_llegada_min, ent(ArrDelayMinutes) AS retraso_llegada_pos_min, bol(ArrDel15) AS llegada_retrasada_15,
    ent(ArrivalDelayGroups) AS grupo_retraso_llegada, txt(ArrTimeBlk) AS bloque_llegada,
    bol(Cancelled) AS cancelado, txt(CancellationCode) AS codigo_cancelacion, bol(Diverted) AS desviado,
    ent(DivAirportLandings) AS aterrizajes_desvio, bol(DivReachedDest) AS desvio_llego_destino,
    ent(DivArrDelay) AS retraso_llegada_desvio_min, txt(Div1Airport) AS aeropuerto_desvio,
    ent(CRSElapsedTime) AS duracion_prog_min, ent(ActualElapsedTime) AS duracion_real_min, ent(AirTime) AS tiempo_aire_min,
    ent(Flights) AS vuelos, num(Distance) AS distancia_millas, ent(DistanceGroup) AS grupo_distancia,
    ent(CarrierDelay) AS retraso_aerolinea_min, ent(WeatherDelay) AS retraso_clima_min, ent(NASDelay) AS retraso_nas_min,
    ent(SecurityDelay) AS retraso_seguridad_min, ent(LateAircraftDelay) AS retraso_avion_tardio_min,
    hhmm(FirstDepTime) AS primera_salida_puerta_hhmm, ent(TotalAddGTime) AS tiempo_extra_puerta_min, ent(LongestAddGTime) AS mayor_tiempo_extra_puerta_min,
    _archivo_origen, _fila_origen
FROM read_parquet('${RAW_GLOB}');
