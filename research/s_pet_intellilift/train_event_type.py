"""Group-aware multi-class classification of Petrobras 3W event types."""
from __future__ import annotations
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix, top_k_accuracy_score
from sklearn.model_selection import GroupKFold
from .train import SENSORS, STEP, WARMUP_SAMPLES, make_features


def _json_default(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"Not JSON serializable: {type(value).__name__}")


def load_event_rows(root: Path):
    xs=[]; ys=[]; groups=[]; instances=[]
    for path in sorted(root.glob("[0-9]/WELL-*.parquet")):
        event_type=int(path.parent.name)
        if event_type==0:
            continue
        frame=pd.read_parquet(path,columns=SENSORS+["class"])
        x=make_features(frame)
        raw=pd.to_numeric(frame["class"],errors="coerce").iloc[::STEP].fillna(-1).to_numpy(dtype=int)
        n=min(len(x),len(raw)); x=x.iloc[:n]; raw=raw[:n]
        if n<WARMUP_SAMPLES or np.any(raw[:WARMUP_SAMPLES]>0):
            continue
        mask=(raw>0) & (np.arange(n)>=WARMUP_SAMPLES)
        if not mask.any():
            continue
        # The directory is the authoritative event identity; 101-109 are transient labels.
        xs.append(x.loc[mask].reset_index(drop=True))
        ys.extend([event_type]*int(mask.sum()))
        well=path.name.split("_")[0]
        groups.extend([well]*int(mask.sum()))
        instances.append({"file":path.name,"event_type":event_type,"well":well,
                          "event_rows":int(mask.sum()),"total_sampled_rows":int(n)})
    if not xs:
        raise ValueError("No labelled event rows were found.")
    return pd.concat(xs,ignore_index=True),np.asarray(ys,dtype=int),np.asarray(groups),instances


def run(root: Path, artifact_dir: Path):
    X,y,groups,instances=load_event_rows(root)
    classes=np.arange(1,10)
    oof=np.full((len(y),len(classes)),np.nan,dtype=float)
    fold_rows=[]
    splitter=GroupKFold(n_splits=min(5,len(np.unique(groups))))
    for fold,(tr,te) in enumerate(splitter.split(X,y,groups),1):
        train_classes=np.unique(y[tr])
        if len(train_classes)<2:
            continue
        counts=np.array([(y[tr]==c).sum() for c in train_classes],dtype=float)
        weights={c:len(tr)/(len(train_classes)*max(n,1)) for c,n in zip(train_classes,counts)}
        sample_weight=np.array([weights[c] for c in y[tr]])
        model=HistGradientBoostingClassifier(max_iter=150,learning_rate=0.07,
            max_leaf_nodes=15,l2_regularization=2.0,random_state=20261227)
        model.fit(X.iloc[tr],y[tr],sample_weight=sample_weight)
        p=model.predict_proba(X.iloc[te])
        for j,c in enumerate(model.classes_):
            oof[te,int(c)-1]=p[:,j]
        fold_rows.append({"fold":fold,"train_wells":sorted(set(groups[tr])),
            "test_wells":sorted(set(groups[te])),"train_classes":train_classes.tolist(),
            "test_classes":sorted(set(y[te])),"train_rows":int(len(tr)),"test_rows":int(len(te))})
    valid=np.isfinite(oof).any(axis=1)
    probs=np.nan_to_num(oof[valid],nan=0.0)
    truth=y[valid]
    pred=classes[np.argmax(probs,axis=1)]
    top2=np.argsort(probs,axis=1)[:,-2:]
    top2_labels=classes[top2]
    per_class={}
    for c in classes:
        mask=truth==c
        if mask.any():
            per_class[str(int(c))]={"support_rows":int(mask.sum()),
                "support_wells":int(len(set(groups[valid][mask]))),
                "recall":float((pred[mask]==c).mean())}
    result={
      "dataset":"Petrobras 3W Dataset 2.0.0",
      "scope":{"event_instances":len(instances),"event_rows":int(len(y)),
        "event_types_present":sorted(set(y.tolist())),"wells":int(len(set(groups))),
        "sampling":"one row every 3 minutes from source 1 Hz; transient and steady labelled event rows only"},
      "validation":{"scheme":"5-fold GroupKFold by physical well","folds":fold_rows,
        "oof_rows":int(valid.sum()),"rows_without_oof":int((~valid).sum())},
      "metrics":{"accuracy":float(accuracy_score(truth,pred)),
        "macro_f1":float(f1_score(truth,pred,labels=sorted(set(truth)),average="macro",zero_division=0)),
        "weighted_f1":float(f1_score(truth,pred,average="weighted",zero_division=0)),
        "balanced_accuracy":float(balanced_accuracy_score(truth,pred)),
        "top2_accuracy":float(np.mean([truth[i] in top2_labels[i] for i in range(len(truth))])),
        "per_class":per_class,
        "confusion_matrix":confusion_matrix(truth,pred,labels=sorted(set(y))).tolist(),
        "confusion_labels":sorted(set(y.tolist()))},
      "limitations":["Rows from the same physical well are grouped into one fold.",
        "The model predicts event type only after an event-labelled row is present; this is not an early-warning model.",
        "Classes absent from a training fold cannot be predicted in that fold.",
        "Retrospective public-data benchmark only; not approved for autonomous intervention."]}
    final_classes=np.unique(y)
    counts=np.array([(y==c).sum() for c in final_classes],dtype=float)
    weights={c:len(y)/(len(final_classes)*max(n,1)) for c,n in zip(final_classes,counts)}
    final=HistGradientBoostingClassifier(max_iter=150,learning_rate=0.07,
        max_leaf_nodes=15,l2_regularization=2.0,random_state=20261227)
    final.fit(X,y,sample_weight=np.array([weights[c] for c in y]))
    artifact_dir.mkdir(parents=True,exist_ok=True)
    joblib.dump({"model":final,"features":list(X.columns),"sensors":SENSORS,
        "event_classes":final_classes.tolist(),"sampling_seconds":STEP,
        "baseline_warmup_samples":WARMUP_SAMPLES,
        "dataset_version":"Petrobras 3W 2.0.0","source_commit":"ecf94f62529355e07c358bac51edea903ebaa694",
        "data_license":"CC BY 4.0","operational_approval":False},
        artifact_dir/"intellilift_event_type_model.joblib")
    artifact_dir.joinpath("event_type_results.json").write_text(
        json.dumps(result,indent=2,ensure_ascii=False,default=_json_default)+"\n",encoding="utf-8")
    return result


if __name__=="__main__":
    root=Path("research-data/intellilift/petrobras-3w-v2.0.0/dataset")
    result=run(root,Path("research-data/intellilift"))
    print(json.dumps(result,indent=2,ensure_ascii=False,default=_json_default)[:12000])
