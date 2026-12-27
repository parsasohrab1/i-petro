"""Group-aware event detection benchmark on the locally available Petrobras 3W subset."""
from __future__ import annotations
import json, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, balanced_accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline

SENSORS = [
 "ABER-CKGL","ABER-CKP","ESTADO-DHSV","ESTADO-M1","ESTADO-M2","ESTADO-PXO",
 "ESTADO-SDV-GL","ESTADO-SDV-P","ESTADO-W1","ESTADO-W2","ESTADO-XO","P-ANULAR",
 "P-JUS-BS","P-JUS-CKGL","P-JUS-CKP","P-MON-CKGL","P-MON-CKP","P-MON-SDV-P",
 "P-PDG","PT-P","P-TPT","QBS","QGL","T-JUS-CKP","T-MON-CKP","T-PDG","T-TPT"
]
STEP=180  # one sample every 3 minutes from source 1 Hz
SAMPLE_MINUTES=STEP//60
WARMUP_MINUTES=30
WARMUP_SAMPLES=(WARMUP_MINUTES+SAMPLE_MINUTES-1)//SAMPLE_MINUTES
DELTA5_STEPS=max(1,round(5/SAMPLE_MINUTES))
DELTA15_STEPS=max(1,round(15/SAMPLE_MINUTES))
WINDOW5=max(1,round(5/SAMPLE_MINUTES))
WINDOW15=max(1,round(15/SAMPLE_MINUTES))
THRESHOLDS=(0.3,0.5,0.7,0.9)

def make_features(frame):
 d=frame.iloc[::STEP]
 x=d[SENSORS].astype(float).replace([np.inf,-np.inf],np.nan)
 # Physically impossible values are converted to missing using the dataset's SI/unit conventions.
 for col in SENSORS:
  if col.startswith("ESTADO-"):
   x[col]=x[col].where(x[col].between(0,1))
  elif col.startswith("ABER-"):
   x[col]=x[col].where(x[col].between(0,100))
  elif col.startswith("P-") or col=="PT-P":
   x[col]=x[col].where(x[col].between(0,1e9))
  elif col.startswith("Q"):
   x[col]=x[col].where(x[col].between(0,10))
  elif col.startswith("T-"):
   x[col]=x[col].where(x[col].between(-100,300))
 # The first 30 minutes are an unsupervised baseline warm-up.
 # Their labels are not used to construct features; they are excluded from scoring.
 base=x.iloc[:WARMUP_SAMPLES].copy()
 med=base.median()
 mad=(base-med).abs().median()
 scale=(1.4826*mad).where(mad>1e-12,base.abs().median()*0.01+1e-6)
 out={}
 for col in SENSORS:
  s=x[col]
  out[col+"__level"]=s
  out[col+"__robust_z"]=((s-med[col])/scale[col]).clip(-1e6,1e6)
  out[col+"__delta5m"]=s-s.shift(DELTA5_STEPS)
  out[col+"__delta15m"]=s-s.shift(DELTA15_STEPS)
  out[col+"__median5m"]=s.rolling(WINDOW5,min_periods=1).median()
  out[col+"__median15m"]=s.rolling(WINDOW15,min_periods=1).median()
  out[col+"__std5m"]=s.rolling(WINDOW5,min_periods=2).std()
  out[col+"__missing"]=s.isna().astype(float)
 if {"QGL","ABER-CKGL"}.issubset(x.columns):
  out["QGL_per_GLCK_opening"]=x["QGL"]/x["ABER-CKGL"].replace(0,np.nan)
 if {"P-PDG","P-TPT"}.issubset(x.columns):
  out["PDG_minus_TPT"]=x["P-PDG"]-x["P-TPT"]
 if {"P-MON-CKP","P-JUS-CKP"}.issubset(x.columns):
  out["production_choke_dp"]=x["P-MON-CKP"]-x["P-JUS-CKP"]
 return pd.DataFrame(out).replace([np.inf,-np.inf],np.nan).clip(-1e12,1e12).astype(np.float32).reset_index(drop=True)

def load_samples(root):
 files=sorted(root.glob("[0-9]/WELL-*.parquet"))
 if not files: raise FileNotFoundError("No real WELL Parquet instances found under "+str(root))
 xs=[]; ys=[]; groups=[]; records=[]
 for path in files:
  frame=pd.read_parquet(path,columns=SENSORS+["class"])
  feat=make_features(frame)
  raw=pd.to_numeric(frame["class"],errors="coerce").iloc[::STEP]
  y=raw.fillna(-1).to_numpy(dtype=int)
  well=path.name.split("_")[0]
  n=min(len(feat),len(y)); feat=feat.iloc[:n]; y=y[:n]
  baseline_clean=(n>=WARMUP_SAMPLES and not np.any(y[:WARMUP_SAMPLES]>0))
  known=(y>=0) & (np.arange(n)>=WARMUP_SAMPLES) if baseline_clean else np.zeros(n,dtype=bool)
  xs.append(feat.loc[known]); ys.append((y[known]>0).astype(int))
  groups.extend([well]*int(known.sum()))
  onset=int(np.flatnonzero(y>0)[0]) if np.any(y>0) else None
  onset_known=int(np.sum(known[:onset])) if onset is not None else None
  records.append({"file":path.name,"instance_class":int(path.parent.name),"well":well,
                  "rows_sampled":int(n),"known_rows":int(known.sum()),
                  "baseline_eligible":bool(baseline_clean),"onset_sample":onset,
                  "onset_sample_known":onset_known})
 return pd.concat(xs,ignore_index=True),np.concatenate(ys),np.asarray(groups),records

def metric(y,p,t):
 pred=p>=t
 tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
 return {"threshold":float(t),"precision":float(precision_score(y,pred,zero_division=0)),
         "recall":float(recall_score(y,pred,zero_division=0)),"f1":float(f1_score(y,pred,zero_division=0)),
         "balanced_accuracy":float(balanced_accuracy_score(y,pred)),
         "specificity":float(tn/(tn+fp)) if tn+fp else None,
         "false_positive_rate":float(fp/(tn+fp)) if tn+fp else None,
         "tp":int(tp),"fp":int(fp),"tn":int(tn),"fn":int(fn)}

def event_metrics(records,probs,threshold=0.5):
 out={"threshold":threshold,"by_instance_class":{},"normal_instance_false_alarm_rate":None}
 pos=0; normal_alarm=0; normal_n=0; stats={}
 for rec in records:
  n=rec["known_rows"]; p=probs[pos:pos+n]; pos+=n
  if not len(p): continue
  p=np.nan_to_num(p,nan=-1.0)
  if rec["instance_class"]==0:
   normal_n+=1; normal_alarm+=int(np.any(p>=threshold)); continue
  c=str(rec["instance_class"])
  a=stats.setdefault(c,{"instances":0,"detected_after_onset":0,"possible_pre_onset_alert":0})
  a["instances"]+=1
  onset=rec.get("onset_sample_known")
  if onset is None: continue
  if np.any(p[onset:]>=threshold): a["detected_after_onset"]+=1
  if np.any(p[:onset]>=threshold): a["possible_pre_onset_alert"]+=1
 out["normal_instances"]=normal_n
 out["normal_instance_false_alarm_rate"]=float(normal_alarm/normal_n) if normal_n else None
 for c,a in stats.items():
  out["by_instance_class"][c]={**a,
   "detection_rate_after_onset":float(a["detected_after_onset"]/a["instances"]),
   "possible_pre_onset_alert_rate":float(a["possible_pre_onset_alert"]/a["instances"])}
 return out

def run(root,out_dir):
 X,y,groups,records=load_samples(root)
 if len(np.unique(y))<2: raise ValueError("Both normal and event-labelled rows are required")
 splitter=GroupKFold(n_splits=min(5,len(np.unique(groups))))
 models={
  "extra_trees":Pipeline([("imputer",SimpleImputer(strategy="constant",fill_value=0,add_indicator=True,keep_empty_features=True)),
   ("model",ExtraTreesClassifier(n_estimators=100,max_features="sqrt",max_depth=14,min_samples_leaf=10,
    class_weight="balanced_subsample",n_jobs=4,random_state=20261227))]),
  "hist_gradient_boosting":HistGradientBoostingClassifier(max_iter=150,learning_rate=0.07,
   max_leaf_nodes=15,l2_regularization=2.0,random_state=20261227)
 }
 outputs={}; folds=[]
 for name,model in models.items():
  oof=np.full(len(y),np.nan)
  for fold,(tr,te) in enumerate(splitter.split(X,y,groups),1):
   if len(np.unique(y[tr]))<2: continue
   if name=="hist_gradient_boosting":
    counts=np.bincount(y[tr],minlength=2).astype(float)
    weights=len(tr)/(2*np.maximum(counts,1))
    model.fit(X.iloc[tr],y[tr],sample_weight=weights[y[tr]])
   else: model.fit(X.iloc[tr],y[tr])
   oof[te]=model.predict_proba(X.iloc[te])[:,1]
   folds.append({"model":name,"fold":fold,"train_wells":sorted(set(groups[tr])),
    "test_wells":sorted(set(groups[te])),"train_rows":int(len(tr)),"test_rows":int(len(te))})
  valid=np.isfinite(oof); yy=y[valid]; pp=oof[valid]
  outputs[name]={"oof":oof,"average_precision":float(average_precision_score(yy,pp)),
   "roc_auc":float(roc_auc_score(yy,pp)) if len(np.unique(yy))==2 else None,
   "threshold_metrics":[metric(yy,pp,t) for t in THRESHOLDS]}
 best_name=max(outputs,key=lambda n:outputs[n]["average_precision"])
 summary={"dataset":{"path":"research-data/intellilift/petrobras-3w-v2.0.0/dataset","files":len(records),"wells":int(len(np.unique(groups))),
  "sampled_known_rows":int(len(y)),"normal_rows":int((y==0).sum()),"event_rows":int((y==1).sum()),
  "event_prevalence":float(y.mean()),"instance_classes":{str(c):sum(r["instance_class"]==c for r in records) for c in range(10)},
  "sampling":"one row every 3 minutes from source 1 Hz; first 30 minutes are baseline warm-up and excluded; unknown labels excluded",
  "baseline_eligible_instances":int(sum(r["baseline_eligible"] for r in records)),
  "baseline_ineligible_instances":int(sum(not r["baseline_eligible"] for r in records)),
  "features":int(X.shape[1]),"sensor_channels":SENSORS},
  "validation":{"scheme":"5-fold GroupKFold by physical well; no well appears in both train and test","folds":folds},
  "models":{},"selected_model":best_name,
  "limitations":["This run uses all 1,119 real WELL instances; simulated and hand-drawn cohorts are kept separate.",
   "The 3W benchmark covers offshore production/gas-lift process behaviour; it does not validate ESP or rod-pump-specific failure modes.",
   "Pre-onset rows are labelled normal; a pre-onset alert is a candidate warning, not a confirmed true positive.",
   "The first 30 minutes are unsupervised baseline warm-up and excluded from scoring.",
   "Retrospective cross-well validation is not a substitute for chronological customer-site validation."]}
 for name,obj in outputs.items():
  valid=np.isfinite(obj["oof"])
  summary["models"][name]={"average_precision":obj["average_precision"],"roc_auc":obj["roc_auc"],
   "threshold_metrics":obj["threshold_metrics"],
   "event_level_by_threshold":{str(t):event_metrics(records,obj["oof"][valid],t) for t in (0.5,0.7)}}
 final=models[best_name]
 if best_name=="hist_gradient_boosting":
  counts=np.bincount(y,minlength=2).astype(float); weights=len(y)/(2*np.maximum(counts,1))
  final.fit(X,y,sample_weight=weights[y])
 else: final.fit(X,y)
 out_dir.mkdir(parents=True,exist_ok=True)
 joblib.dump({"model":final,"features":list(X.columns),"sensors":SENSORS,
  "sampling_seconds":STEP,"baseline_warmup_samples":WARMUP_SAMPLES,"baseline_warmup_minutes":WARMUP_MINUTES,
  "positive_label":"transient_or_steady_event",
  "dataset_version":"Petrobras 3W 2.0.0","source_commit":"ecf94f62529355e07c358bac51edea903ebaa694",
  "data_license":"CC BY 4.0","watch_threshold":0.50,"review_threshold":0.70,
  "operational_approval":False,"training_wells":sorted(set(groups))},out_dir/"intellilift_event_model.joblib")
 summary["model_artifact"]="research-data/intellilift/intellilift_event_model.joblib"
 (out_dir/"ml_results.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 return summary

if __name__=="__main__":
 if len(sys.argv)<2: raise SystemExit("Usage: python -m research.s_pet_intellilift.train <dataset-root>")
 result=run(Path(sys.argv[1]),Path("research-data/intellilift"))
 print(json.dumps(result,indent=2,ensure_ascii=False)[:12000])
