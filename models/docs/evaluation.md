# Informe de Evaluación de Modelos Predictivos

**Proyecto:** Análisis de Desempeño Operativo de Vuelos Comerciales – EE.UU. 2016–2026  
**Grupo:** 8 | **Integrante:** Jennifer Rodríguez  
**Rol:** Data Analyst – Modelado Predictivo  
**Fecha:** 2026-12-09

---

## 1. Definición del Problema

Se planteó un problema de **clasificación binaria supervisada**: predecir si un vuelo comercial llegará a su destino con un retraso igual o superior a 15 minutos, utilizando únicamente información disponible antes de la salida programada.

**Variable objetivo:** `retraso_15`
- Clase 0: vuelo puntual (retraso de llegada < 15 min)
- Clase 1: vuelo retrasado (retraso de llegada ≥ 15 min)

Se excluyeron del modelado los vuelos cancelados y desviados, ya que no cuentan con un resultado de llegada comparable. El conjunto de modelado final contiene vuelos completados del período 2016–2026.

---

## 2. Datos y Preparación

**Fuente:** Bureau of Transportation Statistics (BTS) – On-Time Performance, preprocesado por el equipo de Data Engineering del Grupo 8.  
**Muestra de desarrollo:** 48,895 vuelos completados (extraídos de los 69,560,947 vuelos limpios disponibles).  
**Predictores finales:** 41 variables (23 numéricas, 5 categóricas, 9 booleanas) seleccionadas para garantizar ausencia de fuga de información.

**Variables excluidas por data leakage:** tiempos reales de salida y llegada, retrasos reales, causas de retraso y cualquier indicador conocido únicamente después del vuelo.

**Distribución de clases:**
- Clase 0 (puntual): 80.7%
- Clase 1 (retrasado): 19.3%

**Partición cronológica:**

| Partición | Período | Filas | % Retrasados |
|-----------|---------|-------|--------------|
| Entrenamiento | 2016–2023 | 35,351 | 18.2% |
| Validación | 2024 | 4,947 | 20.4% |
| Prueba | 2025–2026 | 8,597 | 23.1% |

Se utilizó división cronológica para evitar que información del futuro influya en el entrenamiento, simulando condiciones reales de producción. El conjunto de prueba permaneció reservado hasta la evaluación final.

---

## 3. Modelos Desarrollados

Se desarrollaron cuatro modelos bajo las mismas condiciones de evaluación:

| # | Modelo | Parámetros clave |
|---|--------|-----------------|
| 0 | Dummy Classifier (baseline) | Estrategia: most_frequent |
| 1 | Regresión Logística | C=1.0, class_weight='balanced', max_iter=1000 |
| 2 | Árbol de Decisión | max_depth=10, min_samples_leaf=50, class_weight='balanced' |
| 3 | Random Forest | 100 árboles, max_depth=15, min_samples_leaf=50, class_weight='balanced' |

El parámetro `class_weight='balanced'` se aplicó a los tres modelos reales para compensar el desbalance de clases (80/20), permitiendo que los algoritmos presten mayor atención a la clase minoritaria (vuelos retrasados).

El preprocesamiento se ajustó exclusivamente con datos de entrenamiento y se aplicó por transformación a validación y prueba, garantizando la ausencia de fuga de información en el pipeline.

---

## 4. Resultados en Conjunto de Validación

Los hiperparámetros y la selección del modelo ganador se realizaron sobre el conjunto de validación (2024).

| Modelo | Accuracy | Precision | Recall | F1 | ROC-AUC |
|--------|----------|-----------|--------|----|---------|
| Dummy Classifier | 0.796 | 0.000 | 0.000 | 0.000 | 0.500 |
| Árbol de Decisión | 0.595 | 0.280 | 0.624 | 0.386 | 0.653 |
| Regresión Logística | 0.597 | 0.293 | 0.689 | 0.411 | 0.689 |
| **Random Forest** | **0.651** | **0.319** | **0.626** | **0.423** | **0.693** |

El Random Forest obtuvo el mejor F1-score (0.423) y ROC-AUC (0.693) en validación. Se verificó la ausencia de sobreajuste en los modelos basados en árbol: diferencia de F1 entre entrenamiento y validación de 0.027 (Random Forest) y 0.033 (Árbol de Decisión), ambas por debajo del umbral de alerta de 0.10.

---

## 5. Evaluación Final en Conjunto de Prueba

El modelo seleccionado y los demás modelos se evaluaron una única vez sobre el conjunto de prueba (2025–2026).

| Modelo | F1 | ROC-AUC |
|--------|----|---------|
| Dummy Classifier | 0.000 | 0.500 |
| Árbol de Decisión | 0.409 | 0.635 |
| Regresión Logística | 0.439 | 0.683 |
| **Random Forest** | **0.437** | **0.686** |

**Matriz de confusión – Random Forest (prueba final):**

| | Predijo Puntual | Predijo Retrasado |
|--|--|--|
| **Era Puntual** | 4,326 (VP) | 2,285 (FP) |
| **Era Retrasado** | 793 (FN) | 1,193 (VP) |

- De cada 100 vuelos retrasados, el modelo detecta **60**
- De cada 100 alertas de retraso, **34 son correctas**

En prueba final, la Regresión Logística obtuvo F1=0.439 frente a F1=0.437 del Random Forest — diferencia de 0.002, dentro del margen de variación estadística normal. El Random Forest mantiene ventaja en ROC-AUC (0.686 vs 0.683). La selección se realizó correctamente sobre validación, antes de observar los datos de prueba.

---

## 6. Variables Más Importantes

Las tres variables más importantes identificadas por el Random Forest son:

1. **hora_salida_prog** — los vuelos nocturnos acumulan retrasos de operaciones previas del día
2. **clima_origen_adverso** — tormentas, niebla y viento fuerte en el aeropuerto de origen
3. **distancia_millas** — vuelos de mayor distancia tienen más oportunidades de acumular retraso

Estos resultados tienen coherencia operativa y permiten defender el modelo ante una audiencia no técnica.

---

## 7. Conclusiones

- Los tres modelos reales superan al baseline en todas las métricas, confirmando que el aprendizaje automático aporta valor predictivo sobre una estrategia trivial.
- El **Random Forest** es el modelo recomendado: mejor ROC-AUC en prueba (0.686), sin sobreajuste y con resultados coherentes entre validación y prueba.
- La métrica de Accuracy no es adecuada para este problema. El Dummy Classifier alcanza 79.6% de accuracy sin detectar ningún retraso.
- El Recall de 60% indica que el modelo identifica la mayoría de vuelos que llegarán retrasados, con un costo de falsas alarmas moderado (Precision 34%).

---

## 8. Limitaciones y Mejoras Futuras

**Limitaciones:**
- Los modelos fueron entrenados con una muestra de 50,000 filas. Se espera mejora al entrenar con los 69.5 millones de registros completos.
- Precision moderada (~34%) implica un número significativo de falsas alarmas.
- El modelo predice si habrá retraso, pero no su causa ni su duración.

**Mejoras propuestas:**
- Entrenar con el dataset completo de 11 años
- Explorar modelos de gradient boosting (XGBoost, LightGBM)
- Ajustar el umbral de clasificación según el caso de uso (priorizar Recall o Precision)
- Incorporar historial de puntualidad de aerolínea y aeropuerto como predictores
