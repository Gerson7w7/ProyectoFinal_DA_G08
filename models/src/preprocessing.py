"""
preprocessing.py
Construye y ajusta el pipeline de preprocesamiento para los modelos predictivos.
El pipeline se ajusta SOLO con datos de entrenamiento para evitar data leakage.
"""

import joblib
import os
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer

from features import NUM_FEATURES, CAT_FEATURES, BOOL_FEATURES


def construir_preprocessor():
    """
    Construye el ColumnTransformer con pipelines por tipo de columna.

    - Numéricas:   imputa con mediana → escala (media 0, desv 1)
    - Categóricas: imputa con moda   → OneHotEncoding
    - Booleanas:   imputa con 0      → pasa directo (ya son 0/1)
    """
    num_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler',  StandardScaler()),
    ])
    cat_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('encoder', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
    ])
    bool_pipeline = Pipeline([
        ('imputer', SimpleImputer(strategy='constant', fill_value=0)),
    ])
    return ColumnTransformer([
        ('num',  num_pipeline,  NUM_FEATURES),
        ('cat',  cat_pipeline,  CAT_FEATURES),
        ('bool', bool_pipeline, BOOL_FEATURES),
    ])


def ajustar_y_guardar(X_train, ruta_salida):
    """
    Ajusta el preprocesador con X_train y lo guarda en disco.
    Devuelve el preprocesador ajustado.
    """
    preprocessor = construir_preprocessor()
    preprocessor.fit(X_train)
    joblib.dump(preprocessor, ruta_salida)
    print(f"Preprocesador guardado en: {ruta_salida}")
    return preprocessor


def cargar_preprocessor(ruta):
    """Carga un preprocesador previamente ajustado desde disco."""
    return joblib.load(ruta)
