# Protocolo de evaluación — versión final

Este protocolo se fijó antes de ejecutar la comparación final repetida. Los resultados de una sola corrida guardados en el historial del trabajo se consideran exploratorios y se sustituyen por las cinco corridas que genera `src/evaluar_agente.py`.

## Pregunta y criterio de éxito

¿Qué método detecta mejor alteraciones artificiales en las series mensuales de Renta total e IVA interno, manteniendo explicabilidad y una tasa manejable de falsas alarmas?

Se reportarán precisión, recall, F1, AUC ROC y matriz de confusión. El objetivo de aceptación definido para esta prueba simulada es F1 ≥ 0,60 y AUC ROC ≥ 0,75. Si no se alcanzan, el resultado se documentará como objetivo no logrado; no se cambiará el criterio tras ver la prueba.

## Datos y partición

- Unidad: una observación de impuesto, mes calendario y año, en millones de pesos corrientes.
- Variables: Renta total e IVA interno, 2000–2025. Los años parciales de 2026 quedan fuera.
- Entrenamiento cronológico: 2006–2017, con características calculadas usando solo años precedentes.
- Validación: 2018–2021; sirve para elegir el umbral robusto y los hiperparámetros/corte de Isolation Forest.
- Prueba: 2022–2025; no se usa para seleccionar parámetros.
- Datos originales: no hay etiqueta de evento anómalo real. En validación se inyecta 15% de anomalías; en prueba se hacen cinco inyecciones independientes del 15%, semilla 100–104, usando multiplicadores 0,18; 0,28; 2,5; 4 y 7.

## Métodos y ajuste

1. **Línea base:** puntuación robusta del valor respecto a la mediana/MAD de los años previos del mismo mes; mínimo seis años previos. En la evaluación, su corte se elige en validación en una cuadrícula de |z| entre 2 y 10. La ejecución normal del agente conserva el corte interpretable 3,5.
2. **Isolation Forest:** aprende perfiles históricos mediante log del valor, log de |z| robusto, log de la razón frente a la mediana y log del cambio interanual. Búsqueda en validación: `n_estimators` 100/300/500, `max_samples` auto/0,75 y `max_features` 0,75/1,0; el corte del score se escoge en validación. Semilla de modelo 42. Se registran las 12 combinaciones.

## Análisis

Se agrupan las predicciones de cinco repeticiones para las métricas principales y se informan métricas por impuesto. La auditoría lista cada falso positivo y falso negativo con la corrida, etiqueta simulada, impuesto, mes, magnitud y una hipótesis verificable. El experimento mide sensibilidad a los patrones de inyección elegidos; no estima desempeño en casos tributarios reales.
