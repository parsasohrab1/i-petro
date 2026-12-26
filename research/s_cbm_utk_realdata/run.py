"""Leakage-aware condition classification baseline on the UTK-ASL System1 dataset.

Split: within each labelled condition, sort by timestamp and hold out the last
30% of unique timestamps. This avoids randomly scattering adjacent rows across
train/test, but it does not provide independent-motor generalisation.
"""
from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import joblib
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, confusion_matrix, classification_report

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "research-data/utk-asl-digital-twin/data/BentlyNevada_System1/CombinedFaults_02222025.csv"
OUT = ROOT / "research-data/utk-asl-digital-twin/model_outputs"
DROP = {"Unnamed: 0", "timestamp", "status"}


def split_by_time_per_class(df):
    train_idx, test_idx = [], []
    for label, group in df.groupby("status"):
        times = sorted(group["_time"].dropna().unique())
        if len(times) < 3:
            raise ValueError(f"Too few distinct timestamps for {label}")
        cut = max(1, min(len(times)-1, int(len(times)*0.70)))
        train_times, test_times = set(times[:cut]), set(times[cut:])
        train_idx.extend(group.index[group["_time"].isin(train_times)].tolist())
        test_idx.extend(group.index[group["_time"].isin(test_times)].tolist())
    return df.loc[train_idx].copy(), df.loc[test_idx].copy()


def evaluate(y, pred, name):
    return {
        "model": name,
        "accuracy": float(accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro")),
        "weighted_f1": float(f1_score(y, pred, average="weighted")),
        "macro_precision": float(precision_score(y, pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y, pred, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y, pred, labels=sorted(y.unique())).tolist(),
        "labels": sorted(y.unique().tolist()),
        "report": classification_report(y, pred, output_dict=True, zero_division=0),
    }


def main():
    df = pd.read_csv(DATA)
    df["_time"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["_time", "status"]).copy()
    features = [c for c in df.columns if c not in DROP and c != "_time"]
    for c in features:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    # Drop columns that are completely empty; impute remaining missing values from training only.
    features = [c for c in features if df[c].notna().any()]
    train, test = split_by_time_per_class(df)
    medians = train[features].median()
    X_train = train[features].fillna(medians)
    X_test = test[features].fillna(medians)
    y_train, y_test = train["status"].astype(str), test["status"].astype(str)
    OUT.mkdir(parents=True, exist_ok=True)
    models = {
        "dummy_most_frequent": DummyClassifier(strategy="most_frequent"),
        "extra_trees": ExtraTreesClassifier(n_estimators=350, min_samples_leaf=2, class_weight="balanced", n_jobs=-1, random_state=42),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=250, max_leaf_nodes=31, learning_rate=0.07, random_state=42),
    }
    results = []
    best_name, best_model, best_f1 = None, None, -1
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        row = evaluate(y_test, pred, name)
        row["n_train"], row["n_test"] = int(len(train)), int(len(test))
        results.append(row)
        if name != "dummy_most_frequent" and row["macro_f1"] > best_f1:
            best_name, best_model, best_f1 = name, model, row["macro_f1"]
    joblib.dump({"model": best_model, "features": features, "medians": medians.to_dict(), "labels": sorted(y_train.unique())}, OUT / f"system1_{best_name}.joblib")
    payload = {
        "product_id": "cbm_dash",
        "source": "UTK-ASL Digital Twin Predictive Maintenance dataset, Bently Nevada System1",
        "source_url": "https://github.com/UTK-ASL/Dataset_digital_twin_predictive_maintenance",
        "license": "MIT (repository)",
        "dataset_rows": int(len(df)),
        "classes": df["status"].value_counts().to_dict(),
        "features": features,
        "split": "Within each condition, last 30% of unique timestamps held out; no random row split.",
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "models": results,
        "best_model": best_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "limitations": [
            "Single motor testbed and short measurement periods; not independent multi-asset validation.",
            "Classification of six labelled operating states only; no run-to-failure trajectories or RUL target.",
            "Within-condition time holdout is not the same as leave-one-machine-out external validation.",
            "System1 and InsightCM are different platforms and should not be pooled without timestamp/measurement alignment."
        ]
    }
    (OUT / "system1_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in payload.items() if k not in ("models",)}, indent=2))
    for row in results:
        print(row["model"], "accuracy=", round(row["accuracy"],4), "macro_f1=", round(row["macro_f1"],4))


if __name__ == "__main__":
    main()
