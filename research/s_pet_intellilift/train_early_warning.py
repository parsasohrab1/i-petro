"""Train an event-in-the-next-30-minutes model without post-onset leakage."""
from __future__ import annotations
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, balanced_accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from .train import SENSORS, STEP, SAMPLE_MINUTES, WARMUP_SAMPLES, make_features

HORIZON_MINUTES=30
HORIZON_STEPS=(HORIZON_MINUTES+SAMPLE_MINUTES-1)//SAMPLE_MINUTES
THRESHOLDS=(0.3,0.5,0.7,0.9)


def load_early_warning_rows(root: Path):
    xs=[]; ys=[]; groups=[]; records=[]
    for path in sorted(root.glob("[0-9]/WELL-*.parquet")):
        event_type=int(path.parent.name)
        frame=pd.read_parquet(path,columns=SENSORS+["class"])
        x=make_features(frame)
        raw=pd.to_numeric(frame["class"],errors="coerce").iloc[::STEP].fillna(-1).to_numpy(dtype=int)
        n=min(len(x),len(raw)); x=x.iloc[:n]; raw=raw[:n]
        # The first 30 minutes form the baseline warm-up. Exclude instances
        # where an event is already labelled during that baseline period.
        if n<=WARMUP_SAMPLES or np.any(raw[:WARMUP_SAMPLES]>0):
            continue
        idx=np.arange(n)
        if event_type==0:
            mask=(idx>=WARMUP_SAMPLES)&(raw>=0)
            target=np.zeros(n,dtype=int)
            onset=None
        else:
            hits=np.flatnonzero(raw>0)
            if not len(hits) or hits[0]<=WARMUP_SAMPLES:
                continue
            onset=int(hits[0])
            mask=(idx>=WARMUP_SAMPLES)&(idx<onset)&(raw>=0)
            target=((onset-idx)>0)&((onset-idx)<=HORIZON_STEPS)
            target=target.astype(int)
        if not mask.any():
            continue
        selected=x.loc[mask].reset_index(drop=True)
        selected_y=target[mask]
        xs.append(selected); ys.extend(selected_y.tolist())
        well=path.name.split("_")[0]
        groups.extend([well]*len(selected))
        positive_rows=int(selected_y.sum())
        positive_positions=np.flatnonzero(selected_y)
        positive_start=int(positive_positions[0]) if len(positive_positions) else int(len(selected))
        records.append({"file":path.name,"event_type":event_type,"well":well,
            "rows":int(len(selected)),"positive_rows":positive_rows,
            "negative_rows":int(len(selected)-positive_rows),
            "positive_start":positive_start if event_type else None})
    if not xs:
        raise ValueError("No eligible pre-event or normal samples were found.")
    return pd.concat(xs,ignore_index=True),np.asarray(ys,dtype=int),np.asarray(groups),records


def _metric(y,p,t):
    pred=p>=t
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {"threshold":float(t),"precision":float(precision_score(y,pred,zero_division=0)),
        "recall":float(recall_score(y,pred,zero_division=0)),"f1":float(f1_score(y,pred,zero_division=0)),
        "balanced_accuracy":float(balanced_accuracy_score(y,pred)),
        "false_positive_rate":float(fp/(fp+tn)) if fp+tn else None,
        "tp":int(tp),"fp":int(fp),"tn":int(tn),"fn":int(fn)}


def _instance_metrics(records,prob,threshold):
    pos=0; events=0; event_detected=0; normals=0; normal_alarm=0; prewindow_alarm=0
    by_class={}
    for rec in records:
        p=prob[pos:pos+rec["rows"]]; pos+=rec["rows"]
        if rec["event_type"]==0:
            normals+=1; normal_alarm+=int(np.any(p>=threshold)); continue
        events+=1
        start=rec["positive_start"]
        if rec["positive_rows"] and np.any(p[start:]>=threshold):
            event_detected+=1
            by_class.setdefault(str(rec["event_type"]),{"instances":0,"detected":0})
        a=by_class.setdefault(str(rec["event_type"]),{"instances":0,"detected":0})
        a["instances"]+=1
        if rec["positive_rows"] and np.any(p[start:]>=threshold):
            a["detected"]+=1
        if start and np.any(p[:start]>=threshold):
            prewindow_alarm+=1
    return {"threshold":threshold,"event_instances":events,"event_detection_rate":float(event_detected/events) if events else None,
        "normal_instances":normals,"normal_instance_false_alarm_rate":float(normal_alarm/normals) if normals else None,
        "event_instances_with_alarm_before_horizon":int(prewindow_alarm),
        "by_event_class":{k:{"instances":v["instances"],"detected":v["detected"],
            "detection_rate":float(v["detected"]/v["instances"])} for k,v in by_class.items()}}


def run(root: Path,artifact_dir: Path):
    X,y,groups,records=load_early_warning_rows(root)
    splitter=GroupKFold(n_splits=min(5,len(np.unique(groups))))
    oof=np.full(len(y),np.nan); folds=[]
    for fold,(tr,te) in enumerate(splitter.split(X,y,groups),1):
        counts=np.bincount(y[tr],minlength=2).astype(float)
        weights=len(tr)/(2*np.maximum(counts,1))
        model=HistGradientBoostingClassifier(max_iter=150,learning_rate=0.07,
            max_leaf_nodes=15,l2_regularization=2.0,random_state=20261227)
        model.fit(X.iloc[tr],y[tr],sample_weight=weights[y[tr]])
        oof[te]=model.predict_proba(X.iloc[te])[:,1]
        folds.append({"fold":fold,"train_wells":sorted(set(groups[tr])),
            "test_wells":sorted(set(groups[te])),"train_rows":int(len(tr)),"test_rows":int(len(te))})
    valid=np.isfinite(oof); yy=y[valid]; pp=oof[valid]
    result={"dataset":"Petrobras 3W Dataset 2.0.0",
      "target":"an undesirable event onset within the next 30 minutes",
      "scope":{"rows":int(len(y)),"positive_rows":int(y.sum()),"positive_prevalence":float(y.mean()),
        "event_instances":sum(r["event_type"]>0 for r in records),
        "normal_instances":sum(r["event_type"]==0 for r in records),
        "wells":int(len(np.unique(groups))),"warmup_samples":WARMUP_SAMPLES,
        "sampling_seconds":STEP,"horizon_steps":HORIZON_STEPS},
      "validation":{"scheme":"5-fold GroupKFold by physical well","folds":folds},
      "metrics":{"average_precision":float(average_precision_score(yy,pp)),
        "roc_auc":float(roc_auc_score(yy,pp)) if len(np.unique(yy))==2 else None,
        "thresholds":[_metric(yy,pp,t) for t in THRESHOLDS],
        "instance_level":{str(t):_instance_metrics(records,oof[valid],t) for t in (0.5,0.7)}},
      "limitations":["Only samples before the annotated event onset are used; post-onset rows are excluded.",
        "The first 30 minutes are baseline warm-up and excluded from scoring.",
        "A 30-minute forecast horizon is a research target, not a maintenance guarantee.",
        "Cross-well retrospective validation is not a chronological customer-site pilot."]}
    counts=np.bincount(y,minlength=2).astype(float); weights=len(y)/(2*np.maximum(counts,1))
    final=HistGradientBoostingClassifier(max_iter=150,learning_rate=0.07,
        max_leaf_nodes=15,l2_regularization=2.0,random_state=20261227)
    final.fit(X,y,sample_weight=weights[y])
    artifact_dir.mkdir(parents=True,exist_ok=True)
    joblib.dump({"model":final,"features":list(X.columns),"sensors":SENSORS,
        "sampling_seconds":STEP,"baseline_warmup_samples":WARMUP_SAMPLES,"forecast_horizon_minutes":30,
        "dataset_version":"Petrobras 3W 2.0.0","source_commit":"ecf94f62529355e07c358bac51edea903ebaa694",
        "data_license":"CC BY 4.0","operational_approval":False},
        artifact_dir/"intellilift_early_warning_model.joblib")
    artifact_dir.joinpath("early_warning_results.json").write_text(
        json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return result


if __name__=="__main__":
    root=Path("research-data/intellilift/petrobras-3w-v2.0.0/dataset")
    result=run(root,Path("research-data/intellilift"))
    print(json.dumps(result,indent=2,ensure_ascii=False)[:12000])
