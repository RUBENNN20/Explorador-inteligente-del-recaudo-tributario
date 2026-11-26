"""Agente local de consulta y detección exploratoria del recaudo DIAN."""
from pathlib import Path
import csv
import argparse
import re
import sys
import statistics
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
MONTHLY = ROOT / "data/processed/recaudo_mensual_nacional.csv"
ANNUAL = ROOT / "data/processed/recaudo_anual_nacional.csv"
TERRITORIAL = ROOT / "data/processed/recaudo_anual_seccional.csv"
MONTHS = {"enero":1,"febrero":2,"marzo":3,"abril":4,"mayo":5,"junio":6,"julio":7,"agosto":8,"septiembre":9,"octubre":10,"noviembre":11,"diciembre":12}

def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def money(v):
    return f"${v:,.1f} millones de pesos corrientes"

def normalized(text):
    text=unicodedata.normalize("NFKD",text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))

def find_category(question, choices):
    def tokens(s):
        s=normalized(s)
        raw={x for x in re.findall(r"[a-z0-9]+",s) if x not in {"cuanto","fue","recaudo","recaudado","impuesto","impuestos","en","del","de","por","para","el","la","los","las","ano","mes","mensual","anual","entre","valor","cual","mas","mayor"} and not x.isdigit()}
        return raw | {x[:-1] for x in raw if len(x)>4 and x.endswith(("o","a","s"))}
    qtokens=tokens(question)
    ranked=[(len(qtokens & tokens(name)),name) for name in choices]
    score,name=max(ranked,default=(0,None))
    return name if score else None

def find_sections(question, choices):
    stop={"direccion","seccional","seccionales","territorial","recaudo","total","ano","anos","de","del","en","la","el","por","vs","versus","contra","y","comparar","entre","impuesto","impuestos"}
    def words(value):
        raw={x for x in re.findall(r"[a-z0-9]+",normalized(value)) if not x.isdigit()} - stop
        return raw | {x[:-1] for x in raw if len(x)>4 and x.endswith("s")}
    selected=[]
    # Splitting comparison sides prevents a city name on one side from hiding the other.
    parts=re.split(r"\b(?:vs|versus|contra|y)\b",normalized(question))
    for part in parts:
        qwords=words(part); ranked=[]
        for name in choices:
            nwords=words(name); overlap=qwords & nwords
            if overlap: ranked.append((len(overlap),len(nwords),name))
        if not ranked: continue
        max_overlap=max(x[0] for x in ranked); best=[x for x in ranked if x[0]==max_overlap]
        if len(best)>1:
            # A bare city name defaults to the ordinary tax office when it exists;
            # explicit words such as “aduanas” or “grandes contribuyentes” still win.
            if qwords=={"bogota"}:
                office=[x for x in best if x[2].upper()=="IMPUESTOS BOGOTA"]
                if office: best=office
            elif qwords:
                exact=[x for x in best if words(x[2])<=qwords]
                if exact: best=exact
            if len(best)>1:
                max_ratio=max(x[0]/x[1] for x in best)
                best=[x for x in best if x[0]/x[1]==max_ratio]
        selected.extend(x[2] for x in best)
    return list(dict.fromkeys(selected))

def parse_period_pairs(question):
    month="enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
    pattern=rf"(?:(?P<m1>{month})\s+(?:de\s+)?(?P<y1>19\d{{2}}|20\d{{2}})|(?P<y2>19\d{{2}}|20\d{{2}})\s+(?:de\s+)?(?P<m2>{month}))"
    pairs=[]
    for m in re.finditer(pattern,normalized(question)):
        mon=m.group("m1") or m.group("m2"); yr=m.group("y1") or m.group("y2")
        item=(mon,int(yr))
        if item not in pairs: pairs.append(item)
    return pairs

def territory_tax_rows(question, section_rows):
    q=normalized(question)
    if "renta" in q and not any(x in q for x in ("cuota","retencion")):
        return {"RENTA CUOTAS","RETENCIONES 3/"}, "Renta total (suma de componentes publicados)"
    if "iva" in q and "externo" in q:
        return {"IVA_EXTERIOR"}, "IVA exterior"
    if "iva" in q and "interno" in q:
        return {"IVA DECLARACIONES 2/"}, "IVA interno publicado"
    if "iva" in q:
        return {"IVA DECLARACIONES 2/","IVA_EXTERIOR"}, "IVA (suma de componentes publicados)"
    choices={r["tax"] for r in section_rows if r["tax"]!="TOTAL **"}
    selected=find_category(q,choices)
    return ({selected} if selected else {"TOTAL **"}), (selected or "TOTAL **")

def section_value(rows, section, year, selected_taxes):
    hits=[r for r in rows if r["seccional"]==section and int(r["year"])==year and r["tax"] in selected_taxes]
    if not hits: return None
    return sum(float(r["value_millions"]) for r in hits)

def section_note(question, section):
    q=normalized(question)
    if "bogota" in q and section=="IMPUESTOS BOGOTA" and not any(x in q for x in ("aduanas","grandes contribuyentes")):
        return " Se usó IMPUESTOS BOGOTA; el archivo también distingue ADUANAS BOGOTA y GRANDES CONTRIBUYENTES BOGOTA."
    return ""

def compare_change(label, period_a, value_a, period_b, value_b):
    delta=value_b-value_a
    pct=delta/value_a*100 if value_a else None
    direction="aumentó" if delta>0 else "disminuyó" if delta<0 else "se mantuvo igual"
    return (f"{label}: {period_a} {money(value_a)}; {period_b} {money(value_b)}. "
            f"La diferencia fue {delta:+,.1f} millones ({pct:+.2f}%)" if pct is not None else
            f"{label}: {period_a} {money(value_a)}; {period_b} {money(value_b)}. Diferencia {delta:+,.1f} millones.") + (f" El recaudo {direction}." if delta else "")

def territory_answer(question, years, rows):
    q=normalized(question)
    names=sorted({r["seccional"] for r in rows})
    selected_sections=find_sections(q,names)
    territory_intent=(any(x in q for x in ("seccional","seccionales","territorial","ciudad","ranking","departamento","region"))
                      or ("donde" in q and any(x in q for x in ("mas","mayor","recaudo")))
                      or ("parte" in q and "recaudo" in q) or bool(selected_sections))
    if not territory_intent: return None
    years=years[:2] if len(years)>=2 else years
    if not years:
        years=[max(int(r["year"]) for r in rows)]
    selected_taxes,label=territory_tax_rows(q,rows)
    if len(selected_sections)>1 and len(years)>1:
        a,b=years; outputs=[]
        for section in selected_sections[:2]:
            va=section_value(rows,section,a,selected_taxes); vb=section_value(rows,section,b,selected_taxes)
            if va is not None and vb is not None:
                outputs.append(compare_change(section,a,va,b,vb))
        if not outputs: return "No encontré valores comparables para esas seccionales y años."
        return "Comparación por seccional: "+" ".join(outputs)+" Datos territoriales por dirección seccional DIAN."
    if len(selected_sections)>1:
        year=years[0]; selected_taxes={"TOTAL **"}; label="TOTAL **"
        vals=[(s,section_value(rows,s,year,selected_taxes)) for s in selected_sections]
        vals=[x for x in vals if x[1] is not None]
        if len(vals)<2:
            return "No encontré recaudo total para ambas seccionales en ese año."
        a,b=vals[:2]; delta=b[1]-a[1]; pct=delta/a[1]*100 if a[1] else None
        return (f"Comparación seccional de recaudo total en {year}: {a[0]} {money(a[1])}; {b[0]} {money(b[1])}. "
                f"Diferencia: {delta:+,.1f} millones"+(f" ({pct:+.2f}%)." if pct is not None else ".")+
                (f" {a[0]} tuvo la cifra mayor." if a[1]>b[1] else f" {b[0]} tuvo la cifra mayor." if b[1]>a[1] else " Las cifras son iguales."))
    if len(selected_sections)==1:
        section=selected_sections[0]
        if len(years)>=2:
            a,b=years; va=section_value(rows,section,a,selected_taxes); vb=section_value(rows,section,b,selected_taxes)
            if va is None or vb is None: return f"No encontré datos de {section} para ambos años con la categoría solicitada."
            return compare_change(f"{section} · {label}",a,va,b,vb)+" La seccional es una unidad administrativa DIAN, no necesariamente el lugar donde se originó el pago."+section_note(question,section)
        year=years[0]; value=section_value(rows,section,year,selected_taxes)
        if value is None: return f"No encontré {label} para {section} en {year}."
        return f"{section} · {label} en {year}: {money(value)}. La seccional es una unidad administrativa DIAN, no necesariamente el lugar donde se originó el pago."+section_note(question,section)
    # No named section: show the highest or lowest seccionales for the requested year(s).
    def rank(year):
        grouped={s:section_value(rows,s,year,selected_taxes) for s in names}
        grouped={s:v for s,v in grouped.items() if v is not None and ("menos" not in q or v>0)}
        reverse="menos" not in q
        return sorted(grouped.items(),key=lambda x:x[1],reverse=reverse)[:5]
    if len(years)>=2:
        a,b=years
        ra,rb=rank(a),rank(b)
        return (f"Top seccionales por {label} en {a}: "+"; ".join(f"{s}: {money(v)}" for s,v in ra)+
                f". Top en {b}: "+"; ".join(f"{s}: {money(v)}" for s,v in rb)+
                ". El ranking refleja la unidad seccional DIAN, no necesariamente la ciudad de origen del pago.")
    ranked=rank(years[0])
    if not ranked: return f"No encontré un ranking de {label} para {years[0]}."
    direction="menores" if "menos" in q else "mayores"
    return f"Seccionales con {direction} cifras de {label} en {years[0]}: "+"; ".join(f"{s}: {money(v)}" for s,v in ranked)+". No equivale necesariamente al lugar de origen del pago."

def answer(question):
    """Responde preguntas soportadas con filtros explícitos sobre los CSV."""
    q = question.lower()
    qnorm = normalized(question)
    year_matches = list(dict.fromkeys(map(int,re.findall(r"\b(19\d{2}|20\d{2})\b", q))))
    year = year_matches[-1] if year_matches else 2025
    asks_monthly = ("mensual" in qnorm or "cada mes" in qnorm or "mes a mes" in qnorm or "por mes" in qnorm
                    or "meses" in qnorm or any(m.lower() in qnorm for m in MONTHS))
    if qnorm.strip() in {"ayuda","ayudame","help","que puedo preguntar","que sabes hacer","categorias","impuestos disponibles","categorias disponibles"}:
        monthly=sorted({r["tax"] for r in load(MONTHLY)})
        annual=sorted({r["tax"] for r in load(ANNUAL)})
        return ("Puedo: consultar un impuesto y año; listar cifras de un mes o de todos los meses; comparar dos años o meses; comparar una seccional entre años; comparar dos seccionales; ordenar seccionales; mostrar alertas estadísticas. "
                "Ejemplos: ‘impuesto a la renta 2024 vs 2025’; ‘renta por mes 2024 vs 2025’; ‘IVA mayo 2024 vs mayo 2025’; ‘seccional Bogotá 2022 vs 2023’; ‘Bogotá vs Medellín 2025’; ‘dónde se recaudó más en 2025’; ‘top seccionales 2025’; ‘alertas IVA 2025’. "
                f"Categorías mensuales disponibles ({len(monthly)}): " + "; ".join(monthly) + ". "
                f"Categorías anuales disponibles ({len(annual)}): " + "; ".join(annual) + ". Usa ‘seccionales disponibles’ para ver los nombres territoriales.")
    if "seccionales disponibles" in qnorm:
        names=sorted({r["seccional"] for r in load(TERRITORIAL)})
        return f"Seccionales disponibles ({len(names)}): " + "; ".join(names)
    if any(w in q for w in ("anomal", "inusual", "alerta", "cambio")):
        if "externo" in q and "iva" in q:
            return "La línea base de alertas se entrenó inicialmente con Renta total e IVA interno; IVA externo está disponible para consulta, pero no se incluye en esta evaluación de anomalías."
        rows = load(ROOT / "results/baseline_alerts.csv")
        tax = "Renta total" if "renta" in q else "IVA interno" if "iva" in q else None
        found = [r for r in rows if (not tax or r["tax"] == tax) and (not year_matches or int(r["year"]) == year)]
        if not found: return "No encontré alertas que coincidan con esos filtros en la línea base."
        found.sort(key=lambda r: abs(float(r["robust_z_score"])) if r["robust_z_score"] != "INF" else float("inf"), reverse=True)
        r=found[0]
        return (f"Señal exploratoria: {r['tax']}, {r['month']} {r['year']}: {money(float(r['value_millions']))}; "
                f"mediana histórica comparable {money(float(r['historical_median_millions']))}; puntuación robusta {r['robust_z_score']}. "
                "La señal solo indica diferencia frente a meses comparables anteriores; no establece causa ni irregularidad.")
    territory_rows=load(TERRITORIAL)
    territory_result=territory_answer(question,year_matches,territory_rows)
    if territory_result:
        return territory_result
    if len(year_matches) >= 2:
        years=year_matches[:2]
        if asks_monthly:
            months=[m for m in MONTHS if m in qnorm]
            rows=load(MONTHLY)
            if "iva" in qnorm and "interno" not in qnorm and "externo" not in qnorm:
                selected={"IVA interno","20. IVA Externo"}
            elif "iva" in qnorm and "externo" in qnorm: selected={"20. IVA Externo"}
            elif "iva" in qnorm and "interno" in qnorm: selected={"IVA interno"}
            elif "renta" in qnorm and not any(x in qnorm for x in ("cuota","retencion")): selected={"Renta total"}
            else:
                category=find_category(qnorm,{r["tax"] for r in rows})
                selected={category} if category else set()
            period_pairs=parse_period_pairs(qnorm)
            if len(period_pairs)>=2 and period_pairs[0][1]!=period_pairs[1][1]:
                (month_a,year_a),(month_b,year_b)=period_pairs[:2]
                values=[]
                for mon,yr in ((month_a,year_a),(month_b,year_b)):
                    value=sum(float(r["value_millions"]) for r in rows if int(r["year"])==yr and r["month"].lower()==mon and r["tax"] in selected)
                    if not any(int(r["year"])==yr and r["month"].lower()==mon and r["tax"] in selected for r in rows):
                        return f"No encontré datos para {mon.capitalize()} {yr} con esa categoría."
                    values.append(value)
                label="IVA total (interno + externo)" if len(selected)>1 else next(iter(selected))
                return compare_change(label,f"{month_a.capitalize()} {year_a}",values[0],f"{month_b.capitalize()} {year_b}",values[1])+(" El dato de 2026 es parcial/preliminar." if 2026 in (year_a,year_b) else "")
            selected_months=months or list(MONTHS)
            matched=[r for r in rows if int(r["year"]) in years and r["month"].lower() in selected_months and r["tax"] in selected]
            if not matched:
                return "No encontré los dos valores mensuales para esa categoría. Revisa el mes, el impuesto y los años solicitados."
            labels=sorted({r["tax"] for r in matched})
            if not months:
                def complete_month(mon):
                    return all(all(any(int(r["year"])==y and r["month"].lower()==mon and r["tax"]==tax for r in matched) for tax in selected) for y in years)
                common_months=[mon for mon in MONTHS if complete_month(mon)]
                if not common_months:
                    return "No encontré meses completos para comparar en ambos años."
                per_month=[]
                for mon in common_months:
                    va=sum(float(r["value_millions"]) for r in matched if int(r["year"])==years[0] and r["month"].lower()==mon)
                    vb=sum(float(r["value_millions"]) for r in matched if int(r["year"])==years[1] and r["month"].lower()==mon)
                    per_month.append(f"{mon}: {va:,.1f} vs {vb:,.1f} millones")
                comparable=[r for r in matched if r["month"].lower() in common_months]
                ta=sum(float(r["value_millions"]) for r in comparable if int(r["year"])==years[0]); tb=sum(float(r["value_millions"]) for r in comparable if int(r["year"])==years[1])
                prefix="Suma de meses comparables" if len(common_months)<12 else "Total anual calculado desde la serie mensual"
                summary=compare_change(prefix,years[0],ta,years[1],tb)
                partial=f" Solo se comparan {', '.join(common_months)} porque {next((y for y in years if y==2026),2026)} es parcial." if len(common_months)<12 else ""
                return summary+" Comparación mes a mes: "+"; ".join(per_month)+(". En IVA general se suman los componentes interno y externo publicados." if len(labels)>1 else ".")+partial
            missing=[(y,mon,tax) for y in years for mon in months for tax in selected if not any(int(r["year"])==y and r["month"].lower()==mon and r["tax"]==tax for r in matched)]
            if missing:
                return "No hay observación publicada para ambos años en todos los meses solicitados; el agente no reemplaza datos faltantes por cero."
            if len(months)>1:
                details=[]
                for mon in months:
                    va=sum(float(r["value_millions"]) for r in matched if int(r["year"])==years[0] and r["month"].lower()==mon)
                    vb=sum(float(r["value_millions"]) for r in matched if int(r["year"])==years[1] and r["month"].lower()==mon)
                    details.append(compare_change(mon.capitalize(),years[0],va,years[1],vb))
                return "Comparación de meses seleccionados: "+" ".join(details)+(" El dato de 2026 es parcial/preliminar." if 2026 in years else "")
            grouped={y:sum(float(r["value_millions"]) for r in matched if int(r["year"])==y) for y in years}
            if len(labels)>1:
                details=[]
                for label in labels:
                    vals={y:sum(float(r["value_millions"]) for r in matched if int(r["year"])==y and r["tax"]==label) for y in years}
                    if all(any(int(r["year"])==y and r["tax"]==label for r in matched) for y in years):
                        d=vals[years[1]]-vals[years[0]]; pct=d/vals[years[0]]*100 if vals[years[0]] else None
                        details.append(f"{label}: {years[0]} {money(vals[years[0]])}; {years[1]} {money(vals[years[1]])}; variación {d:+,.1f} millones"+(f" ({pct:+.2f}%)." if pct is not None else "."))
                return f"Comparación de IVA, {months[0].capitalize()}: " + " ".join(details) + " Las categorías se reportan por separado."
            d=grouped[years[1]]-grouped[years[0]]; pct=d/grouped[years[0]]*100 if grouped[years[0]] else None
            return (f"Comparación de {labels[0]}, {months[0].capitalize()}: {years[0]} {money(grouped[years[0]])}; "
                    f"{years[1]} {money(grouped[years[1]])}. Diferencia: {d:+,.1f} millones"+(f" ({pct:+.2f}%)." if pct is not None else ".")+(" El dato de 2026 es parcial/preliminar." if 2026 in years else ""))
        # Use the prepared split for standard income-tax / VAT totals where available.
        if "renta" in qnorm and not any(x in qnorm for x in ("cuota","retencion")): key="Renta y complementarios"
        elif "iva" in qnorm and "externo" in qnorm: key="IVA actividad externa"
        elif "iva" in qnorm and "interno" in qnorm: key="IVA actividad interna"
        elif "iva" in qnorm: key="IVA total (interno + externo)"
        else: key=None
        values={}
        if key:
            compare_rows=load(ROOT/"results/annual_comparison_2024_2025.csv")
            values={int(r["year"]):float(r["value_millions"]) for r in compare_rows if r["tax"]==key and int(r["year"]) in years}
            label=key
            if not all(y in values for y in years):
                annual_rows=load(ANNUAL)
                source_tax={"Renta y complementarios":"Renta y complementarios /1","IVA actividad interna":"IVA /4","IVA actividad externa":"IVA"}
                if key=="IVA total (interno + externo)":
                    values={y:sum(float(r["value_millions"]) for r in annual_rows if int(r["year"])==y and r["tax"] in {"IVA /4","IVA"}) for y in years}
                elif key in source_tax:
                    source=source_tax[key]
                    values={int(r["year"]):float(r["value_millions"]) for r in annual_rows if r["tax"]==source and int(r["year"]) in years}
        else:
            annual_rows=load(ANNUAL)
            if "renta" in qnorm and "cuota" in qnorm: category="Renta cuotas/2"
            elif "renta" in qnorm and "retencion" in qnorm: category="Retención en la fuente a título de renta /3"
            else: category=find_category(qnorm,{r["tax"] for r in annual_rows})
            values={int(r["year"]):float(r["value_millions"]) for r in annual_rows if r["tax"]==category and int(r["year"]) in years}
            label=category
        if not all(y in values for y in years):
            return f"No pude comparar {label or 'ese impuesto'} para ambos años en los datos preparados. Para IVA desglosado, la comparación anual está disponible para 2024 y 2025."
        delta=values[years[1]]-values[years[0]]; pct=delta/values[years[0]]*100 if values[years[0]] else None
        direction="aumentó" if delta>0 else "disminuyó" if delta<0 else "no cambió"
        return (f"Comparación de {label}: {years[0]} {money(values[years[0]])}; {years[1]} {money(values[years[1]])}. "
                f"Entre {years[0]} y {years[1]} {direction} {abs(delta):,.1f} millones"+(f" ({pct:+.2f}%)." if pct is not None else ".")+(" El dato de 2026 es parcial/preliminar y no representa un año completo." if 2026 in years else ""))
    if not asks_monthly and "iva" in qnorm and "interno" not in qnorm and "externo" not in qnorm:
        annual_rows=load(ANNUAL)
        iva_parts={label:next((float(r["value_millions"]) for r in annual_rows if int(r["year"])==year and r["tax"]==source),None) for label,source in (("IVA interno","IVA /4"),("IVA externo","IVA"))}
        if all(v is not None for v in iva_parts.values()):
            total=iva_parts["IVA interno"]+iva_parts["IVA externo"]
            return f"IVA total en {year}: {money(total)} (interno: {money(iva_parts['IVA interno'])}; externo: {money(iva_parts['IVA externo'])})."+(" Año parcial/preliminar." if year==2026 else "")
    if not asks_monthly and year in (2024, 2025) and ("iva" in q or "renta" in q) and not any(x in q for x in ("cuota", "declaracion", "retencion")):
        with (ROOT/"results/annual_comparison_2024_2025.csv").open(encoding="utf-8-sig",newline="") as f: annual_compare=list(csv.DictReader(f))
        key="IVA actividad externa" if "externo" in q else "IVA actividad interna" if "iva" in q and "interno" in q else "IVA total (interno + externo)" if "iva" in q else "Renta y complementarios" if "renta" in q else None
        if key:
            hit=next((r for r in annual_compare if int(r["year"])==year and r["tax"]==key),None)
            if hit: return f"{key} en {year}: {money(float(hit['value_millions']))}. Fuente: comparación anual derivada de los archivos DIAN preparados."
    if any(w in q for w in ("seccional", "territorial", "departamento", "ciudad", "región")):
        rows = [r for r in load(TERRITORIAL) if int(r["year"]) == year]
        if not rows:
            return f"No hay observaciones territoriales para {year}."
        names = sorted({r["seccional"] for r in rows})
        if "renta" in q: tax = "renta"
        elif "iva" in q: tax = "iva"
        else: tax = None
        groups = {}
        for r in rows:
            label=r["tax"].lower()
            if tax is None:
                if r["tax"] != "TOTAL **": continue
            elif tax == "renta":
                if "RENTA CUOTAS" not in r["tax"] and "RETENCIONES" not in r["tax"]: continue
            elif tax == "iva":
                if "IVA" not in r["tax"]: continue
            groups[r["seccional"]] = groups.get(r["seccional"], 0.0) + float(r["value_millions"])
        ranking = sorted(groups.items(), key=lambda x:x[1], reverse=True)
        if not ranking: return f"No encontré datos territoriales para {year} y el filtro indicado."
        top = "; ".join(f"{n}: {money(v)}" for n,v in ranking[:5])
        return (f"En {year}, las mayores cifras publicadas por dirección seccional son: {top}. "
                "La seccional es una unidad administrativa DIAN; no equivale necesariamente a la ciudad donde se generó el pago."
                + (f" Seccionales disponibles: {len(names)}." if not any(w in q for w in ("top", "mayor", "más", "ranking")) else ""))
    # Una consulta mensual de IVA sin especificar interno/externo debe mostrar
    # ambos componentes y su suma, tanto para un mes concreto como para la serie.
    if asks_monthly and "iva" in qnorm and "interno" not in qnorm and "externo" not in qnorm and len(year_matches)<2:
        monthly_rows=load(MONTHLY)
        available={r["month"].lower() for r in monthly_rows if int(r["year"])==year}
        requested=[m for m in MONTHS if m in qnorm]
        target_months=[m for m in requested if m in available] if requested else [m for m in MONTHS if m in available]
        if not target_months:
            return f"No hay meses publicados de IVA para {year}."
        output=[]
        for mon in target_months:
            parts={r["tax"]:float(r["value_millions"]) for r in monthly_rows
                   if int(r["year"])==year and r["month"].lower()==mon and r["tax"] in {"IVA interno","20. IVA Externo"}}
            if not parts:
                continue
            total=sum(parts.values())
            detail="; ".join(f"{'IVA externo' if name=='20. IVA Externo' else name}: {money(value)}" for name,value in parts.items())
            output.append(f"{mon.capitalize()}: IVA total {money(total)} ({detail})")
        if output:
            return "IVA mensual en "+str(year)+": "+". ".join(output)+(". Año parcial/preliminar." if year==2026 else ".")
    rows=load(MONTHLY if any(m in q for m in MONTHS) or "mensual" in q else ANNUAL)
    tax = "IVA interno" if "iva" in q and "interno" in q else "IVA externo" if "iva" in q and "externo" in q else "Renta total" if "renta" in q and not any(x in q for x in ("cuota", "declaracion", "retencion")) else None
    iva_both = "iva" in q and tax is None and "month" in rows[0]
    if tax is None and not iva_both:
        tax=find_category(q,{r["tax"] for r in rows})
    matches=[]
    for r in rows:
        if int(r["year"]) != year: continue
        if iva_both and "iva" not in r["tax"].lower(): continue
        if tax and r["tax"] != tax:
            if "month" in r:
                label=r["tax"].lower()
                if tax == "IVA externo" and "iva externo" in label: pass
                else: continue
            else:
                # Annual DIAN categories use different published labels than the monthly table.
                if tax == "Renta total":
                    if "renta y complementarios" not in r["tax"].lower(): continue
                elif tax.startswith("IVA"):
                    expected="iva" if tax=="IVA externo" else "iva /4"
                    if r["tax"].lower() != expected: continue
                else:
                    continue
        if any(m in q for m in MONTHS) and r.get("month", "").lower() not in q: continue
        matches.append(r)
    if not matches:
        return f"No encontré una fila exacta para {year} con esos filtros. Puedes consultar renta total, IVA interno/externo, un mes o un ranking seccional."
    if len(matches)>1 and "month" in matches[0] and tax:
        vals=sorted(((r["month"],float(r["value_millions"])) for r in matches),key=lambda x:MONTHS[x[0].lower()])
        return f"{tax} en {year}: " + "; ".join(f"{m}: {money(v)}" for m,v in vals) + (" (año parcial)." if year==2026 else "")
    if len(matches)>1 and iva_both:
        return f"IVA en {matches[0]['month']} {year}: " + "; ".join(f"{r['tax']}: {money(float(r['value_millions']))}" for r in matches) + ". Categorías reportadas por separado por la DIAN."
    if len(matches)>1:
        ranked=sorted(matches,key=lambda r:float(r["value_millions"]),reverse=True)[:10]
        if "month" in ranked[0]:
            return f"Mayores categorías reportadas para {ranked[0]['month']} {year}: " + "; ".join(f"{r['tax']}: {money(float(r['value_millions']))}" for r in ranked) + ". No sumes filas de subtotales y componentes entre sí."
        return f"Mayores categorías reportadas en {year}: " + "; ".join(f"{r['tax']}: {money(float(r['value_millions']))}" for r in ranked) + ". No sumes filas de subtotales y componentes entre sí."
    if "month" in matches[0]:
        return f"{matches[0]['tax']} en {matches[0]['month']} {year}: {money(float(matches[0]['value_millions']))}" + (" (mes parcial)." if year==2026 else "")
    return f"{tax or matches[0]['tax']} en {year}: {money(float(matches[0]['value_millions']))}." + (" Dato parcial/preliminar." if year==2026 else "")

def main():
    for stream in (sys.stdin,sys.stdout):
        try: stream.reconfigure(encoding="utf-8",errors="replace")
        except (AttributeError,OSError): pass
    p=argparse.ArgumentParser(description="Agente local de consulta del recaudo tributario DIAN")
    p.add_argument("pregunta", nargs="*", help="Ej.: ¿cuánto fue renta total en 2025?")
    a=p.parse_args()
    print("Explorador inteligente del recaudo tributario DIAN")
    print("Escribe 'ayuda' para ver ejemplos, categorías y comparaciones; 'seccionales disponibles' para listar oficinas DIAN.")
    while True:
        q=" ".join(a.pregunta) if a.pregunta else input("\nPregunta (o salir): ").strip()
        if q.lower() in ("salir","exit","quit"): break
        print("\n"+answer(q))
        if a.pregunta: break

if __name__ == "__main__": main()
