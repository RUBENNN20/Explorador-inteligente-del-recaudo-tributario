# Experimentos reproducibles

La ejecución `python src/evaluar_agente.py` genera:

- `evaluation_metrics.json`: protocolo, particiones, semillas, hiperparámetros elegidos, cinco corridas, métricas agrupadas y métricas por impuesto.
- `if_hyperparameter_search.csv`: las doce combinaciones de Isolation Forest evaluadas solo con validación.
- `synthetic_error_audit.csv`: falsos positivos y falsos negativos de las cinco corridas con hipótesis de revisión.

La semilla de selección y del modelo es 42; las semillas de inyección de prueba son 100–104. No existen etiquetas oficiales de anomalías en los datos DIAN, de modo que las matrices y métricas de este directorio califican detección de inyecciones sintéticas solamente.
