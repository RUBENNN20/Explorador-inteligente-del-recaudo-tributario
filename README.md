# Explorador inteligente del recaudo tributario en Colombia

Prototipo académico que consulta estadísticas publicadas por la DIAN y señala valores mensuales que se apartan de su patrón histórico. El agente es local, reproducible y no requiere una API de pago.

## Ejecutar

Con Python 3.10 o superior y conexión a internet para instalar dependencias:

```powershell
python -m pip install -r requirements.txt
python src/run_all.py
python src/agente.py
```

El agente interpreta consultas mediante reglas y coincidencia de categorías (no es un chat generativo ni un modelo de lenguaje). Escribe `ayuda` dentro del agente para ver categorías, seccionales y ejemplos. Puedes preguntar, por ejemplo, `impuesto a la renta 2024 vs impuesto a la renta 2025`, `renta por mes 2024 vs 2025`, `IVA mayo 2024 vs mayo 2025`, `seccional Bogotá 2022 vs 2023`, `Bogotá vs Medellín 2025`, `dónde se recaudó más en 2025`, `impuesto al carbono 2025` o `alertas de renta 2025`. Para terminar el modo interactivo, escribe `salir`. También se puede pasar una pregunta como argumento: `python src/agente.py "renta 2025"`.

## Funciones y métodos

- Consulta de recaudo anual y mensual nacional, rankings anuales por dirección seccional y señales exploratorias.
- Línea base interpretable: mediana y desviación absoluta mediana (MAD) de los años previos para el mismo mes calendario; mínimo seis años previos.
- Comparación con Isolation Forest, entrenado en datos históricos y evaluado con casos sintéticos inyectados. Semilla aleatoria fija: 42.
- Resultados reproducibles: `results/baseline_summary.json`, `results/evaluation_metrics.json` y `results/synthetic_error_audit.csv`.

## Datos y límites

Los CSV procesados conservan categorías de la DIAN en millones de pesos corrientes. Los datos mensuales son nacionales; el detalle territorial es anual por dirección seccional, no por ciudad de origen del pago. El año 2026 está incompleto y preliminar. No mezclar subtotales y componentes al sumar. Ver `docs/diccionario_datos.md`.

La evaluación no tiene etiquetas oficiales de anomalías. Por eso, las métricas de clasificación corresponden exclusivamente a alteraciones sintéticas en el conjunto de prueba y no prueban que el sistema reconozca irregularidades tributarias reales. La herramienta no atribuye causas, fraude, evasión ni responsabilidad.

## Contenido

- `data/raw/`: fuentes originales preservadas.
- `data/processed/`: archivos tabulares listos para consulta.
- `src/`: preparación, línea base, agente y evaluación.
- `notebooks/`: exploración reproducible del dataset.
- `experiments/`: búsqueda de hiperparámetros y resultados de cinco corridas con semillas registradas.
- `results/`: métricas y salidas de experimentos.
- `docs/`: diccionario, informe del Hito 3 y bitácora de uso de IA.
- `docs/guia_de_preguntas.md`: ejemplos de consultas, comparaciones y límites del agente.

## Fuente

DIAN, [Estadísticas de Recaudo](https://www.dian.gov.co/dian/cifras/Paginas/EstadisticasRecaudo.aspx). Corte de los archivos compartidos: 23 de octubre de 2026. Se recomienda verificar la publicación original al actualizar los datos.
