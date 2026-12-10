"""
evaluate.py
Funciones de evaluación y comparación de modelos predictivos.
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, average_precision_score,
    confusion_matrix, ConfusionMatrixDisplay,
)


def calcular_metricas(nombre, modelo, X, y):
    """
    Calcula todas las métricas de evaluación para un modelo.
    Devuelve un diccionario con los resultados.
    """
    y_pred = modelo.predict(X)
    try:
        y_prob = modelo.predict_proba(X)[:, 1]
        roc_auc = roc_auc_score(y, y_prob)
        pr_auc  = average_precision_score(y, y_prob)
    except Exception:
        roc_auc = None
        pr_auc  = None

    return {
        'modelo':    nombre,
        'accuracy':  accuracy_score(y, y_pred),
        'precision': precision_score(y, y_pred, zero_division=0),
        'recall':    recall_score(y, y_pred, zero_division=0),
        'f1':        f1_score(y, y_pred, zero_division=0),
        'roc_auc':   roc_auc,
        'pr_auc':    pr_auc,
    }


def imprimir_metricas(metricas):
    """Imprime las métricas en formato legible."""
    print(f"\n=== {metricas['modelo']} ===")
    for k, v in metricas.items():
        if k != 'modelo':
            print(f"  {k:10}: {v:.4f}" if v is not None else f"  {k:10}: N/A")


def graficar_confusion(nombre, modelo, X, y, carpeta_figuras):
    """Genera y guarda la matriz de confusión."""
    y_pred = modelo.predict(X)
    cm = confusion_matrix(y, y_pred)
    fig, ax = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(cm, display_labels=['Puntual', 'Retrasado']).plot(
        ax=ax, colorbar=False
    )
    ax.set_title(f'Matriz de confusión – {nombre}')
    plt.tight_layout()
    nombre_arch = (nombre.lower()
                   .replace(' ', '_').replace('(', '').replace(')', '')
                   .replace('-', '_').replace('á','a').replace('ó','o')
                   .replace('é','e').replace('ó','o').replace('ú','u'))
    ruta = os.path.join(carpeta_figuras, f'cm_{nombre_arch}.png')
    plt.savefig(ruta, dpi=100)
    plt.show()
    return cm


def evaluar_modelo(nombre, modelo, X, y, carpeta_figuras):
    """Calcula métricas, imprime resultados y genera la matriz de confusión."""
    metricas = calcular_metricas(nombre, modelo, X, y)
    imprimir_metricas(metricas)
    graficar_confusion(nombre, modelo, X, y, carpeta_figuras)
    return metricas


def tabla_comparativa(lista_metricas):
    """Genera un DataFrame comparativo de todos los modelos."""
    cols = ['modelo', 'accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'pr_auc']
    return pd.DataFrame(lista_metricas)[cols]


def graficar_comparacion_f1(lista_metricas, carpeta_figuras):
    """Gráfica de barras horizontales con el F1 de cada modelo."""
    tabla = tabla_comparativa(lista_metricas)
    colores = ['gray', 'steelblue', 'orange', 'green'][:len(tabla)]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(tabla['modelo'], tabla['f1'], color=colores)
    ax.set_xlabel('F1-score')
    ax.set_title('Comparación de modelos – F1-score')
    ax.axvline(0, color='black', linewidth=0.8)
    plt.tight_layout()
    ruta = os.path.join(carpeta_figuras, 'comparacion_f1.png')
    plt.savefig(ruta, dpi=100)
    plt.show()
