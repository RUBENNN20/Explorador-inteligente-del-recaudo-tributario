# Hito 3 — Agente inteligente: prototipo y evaluación

**Proyecto:** Explorador inteligente del recaudo tributario en Colombia  
**Equipo:** agregar nombres y aportes  
**Fecha:** 23 de noviembre de 2026

## Resultado del hito

El repositorio contiene un agente local ejecutable, una evaluación reproducible y un informe PDF independiente. La consola admite consultas de recaudo anual/mensual, categorías tributarias, ranking por dirección seccional y alertas estadísticas. El núcleo de IA evaluado es detección de anomalías no supervisada: línea base mediana/MAD frente a Isolation Forest. El agente recibe texto mediante reglas y búsqueda de categorías; no es un LLM.

## Evaluación

El protocolo de evaluación se fijó antes de esta comparación final. La partición temporal es entrenamiento 2006–2017 (288 observaciones), validación 2018–2021 (96) y prueba 2022–2025 (96 por corrida). Se ajustó el umbral robusto en validación y se buscaron 12 configuraciones de Isolation Forest (`n_estimators` 100/300/500, `max_samples` auto/0,75, `max_features` 0,75/1,0). El modelo elegido fue 100 árboles, `max_samples=0,75`, `max_features=0,75`, semilla 42. La prueba repitió cinco inyecciones independientes (semillas 100–104; 15% de alteraciones con factores 0,18; 0,28; 2,5; 4 y 7), agregando 480 evaluaciones. DIAN no entrega etiquetas oficiales de anomalías: estos números miden solo alteraciones simuladas.

| Método | Precisión | Recall | F1 | AUC ROC | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mediana/MAD | 0,2617 | 0,5571 | 0,3562 | 0,5554 | 300 | 110 | 31 | 39 |
| Isolation Forest | 0,2887 | 0,9857 | 0,4466 | 0,9597 | 240 | 170 | 1 | 69 |

El objetivo de esta prueba quedó fijado en F1 ≥ 0,60 y AUC ROC ≥ 0,75. **No se alcanzó el objetivo F1 con ningún método.** Isolation Forest sí supera el objetivo AUC, pero detecta casi todas las inyecciones a costa de más falsas alarmas; la línea base conserva una explicación más sencilla. El resultado recomienda seguir usando las señales como apoyo de exploración, no como decisión automática. No se afirma superioridad general ni desempeño real en producción.

**Métricas por impuesto (F1):** IVA interno: 0,6250 (mediana/MAD), 0,7912 (Isolation Forest); Renta total: 0,2452 y 0,3028, respectivamente. Las diferencias corresponden a dos series agregadas y a etiquetas sintéticas; no permiten evaluar grupos de personas ni atribuir sesgo individual.

## Análisis de errores

`results/synthetic_error_audit.csv` y `experiments/synthetic_error_audit.csv` guardan todos los falsos positivos y falsos negativos de las cinco corridas, cada uno con tipo, corrida, semilla, impuesto, período, magnitud inyectada y una hipótesis revisable. Son errores medidos frente a etiquetas artificiales, no hallazgos reales de la DIAN. Entre las hipótesis clasificadas están la MAD histórica baja, cambios de calendario/nivel, magnitud sintética que no supera el corte y score menor al umbral de Isolation Forest. Para investigar señales reales se tendría que cotejar la serie oficial, calendario de vencimientos, reformas tributarias, devoluciones, inflación y notas metodológicas.

## Datos, formulación y uso responsable

Los tres recursos DIAN se preservan en `data/raw/`; las tablas preparadas abarcan 1.539 filas anuales nacionales, 9.330 mensuales nacionales y 17.105 observaciones anuales seccionales. Los valores están en millones de pesos corrientes. La unidad territorial es una dirección seccional, no el origen geográfico del pago; 2026 está parcial y se excluye del experimento. El detalle de PEAS, partición, licencia pendiente de confirmar, técnica, citas, riesgos y mitigaciones está en `docs/formulacion_proyecto.md`. La fuente institucional y la cobertura aparecen en `docs/diccionario_datos.md`.

El uso indebido principal sería interpretar una alerta o un ranking como prueba de evasión, fraude o gestión deficiente. Para reducirlo, el prototipo identifica las cifras como señales exploratorias, presenta el comparador y no emite acusaciones ni recomendaciones sancionatorias. El agregado no contiene identificadores de contribuyentes; el proyecto no debe ampliarse con declaraciones individuales sin autorización y análisis de privacidad. Se advierte también que comparar pesos corrientes o seccionales sin normalizar puede confundir por inflación, tamaño y calendario.

## Reproducción

`python -m pip install -r requirements.txt`; `python src/run_all.py` regenera datos, línea base y experimentos; `python src/agente.py` inicia el agente. El ajuste y las cinco corridas quedan en `experiments/`; resumen consolidado en `results/evaluation_metrics.json`. El informe entregable está en `docs/Explorador_Recaudo_Tributario_hito3.pdf`.
