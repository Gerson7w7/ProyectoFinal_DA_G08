"""
features.py
Definición centralizada de predictores, variable objetivo y partición cronológica.
Importar desde cualquier notebook: from features import NUM_FEATURES, CAT_FEATURES, ...
"""

# Variable objetivo
TARGET = 'retraso_15'

# Predictores numéricos continuos
NUM_FEATURES = [
    'anio', 'trimestre', 'mes', 'semana_iso', 'dia_semana',
    'airline_id', 'origin_airport_id', 'destination_airport_id',
    'distancia_millas', 'hora_salida_prog', 'duracion_prog_min',
    'clima_origen_precip_mm', 'clima_origen_nieve_mm',
    'clima_origen_temp_max_c', 'clima_origen_temp_min_c',
    'clima_origen_racha_max_ms', 'clima_origen_indice_adverso',
    'clima_destino_precip_mm', 'clima_destino_nieve_mm',
    'clima_destino_temp_max_c', 'clima_destino_temp_min_c',
    'clima_destino_racha_max_ms', 'clima_destino_indice_adverso',
]

# Predictores categóricos (texto con pocas categorías)
CAT_FEATURES = [
    'temporada', 'franja_horaria', 'grupo_distancia',
    'bloque_salida', 'bloque_llegada',
]

# Predictores booleanos (True/False → se convierten a 0/1)
BOOL_FEATURES = [
    'fin_de_semana', 'dia_festivo', 'ventana_festiva',
    'clima_origen_tormenta', 'clima_origen_niebla', 'clima_origen_adverso',
    'clima_destino_tormenta', 'clima_destino_niebla', 'clima_destino_adverso',
]

ALL_FEATURES = NUM_FEATURES + CAT_FEATURES + BOOL_FEATURES

# Partición cronológica
TRAIN_YEARS_MAX = 2023   # entrenamiento: anio <= 2023
VAL_YEAR       = 2024   # validación:    anio == 2024
TEST_YEARS_MIN = 2025   # prueba:        anio >= 2025


def preparar_df(df):
    """
    Filtra vuelos cancelados/desviados y convierte booleanos y target a int.
    Recibe el DataFrame crudo y devuelve el DataFrame listo para modelado.
    """
    df = df[~df['cancelado'] & ~df['desviado']].copy()
    for col in BOOL_FEATURES:
        if col in df.columns:
            df[col] = df[col].fillna(False).astype(int)
    if TARGET in df.columns:
        df[TARGET] = df[TARGET].fillna(False).astype(int)
    return df


def split_cronologico(df):
    """
    Divide el DataFrame en train, val y test por año.
    Devuelve (X_train, y_train, X_val, y_val, X_test, y_test).
    """
    train = df[df['anio'] <= TRAIN_YEARS_MAX]
    val   = df[df['anio'] == VAL_YEAR]
    test  = df[df['anio'] >= TEST_YEARS_MIN]

    X_train, y_train = train[ALL_FEATURES], train[TARGET]
    X_val,   y_val   = val[ALL_FEATURES],   val[TARGET]
    X_test,  y_test  = test[ALL_FEATURES],  test[TARGET]

    return X_train, y_train, X_val, y_val, X_test, y_test
