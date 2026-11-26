# Formulación del proyecto

## Problema, usuario y evidencia

La DIAN publica series anuales nacionales, mensuales nacionales y anuales por dirección seccional en archivos distintos. En este repositorio hay 1.539 filas anuales nacionales, 9.330 mensuales nacionales y 17.105 observaciones seccionales anuales, después de preparar los archivos recibidos. Esto requiere que una persona navegue varias tablas y tenga cuidado con meses comparables, montos corrientes, agregados y componentes. La DIAN describe sus estadísticas como información para analizar el recaudo nacional y territorial [6].

**Usuario objetivo inicial:** estudiante, periodista de datos o analista ciudadano que quiere responder preguntas descriptivas sobre la publicación. La necesidad se infiere del trabajo manual de integrar tres archivos y de la consulta del estudiante que originó el proyecto; no se ha hecho entrevista externa. Por tanto, la validación con un usuario real queda pendiente y se presenta como limitación, no como evidencia ya conseguida.

**Pregunta de evaluación:** ¿cómo detecta la línea base estacional mediana/MAD y cómo se compara con Isolation Forest ante alteraciones sintéticas de magnitud conocida en las series mensuales de Renta total e IVA interno?

## PEAS

| Componente | Definición |
|---|---|
| Desempeño (P) | Consultas descriptivas devuelven la categoría/período solicitado y cifra en millones de pesos corrientes; evaluación de alertas mediante precisión, recall, F1, AUC ROC, matriz de confusión y F1/AUC por impuesto. Objetivo de la prueba sintética: F1 ≥ 0,60 y AUC ROC ≥ 0,75. |
| Entorno (E) | Archivos públicos agregados de DIAN, preparados localmente; entorno de consulta episódico, parcialmente observable respecto de las causas económicas o administrativas que producen el monto, determinista dado el mismo archivo. |
| Actuadores (A) | Presentar montos, rankings seccionales y señales con referencia a la mediana histórica; responder que no hay dato si el filtro no se puede resolver. |
| Sensores (S) | Texto de consulta del usuario y columnas de año, mes, impuesto, seccional y recaudo en los CSV. |

El prototipo de consulta es un agente basado en reglas deterministas. El núcleo de IA evaluado es detección de anomalías no supervisada (Isolation Forest) frente a la línea base robusta. Formalmente, para cada impuesto \(c\), mes calendario \(m\) y año \(t\), la línea base estima mediana \(M_{c,m,t}\) y MAD \(D_{c,m,t}\) con observaciones anteriores, calcula \(z=(x-M)/(1.4826D)\), y alerta cuando \(|z|\) supera el corte fijado. Isolation Forest ordena un vector de cuatro características derivadas del monto y su relación histórica.

```mermaid
flowchart LR
    U[Consulta del usuario] --> Q[Parser de reglas y categorías]
    Q --> D[(CSV DIAN anual, mensual y seccional)]
    D --> R[Respuesta de recaudo o ranking]
    D --> B[Línea base mediana/MAD]
    D --> I[Isolation Forest experimental]
    B --> A[Señal + valor histórico + advertencia]
    I --> A
```

## Datos, licencia y preparación

Origen: Dirección de Impuestos y Aduanas Nacionales, archivos de Recaudo anual por tipo de impuesto (1970–2026), mensual por tipo de impuesto (2000–2026) y recaudo bruto por seccional (2005–2026) [6]. Los archivos fuente se conservaron en `data/raw/`; versiones procesadas y diccionario se encuentran en `data/processed/` y `docs/diccionario_datos.md`. Los montos están en millones de pesos corrientes. No se incluyen datos de contribuyentes ni identificadores personales. La publicación es accesible en el portal de DIAN, son datos de uso publico.
Se transformaron las tablas a formato largo, normalizando año, mes, categoría y valor. Se mantuvieron componentes y subtotales por separado; agregarlos indiscriminadamente duplica montos. El conjunto de detección usa dos series nacionales (Renta total e IVA interno), con 2000–2025; 2026 es parcial y se excluye. Por ser detección no supervisada sin etiquetas reales, se reportan resultados experimentales con alteraciones sintéticas, nunca como verdad de campo.

## Técnica y alternativas

La mediana y MAD reducen la influencia de valores extremos al estimar centro y dispersión [5], además de comparar el mismo mes calendario para controlar un patrón estacional simple. Se eligió como línea base por su bajo costo y explicación directa. Isolation Forest aísla observaciones mediante árboles aleatorios, una técnica apropiada para explorar anomalías cuando no existe etiqueta supervisada [2]. No se asume que sea mejor: el rendimiento depende de la estructura de las series y de los parámetros, por lo que se compara y ajusta en validación [3], [4]. La implementación de Isolation Forest está documentada en scikit-learn [7].

## IA responsable y límites

- **Sesgo de cobertura:** las series son recaudo bruto agregado en pesos corrientes, no normalizado por inflación, población, actividad económica o calendario legal. Comparar montos absolutos entre impuestos o seccionales puede ser engañoso. Mitigación: comparar meses homólogos dentro de la misma serie; mostrar unidades y unidad territorial; no presentar rankings como desempeño o aporte individual.
- **Impacto y uso indebido:** una alerta podría interpretarse como fraude, evasión o mala gestión y afectar reputación de una región o entidad. Mitigación: etiquetar toda señal como exploratoria, mostrar comparación histórica y fuente, excluir lenguaje acusatorio y prohibir uso para fiscalización o sanción sin validación independiente y humana.
- **Privacidad:** los archivos utilizados son agregados y no contienen identificadores personales en la versión recibida; no se aceptan datos de declaraciones individuales. Mitigación: mantener procesamiento local y no añadir registros identificables.
- **Seguridad y calidad:** cambios de formato, categorías con mojibake, cifras preliminares o doble conteo pueden producir respuestas incorrectas. Mitigación: conservar originales, reproducir preparación, validar campos y advertir que 2026 es parcial. El agente no ejecuta código que el usuario escriba ni realiza transacciones.
- **Falsas alarmas y falsas omisiones:** la prueba sintética no captura cambios normativos, vencimientos, devoluciones, inflación ni errores de publicación. Mitigación: inspección contextual por una persona y actualización de umbrales solo con nueva validación documentada.

## Referencias de partida

[1] F. T. Liu, K. M. Ting, and Z.-H. Zhou, “Isolation Forest,” in *Proc. 8th IEEE Int. Conf. Data Mining*, 2008, pp. 413–422, doi: [10.1109/ICDM.2008.17](https://doi.org/10.1109/ICDM.2008.17).

[2] V. Chandola, A. Banerjee, and V. Kumar, “Anomaly detection: A survey,” *ACM Computing Surveys*, vol. 41, no. 3, art. 15, 2009, doi: [10.1145/1541880.1541882](https://doi.org/10.1145/1541880.1541882).

[3] M. Goldstein and S. Uchida, “A comparative evaluation of unsupervised anomaly detection algorithms for multivariate data,” *PLOS ONE*, vol. 11, no. 4, e0152173, 2016, doi: [10.1371/journal.pone.0152173](https://doi.org/10.1371/journal.pone.0152173).

[4] P. J. Rousseeuw and M. Hubert, “Anomaly detection by robust statistics,” *WIREs Data Mining and Knowledge Discovery*, vol. 8, no. 2, e1236, 2018, doi: [10.1002/widm.1236](https://doi.org/10.1002/widm.1236).

[5] Dirección de Impuestos y Aduanas Nacionales, “Estadísticas de Recaudo,” [DIAN](https://www.dian.gov.co/dian/cifras/Paginas/EstadisticasRecaudo.aspx), consultado el 23 nov. 2026.

[6] Scikit-learn developers, “IsolationForest,” *scikit-learn documentation*, [online](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html), consultado el 23 nov. 2026.
