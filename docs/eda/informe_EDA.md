---
title: "Análisis exploratorio de datos: retrasos de vuelos domésticos en Estados Unidos, 2016-2026"
lang: es-GT
---

# 1. Alcance y métodos

El análisis corresponde a la exploración de los datos y a la verificación de su calidad dentro de la fase de comprensión de los datos de CRISP-DM. Responde cuatro
preguntas de negocio: qué aeropuertos tienen mayor incidencia de retrasos (O1), cómo se desempeñan las aerolíneas en puntualidad (O2), qué patrones temporales y
estacionales presentan los retrasos (O3) y qué variables pueden alimentar un modelo predictivo de `retraso_15` (O4).

Un vuelo se considera retrasado cuando llega 15 minutos o más después de la hora programada (`retraso_15`), criterio que coincide con el de la BTS. El porcentaje de
retrasos se calcula sobre los vuelos con dato de llegada, sin cancelados ni desviados, y el de cancelaciones sobre los vuelos programados. Las categorías de severidad
acordadas por el grupo son a tiempo (menos de 15 minutos), leve (15 a 44), moderado (45 a 119), severo (120 o más), cancelado y desviado. El año 2020 se excluye de las
comparaciones entre aeropuertos, aerolíneas y periodos del año porque la pandemia redujo el tráfico a la mitad y dejó tasas de retraso atípicamente bajas. Como 2026
termina en septiembre, se compara contra el mismo periodo de los demás años.

Con 64 millones de vuelos con dato, una diferencia de décimas resulta significativa si la prueba toma al vuelo como unidad, y los vuelos de un mismo día no son
independientes porque comparten clima y congestión. Por esta razón las pruebas de hipótesis usan el día o el mes como unidad y se acompañan del tamaño del efecto, con
la d de Cohen para diferencias de medias y épsilon cuadrado para la proporción de varianza explicada. Las proporciones se reportan con intervalos de Wilson al 95 %.
La asociación entre variables categóricas se mide con la V de Cramér con la corrección de sesgo de Bergsma, y los valores atípicos se identifican con el criterio del
rango intercuartílico.

Para separar el efecto propio de un aeropuerto o de una aerolínea del efecto de su composición se empleó estandarización indirecta. A cada vuelo
se le asigna la tasa de retraso de su celda (por ejemplo, aerolínea × hora × mes × año) calculada únicamente con los vuelos de las demás unidades, y se compara el
número de retrasos observado con el esperado. Si la tasa de la celda incluyera a la propia unidad, una aerolínea dominante en sus celdas, como Delta en Atlanta, se
compararía consigo misma. La razón observado/esperado se multiplica por la tasa nacional sin 2020 (19.97 %) para expresarla como porcentaje ajustado. Una unidad entra
al ranking ajustado cuando al menos el 80 % de sus vuelos tiene competidores en la misma celda.

# 2. Descripción de los datos

## 2.1 Volumen y estructura

La tabla analizada contiene 69,560,947 vuelos programados, con el clima diario de origen y destino ya unido a cada registro. La Tabla 1 resume sus dimensiones.

| Indicador | Valor |
|---|---|
| Vuelos programados | 69,560,947 |
| Periodo | 1 de enero de 2016 a 30 de septiembre de 2026 (129 meses) |
| Aerolíneas | 19 |
| Aeropuertos de origen y de destino | 396 y 394 |
| Rutas distintas | 9,434 |
| Vuelos con `retraso_15` | 68,027,646 (puntualidad de 80.68 %) |
| Cancelados y desviados | 1.96 % y 0.25 % |

: Tabla 1. Dimensiones del conjunto analizado.

## 2.2 Representatividad por periodo y segmento

El volumen varía a lo largo del periodo (Figura 1). Entre 2017 y 2018 los vuelos anuales pasan de 5.7 a 7.2 millones porque seis aerolíneas regionales (YX, MQ, OH,
9E, G4 y YV) comienzan a reportar a la BTS. La participación de las regionales sube de 19.5 % de los vuelos en 2016 a 32.3 % en 2018 y se ubica en 25.5 % en 2026 (Figura B4).
Otras aerolíneas dejan de aparecer en la serie (Figura B5). Virgin America en marzo de 2018, ExpressJet en septiembre de 2020, Endeavor en diciembre de 2024, Hawaiian en diciembre
de 2025 y Spirit en mayo de 2026. En 2020 el total desciende a 4.7 millones. Los meses de 2026 están entre −0.7 % y +2.4 % del mismo mes de 2025, por lo que el año
parcial no presenta huecos de captura.

Para comprobar si el cambio de composición altera la tendencia, el porcentaje anual de retrasos se recalculó solo con las ocho aerolíneas que reportan todos los meses
(AA, AS, B6, DL, F9, OO, UA y WN), que representan entre 71 % y 89 % de los vuelos según el año. Las dos series difieren como máximo en 0.67 puntos, en 2021
(Figura 2). La entrada de las regionales, por tanto, no explica el aumento de los retrasos.

El tráfico se concentra en pocos aeropuertos. Los 10 de mayor volumen reúnen un tercio de las salidas, los 50 primeros el 79 % y los 100 primeros el 91 % (Figura B6). Los 98
aeropuertos clasificados como grandes en OurAirports concentran el 90.7 % de los vuelos. En los aeropuertos pequeños una temporada con muchos retrasos altera el
porcentaje de forma notable, y por esa razón los rankings se limitan a los 95 aeropuertos con al menos 100,000 salidas fuera de 2020.

# 3. Calidad de los datos

## 3.1 Valores faltantes

De las 110 columnas, 53 no tienen nulos. Los nulos de mayor volumen son estructurales y no se imputaron. Las cinco causas de retraso solo se registran cuando el vuelo
llega con 15 minutos o más (81.1 % de nulos), y únicamente 7 de los 13.1 millones de vuelos retrasados carecen de ellas. El código de cancelación existe solo en los
cancelados (98.0 % de nulos), los datos de desvío solo en los desviados (99.7 %) y los tiempos reales faltan en cancelados y desviados (alrededor de 2 %). Los faltantes
por cobertura son menores y afectan a la matrícula (0.47 %), clima de origen (0.33 %, concentrado en pocos aeropuertos, sección 3.4), ráfaga (1.2 %) y nieve (21.4 %, porque muchas
estaciones no la miden). La columna `regreso_a_puerta` viene vacía en lugar de `false` en 69.1 millones de vuelos; no se emplea porque se conoce después de la salida. La Figura 3 agrupa las
57 columnas con algún nulo según su tipo, y la Figura B1 las detalla una por una.

La proporción de registros con dato es estable entre años (Figura B2). La matrícula desciende a 96.7 % en 2020, la nieve sube de 75-79 % a 83-84 % a partir de 2024 y la ráfaga baja de
99.3 % a 97.0 % en 2026.

## 3.2 Valores atípicos e inválidos

El retraso de llegada tiene una asimetría positiva marcada (Figura 4 y Tabla 2). La mediana es de −6 minutos, la media de 5.3 y el máximo de 4,405. Con el criterio del rango
intercuartílico, el 9.3 % de los vuelos resulta atípico, pero se trata de retrasos efectivamente ocurridos: 1.76 millones de vuelos con 2 horas o más y 3,409 con más de
24 horas. Por ello se conservaron. En una regresión sobre minutos convendría transformarlos o recortarlos en el percentil 99 (197 minutos). Los atípicos de distancia y
duración corresponden a vuelos largos hacia Hawái, Alaska o entre costas (Figura B3).

| Variable | Mediana | Q1 – Q3 | p99 | Máximo | % atípicos (IQR) |
|---|---|---|---|---|---|
| Retraso de llegada (min) | −6 | −15 – 8 | 197 | 4,405 | 9.27 |
| Retraso de salida (min) | −2 | −6 – 7 | 198 | 4,413 | 13.43 |
| Rodaje de salida (min) | 15 | 11 – 20 | 54 | 1,274 | 5.30 |
| Duración programada (min) | 127 | 90 – 175 | 375 | 1,510 | 5.15 |
| Distancia (millas) | 669 | 390 – 1,065 | 2,607 | 5,812 | 5.85 |

: Tabla 2. Distribución de las principales variables operativas (todas las filas).

Los diagramas de caja de la Figura 5 se dibujan con una muestra aleatoria de 1 % y con el eje limitado entre los percentiles 1 y 99, de modo que los valores
atípicos que cuantifica la Tabla 2 quedan fuera del dibujo.

Hay 44,985 vuelos (0.065 %) con alguna bandera de calidad `f_*`. La mayoría son cancelados con hora de salida registrada (37,956), retrasos extremos (3,559) y llegadas
programadas que no coinciden con la reconstrucción a partir de la salida y la duración (2,830). En el clima se encontraron 20 registros diarios de estación con ráfagas
superiores a 60 m/s (hasta 160.9 m/s), físicamente inverosímiles, y 2 días con temperatura mínima mayor que la máxima. Por su número no alteran ningún resultado y se
conservaron sin modificar.

## 3.3 Duplicados, registros sin correspondencia y consistencia

No hay vuelos repetidos por `flight_id` ni por la clave natural formada por fecha, aerolínea, número de vuelo, origen, destino y hora programada. Se encontraron 33 casos
en los que una misma matrícula figura saliendo en el mismo minuto desde aeropuertos distintos, situación físicamente imposible que se atribuye a errores en la matrícula
reportada (sobre todo de G4, AS y DL). Afectan a 66 vuelos y no tienen efecto en los resultados.

Las diez columnas de código (aerolínea, aeropuertos, fecha, bloques horarios, grupos de distancia y de retraso y causa de cancelación) encuentran su valor en las tablas de
referencia, y los atributos derivados, como el día de la semana, la zona horaria o el grupo de distancia, coinciden con ellas. La única inconsistencia es el aeropuerto
de Palm Beach (identificador 14027), recodificado por la BTS de PBI a DJT en agosto de 2026. La tabla de referencia registra DJT, mientras que 270,242 salidas anteriores
conservan PBI; al agrupar por código, el aeropuerto queda dividido en dos. En todo el análisis se agrupó por `airport_id` y se usó el código vigente.

## 3.4 Cobertura al cruzar fuentes

Aerolínea, fecha, coordenadas y zona horaria cruzan en el 100 % de los vuelos. El clima cruza en el 99.67 % de los orígenes y en el 99.35 % de los vuelos con origen y
destino simultáneamente, y en el 99.4 % de los vuelos la estación meteorológica está a menos de 10 km del aeropuerto. Los 227,241 vuelos sin clima de origen no se
reparten al azar, ya que diez aeropuertos concentran el 87 %. Myrtle Beach (MYR) y Plattsburgh (PBG) no tienen clima en el 82 % de sus salidas, seguidos de Kalispell
(FCA, 69 %), College Station (GRK, 57 %) y Provo (PVU, 54 %), y Devils Lake (DVL) no tiene estación asignada (Figura B7). En el análisis de clima estos vuelos se excluyen en lugar
de contarse como días de buen tiempo. En un modelo, el faltante puede conservarse como categoría propia con una variable indicadora.

## 3.5 Cambios de definición en el tiempo

El esquema se mantiene durante los once años, pero el uso de algunos campos cambia. En marzo, abril y mayo de 2020 el código de cancelación D ("seguridad") concentra
entre 88 % y 96 % de las cancelaciones mensuales y suma 237,189 de las 281,034 del año, sin que el catálogo haya cambiado (Figuras 6 y B8). Así quedaron registradas las cancelaciones
por la pandemia, y por eso las causas de cancelación de 2020 se analizan por separado. Además, la tabla incluye `semana_iso` pero no el año ISO correspondiente, y
297,729 vuelos de inicios de enero o finales de diciembre pertenecen a la semana ISO del año vecino; para la serie semanal se tomó el año ISO de la tabla de fechas.

Las dos variables de clima adverso no siguen el mismo criterio. `indice_clima_adverso` cuenta la niebla como una condición, mientras que `clima_adverso` la omite. Como
resultado, 14.9 millones de vuelos (21.5 % de los que tienen clima) tienen un índice mayor que cero con `clima_adverso = false`, y en todos ellos la única condición es
niebla. Estos vuelos se retrasan en un 19.1 %, por encima del 16.4 % de los días sin ninguna condición (Figura B9). Las banderas de calor extremo, frío extremo y humo solo están en
el archivo de clima diario. En la sección 8 se usan el índice y las variables continuas, y el frío extremo se une aparte.

# 4. Distribución general del retraso

Del total de vuelos programados (Figura 7), el 78.9 % llega a tiempo, el 10.3 % con retraso leve, el 6.1 % moderado y el 2.5 % severo; el 2.0 % se cancela y el 0.25 % se desvía.
Entre los retrasados, el 54.6 % son leves y el 13.4 % severos, con un retraso medio de 229 minutos en estos últimos. Aunque el retraso típico ronda la media hora, los
minutos perdidos se concentran en pocos vuelos con demoras largas. Por esta razón, en los objetivos 1 y 2 se reportan también la severidad y los minutos de retraso por
vuelo operado, en los que una llegada adelantada cuenta como cero. Según los grupos de retraso de la BTS (Figura B10), el 24.4 % de los vuelos llega con más de
15 minutos de adelanto y el 1.2 % con 180 minutos o más de retraso.

En promedio, el vuelo real dura 5.5 minutos menos que lo programado y el 72.6 % de los vuelos tarda menos de lo previsto. Las aerolíneas incluyen holgura en sus
horarios, y en consecuencia el retraso medio de llegada es siempre menor que el de salida. La duración programada media sube de 141 minutos en 2018 a 151 en 2026, pero
la holgura (duración programada menos real) se mantiene entre 4.7 y 6.2 minutos fuera de 2020. En el mismo lapso, el retraso medio de salida pasa de 8.9 minutos en 2016
a 13.6 en 2025 (Figura B11).

# 5. Aeropuertos con mayor incidencia de retrasos

## 5.1 Ranking bruto

En bruto y sin 2020, los aeropuertos con mayor porcentaje de salidas que llegan con 15 minutos o más de retraso son Fort Lauderdale (24.8 %), Miami (24.5 %),
Dallas/Fort Worth (24.2 %), Newark (24.1 %) y Chicago O'Hare (23.8 %). Los porcentajes más bajos corresponden a Hawái y Alaska, con Kona (12.8 %), Lihue (13.2 %), Honolulu
(13.9 %) y Anchorage (14.1 %). En el mapa (Figura 8) destacan Florida, el área de Nueva York y los grandes centros de conexión del centro del país, mientras que el
oeste queda en general por debajo del promedio. El orden se mantiene de un año al siguiente, con correlaciones de Spearman entre rankings anuales de 0.71 a 0.86 fuera
de 2019-2022. Dallas/Fort Worth figura entre los 15 peores en los diez años analizados, y Fort Lauderdale, Newark y Miami en nueve de diez. El ranking bruto completo, con los 15 aeropuertos de
mayor y de menor porcentaje, está en la Figura B12.

## 5.2 Ranking ajustado por composición

El porcentaje bruto combina las condiciones del aeropuerto (pistas, congestión, clima) con las aerolíneas que lo operan y sus horarios. Un aeropuerto con muchas
aerolíneas impuntuales o con muchas salidas vespertinas aparece peor aunque su operación sea equivalente a la de otro. Al comparar cada aeropuerto con lo esperado según
su mezcla de aerolíneas, horas, meses y años, la desviación estándar entre aeropuertos baja de 2.63 a 1.90 puntos. Cerca del 28 % de la dispersión bruta
proviene, entonces, de la composición. La Figura 9 ordena los 15 aeropuertos con más retraso ajustado junto con su posición bruta, la Tabla 3 detalla los diez primeros y la Figura 10
ubica a los 95 aeropuertos. La columna de lugar anual repite el ajuste para cada año y resume la posición obtenida en los diez años con la mediana y los cuartiles.

| Aeropuerto | % bruto | Obs./esp. | % ajustado | Lugar bruto → ajustado | Lugar anual, mediana (p25-p75) | Min. de retraso por vuelo |
|---|---|---|---|---|---|---|
| EWR Newark | 24.08 | 1.22 | 24.38 | 4 → 1 | 2 (1-5) | 18.2 |
| ORD Chicago O'Hare | 23.75 | 1.18 | 23.56 | 5 → 2 | 6 (3-9) | 17.3 |
| LGA Nueva York LaGuardia | 21.81 | 1.14 | 22.76 | 15 → 3 | 5 (3-27) | 16.6 |
| DFW Dallas/Fort Worth | 24.24 | 1.11 | 22.25 | 3 → 4 | 8.5 (7-12) | 17.4 |
| SFO San Francisco | 21.30 | 1.11 | 22.23 | 20 → 5 | 5.5 (3-44) | 14.6 |
| DAL Dallas Love Field | 23.71 | 1.11 | 22.15 | 6 → 6 | 10 (7-13) | 13.6 |
| FLL Fort Lauderdale | 24.80 | 1.09 | 21.80 | 1 → 7 | 16.5 (6-23) | 18.0 |
| MIA Miami | 24.51 | 1.09 | 21.78 | 2 → 8 | 10 (5-26) | 18.0 |
| DEN Denver | 22.93 | 1.08 | 21.65 | 9 → 9 | 12 (5-37) | 15.2 |
| MDW Chicago Midway | 23.22 | 1.07 | 21.44 | 8 → 10 | 17.5 (5-36) | 13.4 |

: Tabla 3. Los 10 aeropuertos con mayor retraso ajustado por aerolínea, hora, mes y año (95 aeropuertos con al menos 100,000 salidas, sin 2020). Obs./esp.: retrasos observados entre esperados según la mezcla.

Newark y O'Hare están entre los peores con cualquiera de las medidas, y Newark es además el más constante, entre los cinco peores en 8 de los 10 años. LaGuardia y San
Francisco ascienden al tercer y quinto lugar con el ajuste, aunque su posición anual varía mucho y en algunos años quedan cerca de la mitad de la tabla. Dallas/Fort
Worth muestra menos variación, entre los lugares 7 y 12 en la mitad de los años y nunca por debajo del 16 (Figura 14).

Los datos permiten una revisión parcial de la causa. En Newark y LaGuardia el sistema nacional de aviación, categoría que incluye congestión, control de tránsito y clima
no extremo, representa el 23.3 % y el 24.5 % de los minutos de retraso, frente al 20.9 % nacional, lo que es consistente con un problema de capacidad del
espacio aéreo de Nueva York (Figura 11). En San Francisco esa proporción es de 19.7 % y la categoría que destaca es el avión tardío (46.6 % frente a 39.2 %), y su exceso no
puede atribuirse a congestión con la información disponible.

Fort Lauderdale, Miami y San Juan descienden en el ranking porque una parte importante de sus vuelos corresponde a JetBlue, Spirit y Frontier. San Juan pasa del lugar
12 al 59 y Charlotte, base de American y PSA, del 16 al 53. Atlanta, el aeropuerto con más salidas, tiene un porcentaje bruto bajo (17.9 %) y una razón
observado/esperado de 1.00; su buen resultado bruto se debe a Delta. Newark y LaGuardia registran también las cancelaciones más altas entre los aeropuertos grandes
(3.0 % y 3.4 %).

El porcentaje de retrasados y los minutos por vuelo coinciden solo en parte, con 7 de los 10 peores en común. JFK, San Juan y Sarasota entran al grupo de los 10 peores
por minutos porque sus retrasos son más largos. En Dallas Love Field y Midway, donde opera principalmente Southwest, los retrasos son frecuentes pero cortos y menos del
9 % son severos. La relación con el tamaño es moderada, con una correlación de Spearman de 0.49 entre salidas y porcentaje de retrasos en los 95 aeropuertos del ranking (Figura B13).

## 5.3 Aeropuertos con mayor retraso propio

Newark, O'Hare, LaGuardia, Dallas/Fort Worth y San Francisco son los aeropuertos con más retraso atribuible al propio aeropuerto, y entre ellos Newark es el único que
aparece arriba casi todos los años. Florida tiene el peor porcentaje bruto, pero más de la mitad de su exceso sobre el promedio corresponde a las aerolíneas y horarios
que operan allí.

# 6. Desempeño y puntualidad de las aerolíneas

## 6.1 Ranking bruto y ajustado

Entre la aerolínea más puntual y la menos puntual hay 12.8 puntos de diferencia en bruto. Los intervalos de Wilson de estas tasas tienen un semiancho de entre 0.02 y
0.22 puntos (este último para Virgin America, la de menos vuelos), de modo que la incertidumbre muestral es despreciable frente a las diferencias entre aerolíneas. Como
en el caso de los aeropuertos, parte de la diferencia depende de dónde y cuándo vuela cada una. La Tabla 4 presenta el porcentaje ajustado por aeropuerto de origen,
hora, mes y año, el lugar de cada aerolínea en el ajuste hecho año por año, la severidad y la proporción de sus vuelos en los que supera a sus competidores dentro de la
misma celda de aeropuerto, hora, mes y año (columna de vuelos con ventaja). La Figura 12 compara la cifra bruta con la ajustada.

Delta y su regional Endeavor son las más puntuales en bruto, con el ajuste y dentro de las celdas. Delta tiene una tasa menor que la de sus competidores en 113 de sus 116
aeropuertos y su porcentaje ajustado es igual al bruto, lo que indica que su ventaja no proviene de los aeropuertos en que opera. Es también la más estable, siempre entre
los cuatro primeros lugares del ajuste anual. JetBlue y Frontier son las menos puntuales y quedan por detrás de la competencia en casi todos sus aeropuertos. Spirit mejora
con el ajuste (de 23.0 % a 21.5 %) porque opera en aeropuertos y horarios con muchos retrasos, pero se mantiene por encima del promedio.

| Aerolínea | % bruto | Obs./esp. | % ajustado | Lugar anual, mediana (mín.-máx.) | Min. por vuelo | % severos | % vuelos con ventaja |
|---|---|---|---|---|---|---|---|
| DL Delta | 15.57 | 0.78 | 15.58 | 2 (1-4) | 11.6 | 13.9 | 95 |
| 9E Endeavor | 14.99 | 0.79 | 15.85 | 2 (1-5) | 12.1 | 16.7 | 94 |
| YX Republic | 17.67 | 0.83 | 16.53 | 3 (1-6) | 12.6 | 14.3 | 93 |
| QX Horizon (2021-2022) | 14.60 | 0.84 | 16.85 | 5.5 (5-6) | 8.4 | 8.0 | 95 |
| MQ Envoy | 19.29 | 0.85 | 16.89 | 4 (1-6) | 12.9 | 11.9 | 70 |
| OO SkyWest | 18.33 | 0.92 | 18.34 | 5 (3-8) | 15.5 | 17.2 | 68 |
| UA United | 19.72 | 0.93 | 18.61 | 6 (2-8) | 14.8 | 15.4 | 81 |
| OH PSA | 20.91 | 1.04 | 20.74 | 8.5 (5-12) | 16.8 | 17.4 | 46 |
| AS Alaska | 18.86 | 1.06 | 21.22 | 9 (2-14) | 10.5 | 7.6 | 24 |
| NK Spirit | 23.02 | 1.08 | 21.54 | 9 (2-12) | 16.6 | 14.7 | 21 |
| YV Mesa | 20.50 | 1.08 | 21.61 | 10.5 (9-13) | 17.0 | 18.0 | 42 |
| WN Southwest | 21.01 | 1.08 | 21.63 | 9 (4-15) | 11.9 | 8.2 | 32 |
| AA American | 22.07 | 1.13 | 22.49 | 10 (3-12) | 17.3 | 14.6 | 22 |
| EV ExpressJet | 20.01 | 1.14 | 22.66 | 10 (5-13) | 16.2 | 17.7 | 39 |
| HA Hawaiian | 14.70 | 1.20 | 23.91 | 13 (2-15) | 8.2 | 5.1 | 10 |
| VX Virgin America | 25.15 | 1.20 | 23.99 | 8.5 (7-10) | 15.6 | 10.6 | 0 |
| G4 Allegiant (a) | 25.75 | 1.24 | (24.78) | no comparable | 20.7 | 15.7 | 20 |
| F9 Frontier | 27.40 | 1.30 | 25.89 | 12 (8-15) | 21.5 | 16.0 | 1 |
| B6 JetBlue | 27.32 | 1.36 | 27.12 | 12 (8-16) | 21.0 | 17.2 | 0.3 |

: Tabla 4. Aerolíneas ordenadas por retraso ajustado (sin 2020). % severos: proporción de los retrasados con 120 minutos o más. (a) Solo el 55 % de los vuelos de Allegiant tiene competidores en la misma celda; queda fuera del ranking y su cifra ajustada se muestra entre paréntesis.

La posición de Envoy (MQ) depende de cómo se cuente. Si se compara aeropuerto por aeropuerto sin controlar hora ni mes, Envoy supera a las demás aerolíneas en solo 32 de
sus 94 aeropuertos (34 %). Sin embargo, esos 32 aeropuertos concentran el 64 % de sus vuelos, y los tres mayores, Dallas/Fort Worth, O'Hare y Miami, son centros de
American, para la que Envoy opera como regional. En Dallas/Fort Worth, Envoy se retrasa 16.8 % frente a 25.8 % del resto. Los aeropuertos en que queda por detrás son
pequeños y allí su participación mediana es de 6.5 % del tráfico. En la comparación dentro de la misma celda de aeropuerto, hora, mes y año, contada por vuelos, Envoy
supera a la competencia en el 70 % de sus vuelos, resultado coherente con su quinto lugar ajustado. Alaska y Southwest muestran el caso inverso en esa misma comparación
por celdas: superan a la competencia en el 53.5 % y el 58.7 % de sus aeropuertos, respectivamente, pero esos aeropuertos reúnen solo el 24 % y el 32 % de sus vuelos. En las 19
aerolíneas, la proporción de vuelos en que cada una supera a la competencia y su razón observado/esperado tienen una correlación de Spearman de −0.93, por lo que ambos
métodos producen prácticamente el mismo orden.

El efecto de composición más marcado es el de Hawaiian. En bruto es la segunda más puntual (14.7 %), pero casi todos sus vuelos salen de Hawái, donde todas las
aerolíneas tienen pocos retrasos. En las mismas celdas de aeropuerto, hora y mes, Hawaiian se retrasa 16.1 % y sus competidores 13.4 %; supera a la competencia en solo
el 10 % de sus vuelos y en el ajuste desciende al lugar 15. Se trata de una inversión del tipo conocida como paradoja de Simpson, en la que el agregado favorece a una unidad
que queda por detrás dentro de cada grupo. Alaska presenta el mismo fenómeno en menor grado (19.4 % frente a 18.3 % esperado).

## 6.2 Severidad, cancelaciones y estabilidad

La severidad modifica la lectura de algunas aerolíneas (Figura 13; el reparto completo por categoría está en la Figura B14). Southwest tiene un porcentaje de retrasos cercano al promedio, pero solo el 8.2 % de sus retrasos son
severos y pierde 11.9 minutos por vuelo, menos que American o United. Endeavor está entre las más puntuales, pero sus retrasos son largos, con una mediana de 46 minutos
y 16.7 % de severos. Por minutos perdidos por vuelo, las mejores son Hawaiian (8.2) y Horizon (8.4), seguidas de Alaska (10.5).

Republic (3.1 %), PSA (3.0 %), Mesa y ExpressJet (2.9 %) tienen las tasas de cancelación más altas, y Hawaiian (0.6 %) y Delta (0.9 %) las más bajas (Figura B15). Como el porcentaje
de retrasos excluye a los cancelados, una aerolínea que cancela mucho podría mostrar una tasa de retraso menor que la real. Al recalcular con el porcentaje de vuelos con
algún problema (retrasado, cancelado o desviado), el orden casi no cambia (Spearman de 0.98).

En bruto, la correlación entre el ranking de un año y el del siguiente varía entre 0.59 y 0.87; American, por ejemplo, desciende a 73.9 % de puntualidad en 2024 (Figura B16). En el
ajuste anual, las aerolíneas de la parte alta se mueven poco (Delta, Endeavor y Republic nunca pasan del sexto lugar), mientras que las intermedias varían más, como
Alaska, que oscila entre el lugar 2 y el 14 (Figura 14). La distribución de causas también difiere (Figura B17). En Hawaiian, el 59 % de los minutos de retraso se atribuye a la propia
aerolínea; en Southwest y Frontier casi la mitad corresponde a avión tardío, y en Spirit el sistema nacional de aviación llega al 43 %.

## 6.3 Aerolíneas con mejor y peor puntualidad

Delta y Endeavor tienen el mejor desempeño en puntualidad y lo mantienen al controlar por aeropuerto y horario y en casi todos los años, seguidas de Republic, Horizon y
Envoy. JetBlue y Frontier presentan el peor desempeño con cualquier ajuste y están entre las que más minutos pierden por vuelo. La puntualidad bruta de Hawaiian y Alaska
refleja sus mercados más que su operación. Para comparar aerolíneas se requiere la versión ajustada o, al menos, la comparación dentro de cada aeropuerto
contada por vuelos.

# 7. Patrones temporales y estacionales

## 7.1 Tendencia

La Figura 15 resume los vuelos, el porcentaje de retrasos y el de cancelaciones por año. El porcentaje de vuelos retrasados sube de 17.4 % en 2016 a 19.1 % en 2018-2019, cae a 9.8 % en 2020 y regresa a un nivel superior al previo a la pandemia, con valores entre 20.6 %
y 21.1 % de 2022 a 2024, 22.3 % en 2025 y 23.5 % en 2026 (enero a septiembre). Al comparar solo enero a septiembre, 2026 es el año más alto de la serie y 2023, 2024 y
2025 quedan prácticamente empatados (entre 22.2 % y 22.5 %). El retraso medio de llegada de enero a septiembre pasa de 4.0 minutos en 2016 a 9.2 en 2026.

Los 12 meses del año tienen más retrasos en 2025-2026 que en 2016-2019. La diferencia media es de 4.21 puntos (IC 95 %: 3.07 a 5.35; prueba t pareada sobre los 12
meses, p < 0.001). Los mayores aumentos se dan en diciembre (+6.6), julio (+6.4) y noviembre (+6.0), y el menor en enero (+1.1); octubre a diciembre del periodo reciente
corresponden solo a 2025. Como esta prueba mide la consistencia del aumento entre meses, la variación entre años se revisó aparte con la comparación anual de enero a
septiembre. El mejor año reciente (2025, 22.23 %) está 2.5 puntos por encima del peor de 2016-2019 (2019, 19.76 %). La serie mensual completa se muestra en la Figura 16.

En abril de 2020 se programó la mitad de los vuelos de abril de 2019 y se canceló el 41.5 %. Los vuelos que sí operaron fueron los más puntuales de la serie, con 4.9 % de
retrasos en abril y 4.6 % en mayo.

## 7.2 Estacionalidad

Sin 2020 (Figura 17), julio (25.4 %) y junio (24.5 %) son los meses con más retrasos, seguidos de agosto (22.6 %) y diciembre (21.5 %), y septiembre, octubre y noviembre tienen los
porcentajes más bajos (15.8 % a 16.3 %). En verano los retrasos son además más largos, ya que en julio el 16.1 % de los retrasos son severos, frente a 10.9 % en octubre (Figura B18). Enero
tiene la mayor tasa de cancelación (3.2 %). En el mapa de calor por año y mes (Figura 18) el patrón se repite cada año, y desde 2023 julio se sitúa entre 28 % y 30 %. Por
semana ISO, la peor es la 29, a mediados de julio (28.3 %), y las mejores son la 40 y la 47, correspondientes al inicio de octubre y a la semana de Acción de Gracias,
con poco más de 14 % (Figura B19).

## 7.3 Día de la semana y hora

La hora programada de salida es la dimensión temporal con mayor variación. A las 5 de la mañana se retrasa el 8.3 % de los vuelos; el porcentaje aumenta casi sin
interrupción hasta el 28.4 % a las 19 horas y disminuye levemente en la noche (Figura 19, panel derecho). Por franja, la madrugada registra 9.5 % y la noche 27.4 %, y en la combinación de verano y
noche el porcentaje llega a 35.4 % (Figura B20). El día de la semana tiene menor peso (Figura 19, panel izquierdo) y la Figura 20 combina ambas dimensiones. Jueves, viernes y domingo están entre 21.3 % y 21.9 %, y martes y miércoles son los
mejores días (17.6 % y 18.1 %). Con el día como unidad y descontado el efecto del mes, jueves y viernes están 2.3 puntos por encima del resto (IC 95 %: 1.9 a 2.7; d de
Cohen = 0.37) y el sábado 1.4 puntos por debajo (IC 95 %: −2.0 a −0.8; d = −0.22).

La distribución de causas por hora (Figura 21) muestra cómo se forma este patrón. Por bloque horario de llegada se observa lo mismo, con un mínimo de 9.5 % entre las 7:00 y las 7:59 y 28.0 % entre las 22:00 y las 22:59 (Figura B21). En los primeros vuelos de la mañana, alrededor del 60 % de los minutos de retraso se
atribuye a la aerolínea y apenas el 12 % a que el avión llegó tarde de un vuelo anterior. Entre las 18 y las 21 horas, el avión tardío explica entre 47 % y 49 %. Este
comportamiento es consistente con un retraso que se acumula en la rotación de cada avión a lo largo de la jornada.

## 7.4 Festivos

En bruto, el día festivo tiene prácticamente el mismo porcentaje que un día normal (19.9 % y 19.8 %). Con el día como unidad y descontado el efecto del mes, la
diferencia es de 0.4 puntos (IC 95 %: −1.2 a 2.0; p = 0.60; d = 0.06). No se detectó efecto, aunque con 115 festivos la prueba no tiene potencia para diferencias
menores de un punto. En cambio, la ventana de tres días antes y después del festivo está 1.35 puntos por encima de los días
normales (IC 95 %: 0.7 a 2.0; d = 0.20), con un máximo a tres días del festivo (22.5 %; Figura 23). Entre festivos las diferencias son grandes (Figura 22). Año Nuevo, el Día de Washington,
Juneteenth y el Día de Martin Luther King superan el 25 %, mientras que el jueves de Acción de Gracias es de los días más puntuales del año (8.4 %), con un volumen de
vuelos muy reducido. En los fines de semana largos, el domingo tiene menos retrasos que un domingo normal (17.7 % frente a 21.3 %) y el lunes festivo se mantiene igual
(20.3 % frente a 20.5 %). Las fechas con más retrasos en promedio van del 26 al 29 de diciembre.

El residuo de cada día está correlacionado con el del día anterior (autocorrelación de 0.51), por lo que los valores p calculados con el día como unidad son algo
optimistas. Los tamaños de efecto no se ven afectados por esta dependencia.

## 7.5 Peso relativo de los patrones temporales

El patrón temporal de mayor magnitud es el horario, ligado a la acumulación del retraso durante el día. Le sigue el estacional, con máximos en junio, julio y fin de año y
mínimos de septiembre a noviembre. El día de la semana y los festivos tienen efectos pequeños, concentrados en jueves, viernes y los días de viaje en torno a los
festivos. Desde 2022 los retrasos se mantienen por encima del nivel previo a la pandemia, con 2026 como el año más alto.

# 8. Clima y causas del retraso

Según la clasificación de la BTS, de los minutos de retraso el 38.9 % corresponde a avión tardío, el 34.3 % a la aerolínea, el 21.0 % al sistema nacional de aviación,
el 5.7 % al clima y el 0.2 % a seguridad (Figura 24). La baja participación del clima se explica porque esa categoría solo cubre clima extremo; el clima moderado que reduce la
capacidad de los aeropuertos se registra dentro del sistema nacional. En las cancelaciones fuera de 2020, en cambio, el clima explica el 55.6 %.

## 8.1 Clima diario y retraso

Con clima adverso en el origen se retrasa el 30.7 % de los vuelos, frente a 17.1 % sin él, y la cancelación sube de 1.5 % a 4.3 % (periodo completo). La relación es
gradual (Figura 25). El porcentaje de retrasos aumenta de 16.9 % sin lluvia a 38.2 % con 50 mm o más, alcanza 64.8 % con nevadas de 150 mm o más (con 45.8 % de
cancelaciones) y 36.2 % con ráfagas de 22 m/s o más. La temperatura muestra una relación en forma de U. Los días con máxima bajo 0 °C tienen 29.7 % de retrasos, el
mínimo se da entre 10 y 20 °C (17.1 %) y en los días de 35 °C o más sube a 21.9 %. Con el índice de clima adverso (Figura B22) ocurre algo similar, con 16.4 % de retrasos en índice 0,
20.4 % en 1, 31.0 % en 2 y 38.8 % en 3, y desde 4 condiciones la cancelación supera el 18 %. El frío extremo, que solo está en el archivo de clima diario, se asocia con
30.4 % de retrasos y 5.8 % de cancelaciones en 544,001 vuelos.

Estas cifras son brutas, y la nieve ocurre en invierno y las tormentas en verano. Para separar el clima de la estación y del aeropuerto se comparó cada vuelo con la tasa
de su propio aeropuerto en el mismo mes y año, sin 2020. En los días con clima adverso se retrasa el 31.6 % de los vuelos, cuando lo esperado para esos aeropuertos y
meses es 22.5 %; en los días sin clima adverso, 17.7 % frente a 19.5 %. De los 13.9 puntos de diferencia bruta, 3.1 se deben a que los días de mal tiempo caen en
aeropuertos y meses con más retrasos y los 10.8 restantes se mantienen dentro del mismo aeropuerto y mes. El exceso crece con la intensidad (Figura 26), de +9.9 puntos con índice 2
a +17.3 con índice 3, y llega a +17.6 con 50 mm de lluvia o más y a +43.1 con 150 mm de nieve o más. Para este análisis la nevada se agrupó en intervalos más amplios que en la Figura
11 (0-50, 50-150 y 150 mm o más), para conservar suficientes vuelos por aeropuerto y mes.

# 9. Variables para el modelo predictivo

## 9.1 Variable objetivo y partición

`retraso_15` es positivo en el 19.32 % de los 68 millones de vuelos con dato, una proporción aproximada de 1 a 4 (Figura 27). Un clasificador que siempre prediga
"a tiempo" acertaría el 80.7 % de las veces, por lo que la exactitud no es adecuada como métrica principal y conviene evaluar con AUC, precisión, exhaustividad y F1. Con la
partición temporal acordada por el grupo, el entrenamiento (2016-2023) tiene 18.24 % de positivos (19.07 % sin 2020), la validación (2024) 20.82 % y la prueba (2025-2026)
22.81 %. La tasa aumenta con el tiempo, y un modelo entrenado con los años anteriores subestimará la probabilidad de retraso si no se recalibra. El año 2020, con 9.8 % de
retrasos, puede excluirse o marcarse como atípico. Los cancelados y desviados carecen de `retraso_15` y quedan fuera de la variable objetivo.

## 9.2 Variables con señal y variables con fuga de información

Ninguna variable conocida antes de la salida predice el retraso por sí sola. La Figura 28 reúne las doce asociaciones más altas con `retraso_15` y marca las que
no están disponibles antes de la salida; las listas completas están en las Figuras B25 y B26. Para comparar factores con distinto número de categorías se calculó con épsilon cuadrado la
proporción de la varianza de `retraso_15` que explica cada uno (Figura 29). La hora programada explica el 2.55 %, la ruta el 1.27 %, la aerolínea y el mes el 0.58 % cada
uno, el aeropuerto de origen el 0.53 % y el día de la semana el 0.16 %. Las correlaciones dan el mismo orden. La hora tiene una V de Cramér de 0.15 y una correlación
punto-biserial de 0.146, la ruta, el año, la aerolínea, el mes y el aeropuerto se ubican entre 0.07 y 0.11, y la distancia y el día festivo casi no aportan. El retraso por grupo de distancia varía de 17.7 % con menos de 250 millas a 21.5 % con 1,000 a 1,249 y se mantiene cerca
de 20 % más allá (Figura B23); los grupos de distancia de la BTS dan el mismo patrón (Figura B24). El día
concreto explica el 3.56 % y la combinación de aeropuerto y día el 9.0 %, una parte que depende de las condiciones de cada jornada en cada aeropuerto y que no se conoce
con anticipación.

La matriz de correlación de Spearman (Figura 30) muestra el mismo panorama. `retraso_15` se asocia con el retraso de llegada (ρ = 0.68) y con el de salida (0.58), ambos
posteriores a la salida, y la hora programada (0.15) es la mayor correlación entre las variables conocidas de antemano; el índice de clima adverso y la precipitación del origen
llegan a 0.11.

Varias variables con asociación alta no pueden usarse porque se conocen después de la salida. La principal es el retraso de salida. Si el vuelo sale con 15 minutos o
más de retraso, el 79.8 % llega tarde, frente a 5.1 % si sale a tiempo. Tampoco son utilizables los rodajes, los tiempos reales, las causas de retraso, `estado_vuelo`,
`categoria_retraso` ni `regreso_a_puerta`. Las columnas `clima_*` describen el clima observado de todo el día, incluidas horas posteriores a la salida; pueden servir como
aproximación a un pronóstico, pero un modelo entrenado con ellas tendrá un desempeño mejor que el que tendría en producción. Entre las numéricas hay redundancias
fuertes, como la duración programada y la distancia (r de Pearson = 0.98), y basta con incluir una de las dos.

## 9.3 Línea base

Como referencia se evaluó una regla sin aprendizaje. A cada vuelo de 2025-2026 se le asigna la tasa de retraso que tuvo su celda en 2016-2023 sin 2020, o la tasa global
si la celda tiene menos de 30 vuelos; 2024 se reserva para validación. La discriminación se mide con el área bajo la curva ROC. La hora sola produce un
AUC de 0.629; la combinación de aerolínea, origen, hora y mes, 0.646, y al agregar el índice de clima adverso del día, 0.665. Aerolínea y origen juntos, sin la hora,
llegan solo a 0.563 (Tabla 5 y Figura B27). Un modelo que no supere con claridad 0.65 sin variables de clima no estaría aprovechando más información que estas tablas de frecuencias.

| Variables de la celda | AUC en 2025-2026 |
|---|---|
| Hora | 0.629 |
| Hora × mes | 0.642 |
| Aerolínea × origen | 0.563 |
| Aerolínea × origen × hora | 0.645 |
| Aerolínea × origen × hora × mes | 0.646 |
| Hora × mes × clima adverso en origen (día) | 0.664 |
| Aerolínea × origen × hora × clima adverso en origen (día) | 0.665 |

: Tabla 5. Línea base de poder predictivo con la tasa histórica por celda (entrenamiento 2016-2023 sin 2020, prueba 2025-2026).

## 9.4 Señal predictiva disponible antes de la salida

Las variables disponibles antes de la salida tienen una señal moderada, encabezada por la hora programada, y una línea base simple alcanza un AUC de 0.65. El clima del
día añade señal incluso dentro del mismo aeropuerto y mes (sección 8.1), con la salvedad de que corresponde al clima observado del día. El modelo debe excluir las variables con
fuga de información y recalibrarse por la deriva de 19 % a 23 % de positivos.

# 10. Análisis de visualización

El análisis presenta 30 figuras en el cuerpo y 27 complementarias en el Anexo B. Las series de tiempo se representan con líneas; los cruces de dos dimensiones temporales (año y mes,
día y hora), con mapas de calor; las composiciones (severidad, causas), con barras apiladas, y las comparaciones en las que el eje no empieza en cero, con diagramas de puntos
para no exagerar diferencias. Las barras parten de cero, salvo la del AUC (Figura B27), cuyo eje empieza en 0.45 y está indicado en la propia gráfica.

La calidad de los datos se documenta con las Figuras 3, 4, 5 y 6. Para el objetivo 1 se usan el mapa (Figura 8), el ordenamiento bruto y ajustado (Figuras 9
y 10) y el reparto de causas (Figura 11). Para el objetivo 2, la Figura 12 reúne el ranking bruto y el ajustado, la Figura 13 añade la severidad y los minutos y la Figura
14 la estabilidad entre años. El objetivo 3 se apoya en la tendencia (Figuras 15 y 16), la estacionalidad (Figuras 17 y 18), la hora y el día (Figuras 19
y 20), las causas por hora (Figura 21) y los festivos (Figuras 22 y 23). El clima se presenta en las Figuras 24, 25 y 26. Para el objetivo 4
están el balance y la partición (Figura 27), las correlaciones (Figuras 30 y 28) y la varianza explicada (Figura 29).

En las gráficas por hora, las horas de 0 a 4 tienen pocos vuelos y porcentajes altos; corresponden a vuelos nocturnos que dependen de llegadas tardías y no representan un
patrón general. Los mapas de calor usan una escala de color que no comienza en cero, adecuada para comparar dentro de cada figura; para comparar entre figuras debe revisarse
la escala de cada una. El mapa de la Figura 8 es una proyección simple de latitud y longitud sin contornos; la versión interactiva en HTML permite identificar cada aeropuerto.

# 11. Limitaciones

El análisis describe asociaciones y no establece causalidad. El ajuste por mezcla controla por aerolínea, hora, mes y año (o por aeropuerto, en el caso de las
aerolíneas), pero no por ruta, tipo de avión ni clima del día, y una parte de lo atribuido al aeropuerto o a la aerolínea puede deberse a esos factores. En la
estandarización indirecta cada unidad se compara con su propia mezcla, por lo que dos razones observado/esperado solo son comparables de forma aproximada; además, las
celdas sin competidores quedan sin comparación, motivo por el que Allegiant no entra al ranking. Los intervalos de Wilson suponen vuelos independientes. Como los vuelos
de un mismo día comparten clima y congestión, la incertidumbre real es mayor, aunque sigue siendo muy inferior a las diferencias entre aerolíneas; por ello, la
estabilidad de los rankings se evaluó con el lugar obtenido año por año.

Las causas de retraso las reporta cada aerolínea con criterios que no son del todo uniformes. El clima es diario y proviene de una estación cercana al aeropuerto, sin resolución horaria. El periodo 2016-2017 tiene menos aerolíneas que el resto, 2020 es atípico y 2026 está incompleto; se verificó que la tendencia no depende
de la mezcla, pero las comparaciones entre años conservan esas restricciones. Por último, el conjunto solo incluye a las aerolíneas obligadas a reportar a la BTS y no
representa a toda la aviación comercial de Estados Unidos.

# 12. Conclusiones

El exceso de retrasos de Newark, O'Hare, LaGuardia, Dallas/Fort Worth y San Francisco se mantiene después de descontar las aerolíneas y horarios que los utilizan, mientras
que buena parte del exceso de Fort Lauderdale, Miami y San Juan desaparece con ese ajuste. En los aeropuertos de Nueva York la mayor proporción de demoras del sistema
nacional apunta a un problema de capacidad, hipótesis que la fase de modelado podría contrastar con datos de rutas y franjas horarias.

En aerolíneas, la ventaja de Delta y Endeavor y la desventaja de JetBlue y Frontier aparecen con todos los métodos y en casi todos los años. El caso de Hawaiian muestra que
un ranking bruto puede invertir el orden real cuando una aerolínea opera en un mercado con condiciones distintas al resto. Por esa razón, los rankings deberían presentarse
con la versión ajustada junto a la bruta y con un mínimo de vuelos.

La hora de salida es la variable temporal con mayor peso, por encima del mes y del día de la semana, y el análisis de causas por hora indica que el retraso se transmite
de un vuelo a otro a lo largo de la jornada. El aumento de los retrasos desde 2022 aparece en los doce meses y no se explica por la entrada de nuevas aerolíneas al reporte.

Para el objetivo 4, la señal disponible antes de la salida es moderada (AUC de referencia de 0.646) y el periodo de prueba tiene más positivos que el de entrenamiento. El
modelo debe limitarse a variables conocidas antes de la salida y compararse con esa línea base. El clima del día mejora la discriminación, pero su uso exige distinguir entre
clima observado y pronosticado para no sobrestimar el desempeño.

# Anexo A. Notebooks

| Notebook | Contenido |
|---|---|
| `01_perfil_y_calidad` | Volumen, tipos, nulos, banderas de calidad, cobertura del clima, registros descartados |
| `02_univariado_outliers` | Estadística descriptiva, valores atípicos, distribución del retraso, duración programada frente a real |
| `03_temporal_estacionalidad` | Tendencia, mes, temporada, día, hora, festivos y calendario |
| `04_aerolineas_aeropuertos` | Rankings brutos de aerolíneas, aeropuertos y rutas, mapa |
| `05_clima_y_causas` | Causas de retraso y cancelación, clima frente a retraso, banderas de clima |
| `06_comparaciones_controladas_y_pruebas` | Severidad y minutos, ajuste por mezcla, comparación dentro de celdas, lugar por año, épsilon cuadrado, pruebas, clima por aeropuerto y mes, causas por aeropuerto, línea base |
| `07_correlaciones_y_variables_modelo` | Correlaciones, V de Cramér, fuga de información, partición |
| `08_catalogos_cobertura_y_cambios` | Catálogos, duplicados, cambios en el tiempo, representatividad y cobertura |

: Tabla 6. Notebooks del análisis exploratorio (carpeta `eda/`).

# Anexo B. Gráficas complementarias

Gráficas que respaldan cifras del texto o completan una sección; cada una se cita desde el cuerpo del informe.
