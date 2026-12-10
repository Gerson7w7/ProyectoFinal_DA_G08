"""
train.py
Funciones para entrenar cada uno de los modelos predictivos del proyecto.
Todos los modelos reciben X ya preprocesado (numpy array) y y (pandas Series).
"""

import time
import joblib
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier


def entrenar_dummy(X_train, y_train):
    modelo = DummyClassifier(strategy='most_frequent', random_state=42)
    inicio = time.time()
    modelo.fit(X_train, y_train)
    print(f"Dummy Classifier entrenado en {time.time()-inicio:.1f}s")
    return modelo


def entrenar_regresion_logistica(X_train, y_train):
    modelo = LogisticRegression(
        C=1.0,
        class_weight='balanced',
        max_iter=1000,
        random_state=42,
        solver='lbfgs',
    )
    inicio = time.time()
    modelo.fit(X_train, y_train)
    print(f"Regresión Logística entrenada en {time.time()-inicio:.1f}s "
          f"({modelo.n_iter_[0]} iteraciones)")
    return modelo


def entrenar_arbol(X_train, y_train):
    modelo = DecisionTreeClassifier(
        max_depth=10,
        min_samples_leaf=50,
        class_weight='balanced',
        random_state=42,
    )
    inicio = time.time()
    modelo.fit(X_train, y_train)
    print(f"Árbol de Decisión entrenado en {time.time()-inicio:.1f}s "
          f"(profundidad {modelo.get_depth()}, {modelo.get_n_leaves()} hojas)")
    return modelo


def entrenar_random_forest(X_train, y_train, n_estimators=100):
    modelo = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=15,
        min_samples_leaf=50,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1,
    )
    inicio = time.time()
    modelo.fit(X_train, y_train)
    print(f"Random Forest entrenado en {time.time()-inicio:.1f}s "
          f"({n_estimators} árboles)")
    return modelo


def guardar_modelo(modelo, ruta):
    joblib.dump(modelo, ruta)
    print(f"Modelo guardado en: {ruta}")


def cargar_modelo(ruta):
    return joblib.load(ruta)
