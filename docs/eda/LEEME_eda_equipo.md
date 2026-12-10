# Entrega del análisis exploratorio (EDA)

Análisis hecho sobre el dataset completo (69,560,947 vuelos, enero de 2016 a septiembre de 2026). El informe es `informe_EDA.md`. Cómo correr los notebooks está en `eda/README.md`.

## Qué hay y dónde
| Ruta | Contenido |
|---|---|
| `docs/eda/informe_EDA.md` | Informe del EDA para la sección *Data Understanding* del documento CRISP-DM |
| `eda/01_*.ipynb` a `eda/08_*.ipynb` | 8 notebooks ejecutados con sus salidas; el 06 tiene las comparaciones controladas y las pruebas estadísticas |
| `eda/figuras/` | 57 gráficas en PNG y `04_mapa_aeropuertos_interactivo.html` |
| `eda/resultados/` | 129 tablas en CSV, una por cada cifra o ranking que usa el informe |
| `eda/config.py` | Conexión, métricas y funciones comunes a todos los notebooks |

## Lo principal
La clase positiva de `retraso_15` es 19.32 % en todo el periodo, pero pasa de 18.24 % en el entrenamiento (2016-2023) a 22.81 % en la prueba (2025-2026).
Frente a 2016-2019, los meses de 2025-2026 tienen 4.21 puntos más de retrasos (IC 95 % de 3.07 a 5.35).

Ajustando por aerolínea, hora, mes y año, los aeropuertos con más retraso propio son EWR, ORD, LGA, DFW y SFO; EWR está entre los cinco peores en 8 de 10 años.
En aerolíneas, Delta y Endeavor son las más puntuales con o sin ajuste y JetBlue y Frontier las menos. Hawaiian pasa del segundo lugar bruto al 15 ajustado.
Allegiant no tiene lugar en el ranking ajustado porque solo el 55 % de sus vuelos tiene competidores en la misma celda.

La hora de salida es la variable previa con más señal y la sigue la ruta. El clima adverso del día suma 10.8 puntos de retraso aun dentro del mismo aeropuerto y mes,
con la limitación de que es el clima observado del día.

## Consideraciones sobre los datos
Estas son características de los datos identificadas en el análisis y la forma en que se manejaron. Ninguna cambia las conclusiones.

El aeropuerto 14027 (Palm Beach) aparece como PBI hasta julio de 2026 y como DJT desde agosto. Para no partirlo en dos se agrupa por `airport_id`; en los notebooks
lo hace `vista_codigo_actual()` de `config.py`.

`clima_adverso` no cuenta la niebla, pero `clima_origen_indice_adverso` sí. Unos 14.9 millones de vuelos tienen índice mayor que cero con `clima_adverso = false`, todos
por niebla. Las banderas de calor extremo, frío extremo y humo solo están en `data/clima/clima_diario.parquet` y se unen por aeropuerto y fecha.

En MYR, PBG, FCA, GRK, PVU y DVL falta el clima en más de la mitad de las salidas. Un clima nulo es dato faltante; no significa buen tiempo.

En 2020 el código de cancelación D (seguridad) concentra casi todas las cancelaciones de la pandemia, así que las causas de cancelación de ese año no se leen literalmente.

`regreso_a_puerta` viene en NULL cuando no aplica, en lugar de `false`. El dataset no trae `anio_iso`; para series por semana ISO se toma de `ref_fechas`. Hay 20 registros
de clima con ráfagas de más de 60 m/s y 2 días con temperatura mínima mayor que la máxima; son pocos y no se corrigieron.

## Notas para quien use estos resultados
Para porcentajes agregados (por aerolínea, aeropuerto o periodo) se suman vuelos a tiempo y vuelos con dato y luego se divide. Promediar porcentajes mensuales da otra cifra:
en Frontier la diferencia llega a 1.44 puntos.

Los archivos de `data/marts/` coinciden con el recálculo desde `vuelos_limpios`, salvo el histograma del retraso de llegada. Ese archivo calcula el intervalo con división
entera, que trunca hacia cero, y el intervalo 0 queda de −14 a 14 minutos (36.5 millones de vuelos, contra 11.8 millones con intervalos de 15). Para barras de 15 minutos
se puede usar `floor(retraso_llegada_min / 15.0) * 15`. De 15 minutos en adelante los intervalos coinciden. El mart mensual por aeropuerto agrupa por código, así que
el 14027 sale dos veces.

Para un modelo, las variables que solo se conocen después de la salida están marcadas en `eda/resultados/07_recomendacion_variables.csv`. La línea base de referencia
está en `06_linea_base_auc.csv` (AUC de 0.646 sin clima). Las columnas `clima_*` son el clima observado de todo el día, por lo que es útil comparar un modelo con y sin ellas.

Para comparar aeropuertos o aerolíneas, `06_aeropuertos_ajustados.csv` y `06_aerolineas_ajustadas.csv` traen la cifra bruta y la ajustada. La columna `comparable` de
aerolíneas marca las que tienen al menos 80 % de cobertura. El lugar que ocupa cada una año por año está en `06_aeropuertos_lugar_por_anio.csv` y
`06_aerolineas_lugar_por_anio.csv`. 2020 se marca como atípico y 2026 como parcial.
