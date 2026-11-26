"""Evaluación cronológica con tuning y cinco repeticiones de anomalías sintéticas."""
from pathlib import Path
import csv, json, math, random, shutil, statistics
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

ROOT=Path(__file__).resolve().parents[1]
EXPERIMENTS=ROOT/"experiments"
SEED=42
TAXES={"Renta total","IVA interno"}
MONTHS={"Enero":1,"Febrero":2,"Marzo":3,"Abril":4,"Mayo":5,"Junio":6,"Julio":7,"Agosto":8,"Septiembre":9,"Octubre":10,"Noviembre":11,"Diciembre":12}

def load_points():
    with (ROOT/"data/processed/recaudo_mensual_nacional.csv").open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    grouped={}
    for r in rows:
        if r["tax"] in TAXES and int(r["year"])<=2025:
            grouped.setdefault((r["tax"],MONTHS[r["month"]]),[]).append((int(r["year"]),float(r["value_millions"]),r["month"]))
    points=[]
    for (tax,_),seq in grouped.items():
        seq.sort(); hist=[]
        for year,value,label in seq:
            if len(hist)>=6:
                h=[x[1] for x in hist]; med=statistics.median(h); mad=statistics.median(abs(x-med) for x in h); scale=1.4826*mad
                z=(value-med)/scale if scale else (0. if value==med else math.copysign(1e6,value-med)); prev=hist[-1][1]
                features=[math.log1p(max(0,value)),math.log1p(abs(z)),math.log1p(max(0,value/med if med else 1)),math.log1p(max(.0001,value/prev if prev else 1))]
                points.append({"year":year,"month":label,"tax":tax,"value":value,"median":med,"scale":scale or 1.,"z":z,"previous_value":prev,"features":features})
            hist.append((year,value,label))
    return points

def synthetic(rows,seed,fraction=.15):
    rng=random.Random(seed); out=[]; n=max(1,int(len(rows)*fraction)); injected=set(rng.sample(range(len(rows)),n))
    for i,r in enumerate(rows):
        x=dict(r); x["label"]=int(i in injected)
        if i in injected:
            factor=rng.choice([.18,.28,2.5,4.,7.]); x["injection_factor"]=factor; x["value"]=r["value"]*factor
            x["z"]=(x["value"]-r["median"])/r["scale"]; ratio=x["value"]/r["median"] if r["median"] else 0.; yoy=x["value"]/r["previous_value"] if r["previous_value"] else 1.
            x["features"]=[math.log1p(max(0,x["value"])),math.log1p(abs(x["z"])),math.log1p(max(0,ratio)),math.log1p(max(.0001,yoy))]
        out.append(x)
    return out

def metrics(y,pred,scores):
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {"precision":round(float(precision_score(y,pred,zero_division=0)),4),"recall":round(float(recall_score(y,pred,zero_division=0)),4),"f1":round(float(f1_score(y,pred,zero_division=0)),4),"roc_auc":round(float(roc_auc_score(y,scores)),4),"confusion_matrix":{"tn":int(tn),"fp":int(fp),"fn":int(fn),"tp":int(tp)}}

def main():
    points=load_points(); train=[r for r in points if r["year"]<=2017]; val0=[r for r in points if 2018<=r["year"]<=2021]; test0=[r for r in points if 2022<=r["year"]<=2025]
    val=synthetic(val0,SEED+1,.15); yv=np.array([r["label"] for r in val]); zv=np.array([abs(r["z"]) for r in val])
    # Protocol: tune thresholds/hyperparameters on validation only; held-out years never affect selection.
    base_grid=np.arange(2.,10.01,.25); base_t=float(max(base_grid,key=lambda t:f1_score(yv,(zv>=t).astype(int),zero_division=0)))
    xtrain=np.array([r["features"] for r in train]); xval=np.array([r["features"] for r in val])
    trials=[]; best=None
    for n_est in (100,300,500):
        for max_samples in ("auto",.75):
            for max_features in (.75,1.0):
                model=IsolationForest(n_estimators=n_est,random_state=SEED,contamination="auto",max_samples=max_samples,max_features=max_features)
                model.fit(xtrain); sv=-model.score_samples(xval)
                cut=float(max(np.linspace(float(sv.min()),float(sv.max()),300),key=lambda c:f1_score(yv,(sv>=c).astype(int),zero_division=0)))
                pv=(sv>=cut).astype(int); trial={"n_estimators":n_est,"max_samples":max_samples,"max_features":max_features,"validation_cutoff":cut,"validation_f1":float(f1_score(yv,pv,zero_division=0)),"validation_precision":float(precision_score(yv,pv,zero_division=0)),"validation_recall":float(recall_score(yv,pv,zero_division=0))}
                trials.append(trial)
                if best is None or (trial["validation_f1"],trial["validation_precision"],-trial["validation_cutoff"])>(best[0]["validation_f1"],best[0]["validation_precision"],-best[0]["validation_cutoff"]): best=(trial,model)
    params,model=best; cutoff=params["validation_cutoff"]; model.fit(xtrain)
    EXPERIMENTS.mkdir(exist_ok=True)
    with (EXPERIMENTS/"if_hyperparameter_search.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(trials[0])); w.writeheader(); w.writerows(sorted(trials,key=lambda x:x["validation_f1"],reverse=True))

    repetitions=[]; errors=[]
    for rep,seed in enumerate(range(100,105),start=1):
        current=synthetic(test0,seed,.15); yt=np.array([r["label"] for r in current]); zt=np.array([abs(r["z"]) for r in current]); st=-model.score_samples(np.array([r["features"] for r in current]))
        pb=(zt>=base_t).astype(int); pi=(st>=cutoff).astype(int)
        repetitions.append({"rep":rep,"seed":seed,"rows":len(current),"baseline":metrics(yt,pb,zt),"isolation_forest":metrics(yt,pi,st),"rows_data":current,"y":yt,"zb":zt,"si":st,"pb":pb,"pi":pi})
        for i,r in enumerate(current):
            for name,pred,score in (("robust_baseline",pb,zt),("isolation_forest",pi,st)):
                if pred[i]==yt[i]: continue
                kind="false_positive" if pred[i]==0 else "false_negative"
                if kind=="false_positive" and name=="robust_baseline": why="Dato real no inyectado cruzó el corte; MAD baja o cambio de nivel/calendario puede producir la señal. Verificar con fuente y vencimientos."
                elif kind=="false_positive": why="Dato real no inyectado quedó aislado por el perfil multivariable; revisar tendencia y mes comparable."
                elif name=="robust_baseline": why="La magnitud sintética quedó bajo el umbral de puntuación robusta para este mes; revisar historia corta y escala inyectada."
                else: why="El score del evento sintético quedó bajo el corte elegido en validación; revisar sensibilidad para este impuesto y mes."
                errors.append({"repetition":rep,"seed":seed,"model":name,"year":r["year"],"month":r["month"],"tax":r["tax"],"truth_synthetic":int(yt[i]),"prediction":int(pred[i]),"error_type":kind,"injection_factor":r.get("injection_factor",""),"observed_value_millions":round(float(r["value"]),3),"robust_z":round(float(r["z"]),4),"score":round(float(score[i]),6),"hypothesis":why})
    all_y=np.concatenate([r["y"] for r in repetitions]); all_z=np.concatenate([r["zb"] for r in repetitions]); all_s=np.concatenate([r["si"] for r in repetitions]); all_pb=np.concatenate([r["pb"] for r in repetitions]); all_pi=np.concatenate([r["pi"] for r in repetitions])
    pooled_base=metrics(all_y,all_pb,all_z); pooled_if=metrics(all_y,all_pi,all_s)
    summary={"seed":SEED,"target":"Synthetic anomalies only; there are no official DIAN labels.","split":{"train":"2006-2017","validation":"2018-2021","test":"2022-2025","train_rows":len(train),"validation_rows":len(val),"test_rows_per_run":len(test0)},"protocol":{"validation_injected_fraction":.15,"test_injected_fraction":.15,"multipliers":[.18,.28,2.5,4.,7.],"repetitions":len(repetitions),"test_seeds":[r["seed"] for r in repetitions],"pooled_test_rows":len(all_y),"success_target_declared_for_final_sweep":{"F1_at_least":.60,"AUC_ROC_at_least":.75}},"baseline":{"method":"same month historical median/MAD, prior years only","validation_tuned_threshold_abs_z":round(base_t,2),"pooled_test":pooled_base},"isolation_forest":{"features":["log value","log absolute robust z","log ratio to historical median","log year-over-year ratio"],"search_space":{"n_estimators":[100,300,500],"max_samples":["auto",.75],"max_features":[.75,1.0]},"selected_parameters":{"n_estimators":params["n_estimators"],"max_samples":params["max_samples"],"max_features":params["max_features"],"random_state":SEED},"validation_score_cutoff":round(cutoff,7),"validation_f1":round(params["validation_f1"],4),"pooled_test":pooled_if},"per_repetition":[{k:v for k,v in r.items() if k in ("rep","seed","rows","baseline","isolation_forest")} for r in repetitions]}
    # Pooled subgroup metrics by tax; records repeat because each injection seed is a separate simulated run.
    test_tax=[r["tax"] for rep in repetitions for r in rep["rows_data"]]; subgroup={}
    for tax in sorted(set(test_tax)):
        ix=np.array([i for i,x in enumerate(test_tax) if x==tax]); subgroup[tax]={"n_across_repetitions":len(ix),"baseline":metrics(all_y[ix],all_pb[ix],all_z[ix]),"isolation_forest":metrics(all_y[ix],all_pi[ix],all_s[ix])}
    summary["subgroup_by_tax"]=subgroup
    errors.sort(key=lambda x:(x["repetition"],x["model"],x["error_type"],x["year"],x["month"]))
    with (ROOT/"results/synthetic_error_audit.csv").open("w",encoding="utf-8-sig",newline="") as f:
        fields=list(errors[0]) if errors else ["repetition","seed","model","year","month","tax","truth_synthetic","prediction","error_type","injection_factor","observed_value_millions","robust_z","score","hypothesis"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(errors)
    (ROOT/"results/evaluation_metrics.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    shutil.copy2(ROOT/"results/evaluation_metrics.json",EXPERIMENTS/"evaluation_metrics.json");shutil.copy2(ROOT/"results/synthetic_error_audit.csv",EXPERIMENTS/"synthetic_error_audit.csv")
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
