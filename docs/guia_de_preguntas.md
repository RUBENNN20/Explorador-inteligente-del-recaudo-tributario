# Guía de preguntas para el agente

El agente es un programa local basado en reglas y filtros de datos. No es una conversación generativa: funciona mejor si la pregunta nombra el impuesto, el mes/año o la seccional. Escribe `ayuda` para listar las categorías disponibles y `seccionales disponibles` para ver las 52 oficinas del archivo.

## Recaudo nacional anual

- `impuesto a la renta 2025`
- `IVA 2025` — responde total y componentes interno/externo.
- `IVA interno 2025` o `IVA externo 2025`
- `impuesto al carbono 2025`
- `renta cuotas 2025`
- `top impuestos 2025` o `recaudo total 2025`

Las categorías originales se pueden descubrir con `ayuda`. Para años comparativos, usa el nombre publicado de la categoría; por ejemplo: `impuesto a la renta 2024 vs 2025`, `IVA 2023 vs 2024` o `renta cuotas 2022 vs 2023`. La respuesta incluye ambos montos, diferencia absoluta y cambio porcentual.

## Recaudo mensual nacional

- `renta mayo 2025`
- `IVA externo mensual 2025` — lista meses disponibles.
- `IVA mensual 2025` — muestra total mensual y componentes interno/externo.
- `renta por mes 2024 vs 2025` — compara meses homólogos y suma el período común.
- `IVA mayo 2024 vs mayo 2025`
- `renta enero 2024 vs marzo 2025` — compara los dos períodos indicados.
- `impuesto al carbono marzo 2025`

Si no dices un mes en una comparación mensual, el agente compara el período mes a mes. Si indicas un mes de 2026 que aún no está en el archivo, informa que no hay dato; no lo reemplaza por cero. Cuando se compara con 2026, solo usa los meses comunes y advierte que es parcial/preliminar.

## Recaudo territorial

- `seccional Bogotá 2022` — valor de `IMPUESTOS BOGOTA`.
- `seccional Bogotá 2022 vs 2023` — dos totales, variación y porcentaje.
- `seccional Bogotá renta 2022 vs 2023` — compara renta en esa oficina.
- `Bogotá vs Medellín 2025` — compara las oficinas tributarias de esas ciudades.
- `Bogotá vs Medellín 2022 vs 2023` — compara la evolución de ambas oficinas.
- `top seccionales 2025`
- `seccional con menos recaudo en 2025`
- `top seccionales por renta 2025`
- `top seccionales por IVA 2025`
- `seccional Bogotá IVA externo 2025`

Si escribes solo Bogotá, se usa `IMPUESTOS BOGOTA`; la fuente también tiene `ADUANAS BOGOTA` y `GRANDES CONTRIBUYENTES BOGOTA`. Puedes incluir esas palabras para distinguirlas. Los resultados son por dirección seccional DIAN, no necesariamente por ciudad donde se generó el pago.

## Alertas estadísticas

- `alertas renta 2025`
- `alertas IVA 2024`

La línea base de alertas se limita a Renta total e IVA interno. Una alerta indica diferencia frente a meses comparables previos; no identifica causa, evasión, fraude o irregularidad. Para IVA externo, el agente explica que la serie no hace parte de la línea base.

## Preguntas fuera del alcance

El prototipo no pronostica el recaudo futuro, no explica causas económicas, no calcula cifras por persona/contribuyente y no transforma una dirección seccional en ciudad de origen. Los montos se presentan en millones de pesos corrientes, sin ajuste por inflación. No sumes subtotales y componentes juntos.
