"""
data_loader.py
Carga los datos de vuelos para modelado predictivo.

Uso en notebooks:
    import sys; sys.path.insert(0, r'..\\src')
    from data_loader import cargar_datos

    df_raw = cargar_datos()           # muestra 50k (desarrollo rápido)
    df_raw = cargar_datos('completo') # 11 años completos (~69.5M filas)
"""

import os
import glob
import pandas as pd
import pyarrow.parquet as pq

BASE = r"C:\Users\JenniferRodríguez\Meastria\analisis de datos"

MUESTRA_CSV = os.path.join(
    BASE, "ProyectoFinal_DA_G08", "data", "clean", "muestra",
    "vuelos_limpios_muestra_50k.csv"
)

# Columnas mínimas necesarias para modelado
# (predictores + filtros + target — evita cargar las 110 columnas completas)
COLUMNAS_MODELO = [
    # Tiempo
    'anio', 'trimestre', 'mes', 'semana_iso', 'dia_semana',
    # Calendario
    'fin_de_semana', 'temporada', 'dia_festivo', 'ventana_festiva',
    # Aerolínea y aeropuertos
    'airline_id', 'origin_airport_id', 'destination_airport_id',
    # Ruta y distancia
    'distancia_millas', 'grupo_distancia',
    # Horario programado
    'hora_salida_prog', 'franja_horaria', 'bloque_salida', 'bloque_llegada',
    'duracion_prog_min',
    # Clima origen
    'clima_origen_precip_mm', 'clima_origen_nieve_mm',
    'clima_origen_temp_max_c', 'clima_origen_temp_min_c',
    'clima_origen_racha_max_ms', 'clima_origen_tormenta',
    'clima_origen_niebla', 'clima_origen_adverso', 'clima_origen_indice_adverso',
    # Clima destino
    'clima_destino_precip_mm', 'clima_destino_nieve_mm',
    'clima_destino_temp_max_c', 'clima_destino_temp_min_c',
    'clima_destino_racha_max_ms', 'clima_destino_tormenta',
    'clima_destino_niebla', 'clima_destino_adverso', 'clima_destino_indice_adverso',
    # Filtros (no son predictores)
    'cancelado', 'desviado',
    # Variable objetivo
    'retraso_15',
]


def _encontrar_parquets():
    """Encuentra todos los archivos parquet particionados por año."""
    patron = os.path.join(BASE, "vuelos_limpios*", "vuelos_limpios", "anio=*", "*.parquet")
    archivos = sorted(glob.glob(patron))
    if not archivos:
        raise FileNotFoundError(
            f"No se encontraron archivos parquet en:\n{patron}\n"
            "Verifica que los zips estén extraídos en la carpeta correcta."
        )
    return archivos


def cargar_datos(modo='muestra'):
    """
    Carga datos de vuelos para modelado.

    Parameters
    ----------
    modo : str
        'muestra'   → CSV de 50,000 filas (desarrollo rápido, segundos)
        'completo'  → 11 años completos en parquet (~69.5M filas, varios minutos)

    Returns
    -------
    pd.DataFrame con las columnas necesarias para modelado.
    """
    if modo == 'muestra':
        print("Cargando muestra de 50,000 filas...")
        df = pd.read_csv(MUESTRA_CSV)
        print(f"Listo: {len(df):,} filas, {df.shape[1]} columnas.")
        return df

    elif modo == 'completo':
        archivos = _encontrar_parquets()
        anios = sorted(set(
            f.split("anio=")[1].split(os.sep)[0] for f in archivos
        ))
        print(f"Encontrados {len(archivos)} archivos parquet ({len(anios)} años: {anios[0]}–{anios[-1]})")
        print("Cargando columnas seleccionadas... (puede tardar 2-5 minutos)")

        partes = []
        for archivo in archivos:
            anio = archivo.split("anio=")[1].split(os.sep)[0]
            tabla = pq.read_table(archivo, columns=COLUMNAS_MODELO)
            parte = tabla.to_pandas()
            parte['anio'] = int(anio)   # garantizar que el año esté disponible
            partes.append(parte)
            print(f"  {anio}: {len(parte):,} filas cargadas")

        df = pd.concat(partes, ignore_index=True)
        print(f"\nListo: {len(df):,} filas totales, {df.shape[1]} columnas.")
        print(f"Memoria aproximada: {df.memory_usage(deep=True).sum() / 1e9:.1f} GB")
        return df

    else:
        raise ValueError(f"modo debe ser 'muestra' o 'completo', recibido: '{modo}'")
