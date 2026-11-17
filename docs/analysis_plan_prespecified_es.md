# Fase 2 — Plan de análisis (pre-registro interno)

Escrito **antes** de entrenar cualquier modelo. Cambiarlo después debe quedar justificado en el paper.

## Fase 1 — resultado
- 91 579 estudiantes y 3 912 escuelas de 13 países (PISA 2022, archivos oficiales de la OCDE).
- **Validación:** las 39 medias oficiales (13 países × matemática, lectura y ciencias, Tabla I.1 de la OCDE) se reproducen con diferencia ≤ 0,5 puntos, es decir, solo redondeo. Errores estándar de 1,6 a 3,0 puntos. Ver `results/table0_oecd_reproduction.csv`.

## Hallazgos de datos que condicionan el diseño
1. **Costa Rica** no tiene ESCS, HISEI ni PAREDINT (100% faltante). → El análisis principal usa **12 países**. Costa Rica entra solo en una sensibilidad que usa HOMEPOS como proxy socioeconómico.
2. El **cuestionario TIC** (opcional) no se aplicó en COL, GTM, MEX, PER, PRY ni SLV. → Las TIC quedan fuera del modelo principal. Como análisis secundario se estudian en el subconjunto de 6 países que sí lo aplicó (ARG, BRA, CHL, DOM, PAN, URY).
3. El **módulo COVID** (aprendizaje autodirigido, apoyo familiar) tiene 45–85% de faltantes. → Se excluye.
4. Algunas escalas faltan por completo en ciertos países: MATHEFF (SLV), PERSEVAGR (5 países), GROSAGR (GTM, PRY), MATHMOT (GTM, PRY). → Solo entran escalas presentes en al menos 11 de los 12 países. XGBoost maneja de forma nativa los faltantes "por diseño" (cuestionario rotado, 10–35%).

## Título tentativo
*Beyond socioeconomic status: an explainable machine-learning analysis of modifiable factors in mathematics achievement across 12 Latin American countries (PISA 2022)*

## Preguntas de investigación
- **RQ1:** ¿Un modelo de ML (gradient boosting) explica el rendimiento en matemáticas mejor que un modelo multinivel lineal con los mismos predictores?
- **RQ2:** Más allá del nivel socioeconómico y las variables demográficas, ¿qué factores **modificables** (de aula, actitudinales y conductuales) tienen mayor peso?
- **RQ3:** ¿Esos factores son consistentes entre los países de la región? Se evalúa con validación dejando un país fuera y con SHAP por país.
- **RQ4:** ¿Hay efectos no lineales o interacciones relevantes (p. ej., ESCS × ansiedad matemática, clima de disciplina × ESCS escolar)?

## Variable dependiente
Rendimiento en matemáticas: los 10 valores plausibles (PV1MATH a PV10MATH).

## Predictores (alrededor de 30)
| Bloque | Variables |
|---|---|
| Contexto (no modificable) | ESCS, género (ST004D01T), AGE, IMMIG, DURECEC |
| Actitudes hacia la matemática | ANXMAT, MATHEFF, MATHEF21 |
| Disposiciones socioemocionales | CURIOAGR, EMOCOAGR |
| Prácticas de aula | TEACHSUP, DISCLIM, COGACRCO, COGACMCO, EXPOFA, EXPO21ST, RELATST |
| Clima escolar | BELONG, BULLIED, FEELSAFE |
| Conductas | SKIPPING, TARDYSD, MISSSC, WORKPAY, WORKHOME, STUDYHMW, EXERPRAC |
| Escuela (cuestionario de directores) | tipo público/privado, ubicación urbana/rural, tamaño, ratio estudiante/docente, escasez de personal y de materiales, ESCS medio de la escuela |

**Excluidas por fuga de información:**
- REPEAT y GRADE: son consecuencia del rendimiento previo. Entran solo en un análisis de sensibilidad.
- FAMCON: mide la familiaridad con conceptos matemáticos, es un proxy de conocimiento.
- Valores plausibles de lectura y ciencias.

## Modelos
- **M0 (línea base):** regresión multinivel lineal (estudiantes dentro de escuelas, efectos fijos de país), ponderada. Coeficientes y errores estándar con 10 valores plausibles × 80 pesos BRR (estimador validado en la fase 1).
- **M1:** XGBoost. Hiperparámetros con búsqueda ligera (Optuna, unos 30 intentos) solo en el conjunto de entrenamiento.
- **M2 (robustez):** LightGBM.
- **Pesos de entrenamiento:** pesos finales normalizados para que cada país pese lo mismo (senate weights). Así Brasil y Argentina no dominan el modelo.

## Validación
- **Dentro de la muestra:** GroupKFold por escuela (5 particiones), para que no haya estudiantes de la misma escuela en entrenamiento y prueba.
- **Generalización (RQ3):** dejar un país fuera, 12 iteraciones.
- **Métricas:** R² y RMSE ponderados. Cada modelo se ajusta con cada uno de los 10 valores plausibles y los resultados se combinan con las reglas de Rubin.

## Interpretabilidad
- SHAP (TreeExplainer): importancia global, gráficos de dependencia y valores de interacción para RQ4.
- **Estabilidad:** se acepta un factor como "principal" si se mantiene en el top 10 en al menos 8 de los 10 valores plausibles, y además en 5 semillas y en un bootstrap por escuelas (50 réplicas).
- **Contraste:** importancia por permutación. Si un factor sale importante con SHAP pero no con permutación, se reporta la discrepancia.
- Comparación de rankings SHAP por país (correlación de Spearman entre países).

## Sensibilidad
1. Incluir REPEAT y GRADE.
2. Incluir Costa Rica, con HOMEPOS en lugar de ESCS.
3. Imputación múltiple (IterativeImputer, m = 5) en lugar del manejo nativo de faltantes.
4. Submuestra TIC (6 países) con los índices de TIC añadidos.

## Criterios de aceptación de la fase 4
- Si M1 no supera a M0 en más de 0,02 de R², se reporta como resultado (la relación es mayormente lineal) y el paper se enfoca en RQ2–RQ4.
- Ningún análisis de este plan se descarta por dar un resultado "feo".

## Limitaciones previstas
- Diseño transversal: las asociaciones no implican causalidad. Se dirá explícitamente.
- Cobertura muestral baja en algunos países (Guatemala < 50%; Colombia, México y Paraguay 50–75%; Panamá con advertencia de la OCDE).
- Escalas autorreportadas; posible sesgo de respuesta entre culturas.

## Riesgo de novedad (revisar en la fase 7)
Ya hay trabajos de ML explicable con PISA (p. ej., análisis entre países con PISA 2018). Nuestro diferencial es la combinación de PISA 2022 (post-COVID), Latinoamérica, inferencia correcta con valores plausibles y BRR, y validación entre países. Antes de redactar se hace una búsqueda bibliográfica sistemática para confirmarlo.

## Costo computacional estimado
Unos 75 000 estudiantes × ~35 variables. XGBoost tarda unos 10 s por ajuste en 6 núcleos. El total del pipeline estimado es menor a 1 h.
