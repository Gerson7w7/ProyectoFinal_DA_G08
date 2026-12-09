# Modelado Predictivo – Grupo 8

**Proyecto:** Análisis de Desempeño Operativo de Vuelos Comerciales – EE.UU. 2016–2026  
**Integrante:** Jennifer Rodríguez  
**Rol:** Data Analyst – Modelado Predictivo (Objetivo 4)

---

## Descripción

Desarrollo de modelos de clasificación binaria para predecir si un vuelo comercial llegará con un retraso igual o superior a 15 minutos, usando únicamente información disponible antes de la salida programada.

**Variable objetivo:** `retraso_15` (1 = retraso ≥ 15 min, 0 = puntual)  
**Datos:** BTS On-Time Performance 2016–2026 (~69.5M vuelos, preprocesados por Data Engineering)

---

## Requisitos

```
pip install jupyter pandas numpy scikit-learn matplotlib seaborn pyarrow joblib
```

---

## Estructura

```
models/
├── notebooks/
│   ├── 01_data_understanding.ipynb    # Exploración de datos y variable objetivo
│   ├── 02_feature_engineering.ipynb   # Selección de predictores y pipeline
│   ├── 03_baseline.ipynb              # Dummy Classifier (referencia mínima)
│   ├── 04_logistic_regression.ipynb   # Modelo 1: Regresión Logística
│   ├── 05_decision_tree.ipynb         # Modelo 2: Árbol de Decisión
│   ├── 06_random_forest.ipynb         # Modelo 3: Random Forest
│   └── 07_model_evaluation.ipynb      # Evaluación final en conjunto de prueba
├── src/
│   ├── data_loader.py                 # Carga de datos (muestra o dataset completo)
│   ├── features.py                    # Definición de predictores y partición cronológica
│   ├── preprocessing.py               # Pipeline de preprocesamiento scikit-learn
│   ├── train.py                       # Funciones de entrenamiento por modelo
│   └── evaluate.py                    # Métricas, matrices de confusión, comparación
├── results/
│   ├── metrics/                       # Modelos guardados (.joblib) y métricas (.csv)
│   └── figures/                       # Gráficas generadas (matrices, ROC, importancias)
├── docs/
│   └── evaluation.md                  # Informe de evaluación (máximo 3 páginas)
└── README.md
```

---

## Cómo ejecutar

### 1. Abrir Jupyter

```powershell
jupyter notebook
```

### 2. Ejecutar los notebooks en orden

Abrir cada notebook y ejecutar todas las celdas con **Shift + Enter** de arriba hacia abajo.

| Orden | Notebook | Prerequisito |
|-------|----------|-------------|
| 1 | `01_data_understanding.ipynb` | Ninguno |
| 2 | `02_feature_engineering.ipynb` | Notebook 01 |
| 3 | `03_baseline.ipynb` | Notebook 02 |
| 4 | `04_logistic_regression.ipynb` | Notebook 02 |
| 5 | `05_decision_tree.ipynb` | Notebook 02 |
| 6 | `06_random_forest.ipynb` | Notebook 02 |
| 7 | `07_model_evaluation.ipynb` | Notebooks 03–06 |

> El notebook 02 genera `preprocessor.joblib` y `feature_config.joblib` que usan los notebooks 03–07.  
> El notebook 07 usa los modelos guardados por los notebooks 03–06.

### 3. Cambiar entre muestra y dataset completo

En la celda de carga de datos de cada notebook:

```python
# Desarrollo rápido (50,000 filas, segundos)
df_raw = cargar_datos('muestra')

# Dataset completo (11 años, ~69.5M filas, varios minutos, requiere 8+ GB RAM libre)
df_raw = cargar_datos('completo')
```

---

## Resultados (muestra de 50,000 filas)

Evaluación final en conjunto de prueba (2025–2026):

| Modelo | F1 | ROC-AUC |
|--------|----|---------|
| Dummy Classifier (baseline) | 0.000 | 0.500 |
| Árbol de Decisión | 0.409 | 0.635 |
| Regresión Logística | 0.439 | 0.683 |
| **Random Forest** (seleccionado) | **0.437** | **0.686** |

**Modelo seleccionado:** Random Forest  
El modelo detecta el 60% de los vuelos que llegarán retrasados.

---

## Decisiones metodológicas clave

- **Split cronológico** (no aleatorio): train 2016–2023 / val 2024 / test 2025–2026
- **Sin data leakage**: solo se usan variables disponibles antes de la salida programada
- **class_weight='balanced'**: compensa el desbalance de clases (80% puntuales / 20% retrasados)
- **Métrica principal:** F1-score (el accuracy solo es engañoso con clases desbalanceadas)
- **Pipeline ajustado solo con train**: el preprocesamiento no ve datos de validación ni prueba

---

## Archivos generados

Después de ejecutar todos los notebooks, `results/` contiene:

```
results/
├── metrics/
│   ├── preprocessor.joblib
│   ├── feature_config.joblib
│   ├── modelo_dummy.joblib
│   ├── modelo_lr.joblib
│   ├── modelo_dt.joblib
│   ├── modelo_rf.joblib
│   ├── registro_experimentos.joblib
│   └── resultados_finales_prueba.csv
└── figures/
    ├── 01_vuelos_por_anio.png
    ├── 01_balance_clases.png
    ├── cm_dummy_classifier_val.png
    ├── cm_regresion_logistica_val.png
    ├── lr_coeficientes.png
    ├── cm_arbol_de_decision_val.png
    ├── dt_importancias.png
    ├── cm_random_forest_val.png
    ├── rf_importancias.png
    ├── comparacion_f1.png
    ├── curvas_roc.png
    └── cm_rf_prueba_final.png
```
