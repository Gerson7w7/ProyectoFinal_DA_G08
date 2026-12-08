"""Configuración común del ETL (rol: Data Engineering – Extracción y ETL, Grupo 8)."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent          # carpeta ProyectoFinal
DATA = RAIZ / "data"
RAW, REF, CLIMA, CLEAN, MARTS = (DATA / d for d in ("raw", "ref", "clima", "clean", "marts"))
ZIP_DIR = RAW / "zip"
VUELOS_RAW = RAW / "vuelos"
SQL_DIR = Path(__file__).resolve().parent / "sql"
DOCS = RAIZ / "docs" / "etl"

# Periodo asignado al Grupo 8: 2016-2026. La BTS publica con rezago; el último mes disponible
# al 08/12/2026 era septiembre de 2026 (octubre devolvía 404).
ANIO_INI, ANIO_FIN = 2016, 2026
ULTIMO_MES_2026 = 9

BTS_ZIP = ("https://transtats.bts.gov/PREZIP/"
           "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{anio}_{mes}.zip")

# Columnas seleccionadas (categorías del enunciado). Se guardan como texto en RAW;
# el tipado se hace en la capa CLEAN para poder medir los valores no convertibles.
COLUMNAS = [
    # Time Period
    "Year", "Quarter", "Month", "DayofMonth", "DayOfWeek", "FlightDate",
    # Airline
    "Reporting_Airline", "DOT_ID_Reporting_Airline", "IATA_CODE_Reporting_Airline",
    "Tail_Number", "Flight_Number_Reporting_Airline",
    # Origin and Destination
    "OriginAirportID", "OriginAirportSeqID", "OriginCityMarketID", "Origin", "OriginCityName",
    "OriginState", "OriginStateName",
    "DestAirportID", "DestAirportSeqID", "DestCityMarketID", "Dest", "DestCityName",
    "DestState", "DestStateName",
    # Departure Performance
    "CRSDepTime", "DepTime", "DepDelay", "DepDelayMinutes", "DepDel15", "DepartureDelayGroups",
    "DepTimeBlk", "TaxiOut", "WheelsOff",
    # Arrival Performance
    "WheelsOn", "TaxiIn", "CRSArrTime", "ArrTime", "ArrDelay", "ArrDelayMinutes", "ArrDel15",
    "ArrivalDelayGroups", "ArrTimeBlk",
    # Cancellations and Diversions
    "Cancelled", "CancellationCode", "Diverted", "DivAirportLandings", "DivReachedDest",
    "DivArrDelay", "DivDistance", "Div1Airport",
    # Flight Summaries
    "CRSElapsedTime", "ActualElapsedTime", "AirTime", "Flights", "Distance", "DistanceGroup",
    # Cause of Delay
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
    # Gate Return Information at Origin Airport
    "FirstDepTime", "TotalAddGTime", "LongestAddGTime",
]


def meses():
    """Lista (anio, mes) del periodo asignado hasta el último mes publicado."""
    for a in range(ANIO_INI, ANIO_FIN + 1):
        for m in range(1, 13):
            if a == ANIO_FIN and m > ULTIMO_MES_2026:
                return
            yield a, m
