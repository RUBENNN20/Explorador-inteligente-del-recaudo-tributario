"""Genera el entregable de avance en PDF para Hito 3."""
from pathlib import Path
import json
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]
D=json.loads((ROOT/"results/evaluation_metrics.json").read_text(encoding="utf-8"))
OUT=ROOT/"docs/Explorador_Recaudo_Tributario_hito3.pdf"
S=getSampleStyleSheet()
S.add(ParagraphStyle(name="T",parent=S["Title"],fontName="Helvetica-Bold",fontSize=19,leading=22,textColor=colors.HexColor("#17324D"),alignment=TA_LEFT,spaceAfter=4))
S.add(ParagraphStyle(name="B",parent=S["BodyText"],fontSize=8.15,leading=10.3,textColor=colors.HexColor("#233443"),spaceAfter=3))
S.add(ParagraphStyle(name="H",parent=S["Heading2"],fontSize=10.2,leading=12,textColor=colors.HexColor("#17324D"),spaceBefore=5,spaceAfter=2))
S.add(ParagraphStyle(name="X",parent=S["BodyText"],fontSize=7.1,leading=8.5,textColor=colors.HexColor("#52616B"),spaceAfter=2))
P=lambda x,style="B":Paragraph(x,S[style])
doc=SimpleDocTemplate(str(OUT),pagesize=letter,rightMargin=.5*inch,leftMargin=.5*inch,topMargin=.4*inch,bottomMargin=.4*inch,title="Hito 3 - Explorador inteligente del recaudo")
story=[P("HITO 3 · PROTOTIPO EJECUTABLE Y EVALUACIÓN","X"),P("Explorador inteligente del recaudo tributario","T"),P("Proyecto final de Inteligencia Artificial · Equipo: completar nombres y aportes · 23 de noviembre de 2026","X"),
P("Problema y solución","H"),P("La DIAN publica estadísticas nacionales mensuales y anuales y un detalle anual por dirección seccional. El proyecto reúne esas fuentes para que un estudiante o analista ciudadano consulte cifras y compare meses. El prototipo local responde preguntas de recaudo nacional por período/categoría, lista cifras territoriales y señala valores mensuales apartados de su patrón. La consulta usa reglas y nombres de categorías; el núcleo de IA evaluado es detección no supervisada, no un LLM."),
P("Agente y datos","H"),P("Entradas: texto de consulta y CSV de año, mes, categoría, seccional y monto. Salidas: cifra/ranking o señal con mediana histórica. Entorno: datos agregados publicados, consulta episódica y causas externas no observables. Se prepararon 1.539 filas anuales nacionales, 9.330 mensuales nacionales y 17.105 filas seccionales; montos en millones de pesos corrientes. El detalle PEAS, referencias y límites está en docs/formulacion_proyecto.md."),
P("Evaluación de anomalías sintéticas","H")]
base=D["baseline"]["pooled_test"]; iso=D["isolation_forest"]["pooled_test"]
def cm(m): return ", ".join(str(m["confusion_matrix"][k]) for k in ("tn","fp","fn","tp"))
tabledata=[["Métrica", "Mediana/MAD", "Isolation Forest"],
 ["Precisión",f"{base['precision']:.4f}",f"{iso['precision']:.4f}"],["Recall",f"{base['recall']:.4f}",f"{iso['recall']:.4f}"],["F1",f"{base['f1']:.4f}",f"{iso['f1']:.4f}"],["AUC ROC",f"{base['roc_auc']:.4f}",f"{iso['roc_auc']:.4f}"],["Matriz (TN, FP, FN, TP)",cm(base),cm(iso)]]
tbl=Table(tabledata,colWidths=[2.45*inch,1.75*inch,2.15*inch],repeatRows=1)
tbl.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#17324D")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7.6),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#C9D3DC")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F1F5F8")]),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
story += [tbl,Spacer(1,3),P("Partición temporal: entrenamiento 2006–2017; validación 2018–2021; prueba 2022–2025. Se escogieron umbral robusto e hiperparámetros en validación; Isolation Forest se ajustó en 12 combinaciones. La prueba suma cinco repeticiones de inyección (semillas 100–104), 15% de filas y factores 0,18; 0,28; 2,5; 4 y 7. DIAN no suministra etiquetas reales de anomalía. El objetivo fijado para la prueba fue F1 ≥ 0,60 y AUC ≥ 0,75: ningún método llegó al F1; Isolation Forest sí pasó AUC. Tuvo mayor recall, a costa de más falsas alarmas. Los datos no permiten afirmar desempeño en casos reales."),
P("Errores, responsabilidad y reproducción","H"),P(f"La auditoría de las cinco corridas contiene {sum(1 for _ in (ROOT/'results/synthetic_error_audit.csv').open(encoding='utf-8-sig'))-1} falsos positivos/negativos clasificados con hipótesis revisables. Una alerta no prueba fraude ni evasión. Un ranking seccional no identifica ciudad de origen. Los valores corrientes y diferencias de tamaño/calendario limitan comparaciones; 2026 es parcial y fue excluido. El prototipo no muestra datos personales y requiere revisión humana de cualquier señal. Reproducir: `python -m pip install -r requirements.txt`; `python src/run_all.py`; `python src/agente.py`. Resultados y semillas en experiments/. Fuente: DIAN, Estadísticas de Recaudo (www.dian.gov.co/dian/cifras/Paginas/EstadisticasRecaudo.aspx; consulta 23/11/2026). Condiciones de reutilización de datos, equipo y revisión humana deben confirmarse antes de entregar.")]
doc.build(story)
print(OUT)
