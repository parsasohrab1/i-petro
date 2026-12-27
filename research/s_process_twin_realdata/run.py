"""Leakage-aware process anomaly benchmark for the TUM continuous-distillation mini-plant."""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import SGDClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score)

LABEL = "Label (common/all)"
LABEL_PREFIX = "Label"
SEED = 42

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def read_experiment(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    if LABEL not in df.columns:
        raise ValueError(f"Missing target label {LABEL!r}: {path}")
    return df

def feature_frame(df: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    excluded = {c for c in df.columns if c == "Time" or c.startswith(LABEL_PREFIX)}
    candidates = [c for c in df.columns if c not in excluded]
    if columns is not None:
        candidates = [c for c in columns if c in candidates]
    x = df[candidates].apply(pd.to_numeric, errors="coerce").astype(float)
    return x.replace([np.inf, -np.inf], np.nan)

def metric_pack(y: np.ndarray, pred: np.ndarray, score: np.ndarray) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    out = {"n": int(len(y)), "n_anomaly": int(y.sum()), "anomaly_prevalence": float(y.mean()),
        "accuracy": float(accuracy_score(y, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "false_alarm_rate": float(fp / (fp + tn)) if fp + tn else None,
        "specificity": float(tn / (tn + fp)) if tn + fp else None,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}}
    out["roc_auc"] = float(roc_auc_score(y, score)) if len(np.unique(y)) == 2 else None
    out["average_precision"] = float(average_precision_score(y, score)) if y.sum() else None
    return out

def robust_max_z(x: np.ndarray, med: np.ndarray, scale: np.ndarray) -> np.ndarray:
    return np.nanmax(np.abs((x - med) / scale), axis=1)

def choose_group_oof_threshold(x: np.ndarray, y: np.ndarray, groups: np.ndarray) -> tuple[float, dict]:
    """Select threshold using out-of-fold predictions where whole operating points are held out."""
    unique_groups = np.unique(groups)
    oof = np.full(len(y), np.nan)
    fold_count = 0
    for group in unique_groups:
        tr = groups != group
        va = groups == group
        if len(np.unique(y[tr])) < 2 or not va.any():
            continue
        clf = make_pipeline(StandardScaler(), SGDClassifier(loss="log_loss", penalty="l2", alpha=1e-4, class_weight="balanced",
            max_iter=100, tol=1e-2, random_state=SEED))
        clf.fit(x[tr], y[tr])
        oof[va] = clf.predict_proba(x[va])[:, 1]
        fold_count += 1
    valid = np.isfinite(oof)
    if valid.sum() < 10 or len(np.unique(y[valid])) < 2:
        return 0.5, {"folds": fold_count, "oof_rows": int(valid.sum()), "selection": "fallback_0.5"}
    candidates = np.unique(np.r_[oof[valid], np.nextafter(np.max(oof[valid]), np.inf)])
    scored = []
    for t in candidates:
        pred = oof[valid] >= t
        tn, fp, fn, tp = confusion_matrix(y[valid], pred, labels=[0, 1]).ravel()
        fpr = float(fp / (fp + tn)) if fp + tn else 0.0
        rec = float(tp / (tp + fn)) if tp + fn else 0.0
        prec = float(tp / (tp + fp)) if tp + fp else 0.0
        f1 = float(f1_score(y[valid], pred, zero_division=0))
        scored.append((fpr, rec, prec, f1, float(t)))
    feasible = [z for z in scored if z[0] <= 0.10]
    if feasible:
        best = max(feasible, key=lambda z: (z[1], z[2], z[3], -z[0]))
        selection = "max_recall_subject_to_oof_false_alarm_rate_le_10pct"
    else:
        best = min(scored, key=lambda z: z[0])
        selection = "minimum_oof_false_alarm_fallback"
    return best[4], {"folds": fold_count, "oof_rows": int(valid.sum()),
                     "oof_false_alarm_rate": best[0], "oof_recall": best[1],
                     "oof_precision": best[2], "oof_f1": best[3],
                     "target_false_alarm_rate": 0.10, "selection": selection}

def macro(rows: list[dict], key: str) -> dict:
    names = ["accuracy", "balanced_accuracy", "precision", "recall", "f1",
             "false_alarm_rate", "specificity", "roc_auc", "average_precision"]
    return {m: (float(np.mean([r[key][m] for r in rows if r[key][m] is not None]))
                if any(r[key][m] is not None for r in rows) else None) for m in names}

def run(data_dir: Path, model_dir: Path, quantile: float = 0.99, archive: Path | None = None) -> dict:
    if not 0.5 < quantile < 1:
        raise ValueError("quantile must be between 0.5 and 1")
    model_dir.mkdir(parents=True, exist_ok=True)
    scenarios = []
    for scenario_dir in sorted(p for p in data_dir.glob("Scenario*") if p.is_dir()):
        all_files = sorted(scenario_dir.glob("operating_point_*/*.csv"))
        experiment_files = [p for p in all_files
            if len(p.stem.split("_")) == 4 and
            (p.name.startswith("train_normal_experiment_") or p.name.startswith("test_anormal_experiment_"))]
        test_files = [p for p in experiment_files if p.name.startswith("test_anormal_experiment_")]
        # Load each experiment once per scenario; avoid repeated CSV parsing for every held-out point.
        loaded = {p: read_experiment(p) for p in experiment_files}
        feature_cache = {p: feature_frame(loaded[p]) for p in experiment_files}
        rows = []
        for test_path in test_files:
            held_op = test_path.parent.name
            train_paths = [p for p in experiment_files if p.parent.name != held_op]
            if not train_paths:
                continue
            train_parts = [loaded[p] for p in train_paths]
            test_df = loaded[test_path]
            common = set.intersection(*(set(feature_cache[p].columns) for p in train_paths))
            common &= set(feature_cache[test_path].columns)
            cols = sorted(common)
            if not cols:
                continue
            train_frames = [feature_cache[p].reindex(columns=cols) for p in train_paths]
            x_train_df = pd.concat(train_frames, ignore_index=True)
            y_train = np.concatenate([pd.to_numeric(d[LABEL], errors="coerce").fillna(0).astype(int).clip(0, 1).to_numpy()
                                      for d in train_parts])
            groups = np.concatenate([np.repeat(p.parent.name, len(d)) for p, d in zip(train_paths, train_parts)])
            normal_mask = y_train == 0
            x_normal_df = x_train_df.loc[normal_mask]
            x_normal_df = x_normal_df.loc[:, x_normal_df.notna().mean() >= 0.60]
            x_normal_df = x_normal_df.loc[:, x_normal_df.nunique(dropna=True) > 1]
            cols = list(x_normal_df.columns)
            if len(cols) < 2 or len(np.unique(y_train)) < 2:
                continue
            med = x_normal_df.median()
            scale = (x_normal_df.quantile(0.75) - x_normal_df.quantile(0.25)).replace(0, np.nan)
            scale = scale.fillna(x_normal_df.std().replace(0, np.nan)).fillna(1.0)
            xtr = x_train_df.reindex(columns=cols).fillna(med).to_numpy(dtype=float)
            # Stratified cap by operating point and class; preserve every training group.
            rng = np.random.default_rng(SEED)
            selected = []
            for group in np.unique(groups):
                for cls in (0, 1):
                    candidates = np.flatnonzero((groups == group) & (y_train == cls))
                    if len(candidates):
                        selected.extend(rng.choice(candidates, size=min(500, len(candidates)), replace=False).tolist())
            selected = np.sort(np.asarray(selected, dtype=int))
            xtr, y_train, groups = xtr[selected], y_train[selected], groups[selected]
            normal_mask = y_train == 0
            xtr_normal = xtr[normal_mask]
            xt = feature_cache[test_path].reindex(columns=cols).fillna(med).to_numpy(dtype=float)
            y = pd.to_numeric(test_df[LABEL], errors="coerce").fillna(0).astype(int).clip(0, 1).to_numpy()
            if len(np.unique(y)) < 2:
                continue

            # Supervised model: labelled experiments from other operating points only.
            threshold, threshold_info = choose_group_oof_threshold(xtr, y_train, groups)
            clf = make_pipeline(StandardScaler(), SGDClassifier(loss="log_loss", penalty="l2", alpha=1e-4, class_weight="balanced",
                max_iter=100, tol=1e-2, random_state=SEED))
            clf.fit(xtr, y_train)
            sup_score = clf.predict_proba(xt)[:, 1]
            sup_pred = (sup_score >= threshold).astype(int)

            # Unsupervised comparator: fit only on normal training rows.
            iso = IsolationForest(n_estimators=40, max_samples="auto", contamination="auto",
                random_state=SEED, n_jobs=1)
            iso.fit(xtr_normal)
            iso_train_score = -iso.decision_function(xtr_normal)
            iso_score = -iso.decision_function(xt)
            iso_threshold = float(np.quantile(iso_train_score, quantile))
            iso_pred = (iso_score >= iso_threshold).astype(int)

            # Robust statistical comparator, also calibrated on normal training rows only.
            med_arr, scale_arr = med.to_numpy(), scale.to_numpy()
            rz_train = robust_max_z(xtr_normal, med_arr, scale_arr)
            rz_score = robust_max_z(xt, med_arr, scale_arr)
            rz_threshold = float(np.quantile(rz_train, quantile))
            rz_pred = (rz_score >= rz_threshold).astype(int)

            result = {"scenario": scenario_dir.name, "held_out_operating_point": held_op,
                "test_file": test_path.name, "train_files": [str(p.relative_to(data_dir)) for p in train_paths],
                "n_train_rows": int(len(xtr)), "n_train_normal": int(len(xtr_normal)),
                "n_train_anomaly": int(y_train.sum()), "n_features": len(cols), "features": cols,
                "supervised_threshold": threshold, "supervised_threshold_selection": threshold_info,
                "supervised_sgd_classifier": metric_pack(y, sup_pred, sup_score),
                "isolation_forest_threshold": iso_threshold,
                "isolation_forest": metric_pack(y, iso_pred, iso_score),
                "robust_z_baseline_threshold": rz_threshold,
                "robust_z_baseline": metric_pack(y, rz_pred, rz_score)}
            import joblib
            model_path = model_dir / f"{scenario_dir.name}__{held_op}__{test_path.stem}.joblib"
            joblib.dump({"model": clf, "features": cols, "medians": med.to_dict(),
                "threshold": threshold, "threshold_selection": threshold_info,
                "training_files": result["train_files"], "seed": SEED}, model_path)
            result["local_model_artifact"] = model_path.name
            rows.append(result)
        if rows:
            scenarios.append({"scenario": scenario_dir.name, "n_test_experiments": len(rows),
                "macro_supervised_sgd_classifier": macro(rows, "supervised_sgd_classifier"),
                "macro_isolation_forest": macro(rows, "isolation_forest"),
                "macro_robust_z_baseline": macro(rows, "robust_z_baseline"), "experiments": rows})

    flat = [e for s in scenarios for e in s["experiments"]]
    if not flat:
        raise RuntimeError("No valid held-out anomaly experiments found. Check dataset structure and labels.")
    keys = ["accuracy", "balanced_accuracy", "precision", "recall", "f1",
            "false_alarm_rate", "specificity", "roc_auc", "average_precision"]
    def pooled_macro(key: str) -> dict:
        return {m: (float(np.mean([e[key][m] for e in flat if e[key][m] is not None]))
                    if any(e[key][m] is not None for e in flat) else None) for m in keys}
    return {
        "product": "Process Twin / industrial process anomaly detection",
        "dataset": {"name": "Time series data with and without anomalies from a continuous distillation plant",
            "doi": "10.5281/zenodo.17628963", "license": "CC BY 4.0",
            "source": "https://zenodo.org/records/17628963",
            "archive_sha256": sha256(archive) if archive and archive.exists() else None,
            "evaluation_unit": "held-out operating point and experiment; no random row split",
            "label": LABEL},
        "method": {"supervised_model": "StandardScaler plus class-balanced SGDClassifier trained on labelled experiments from other operating points",
            "threshold": "selected by maximizing recall subject to 10% group-held-out out-of-fold false-alarm ceiling on training operating points",
            "unsupervised_model": "IsolationForest trained only on normal experiments from other operating points",
            "baseline": "maximum absolute robust z-score calibrated on training-normal data",
            "unsupervised_threshold_quantile": quantile, "random_seed": SEED, "max_train_rows_per_group_class": 500,
            "caveat": "Point-wise metrics on temporally correlated mini-plant experiments; not customer-site validation or a TRL-5 demonstration."},
        "n_scenarios": len(scenarios), "n_test_experiments": len(flat),
        "macro_supervised_sgd_classifier": pooled_macro("supervised_sgd_classifier"),
        "macro_isolation_forest": pooled_macro("isolation_forest"),
        "macro_robust_z_baseline": pooled_macro("robust_z_baseline"),
        "scenarios": scenarios}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--output", default="research/s_process_twin_realdata/results.json")
    parser.add_argument("--archive", default=None)
    parser.add_argument("--quantile", type=float, default=0.99)
    args = parser.parse_args()
    result = run(Path(args.data_dir), Path(args.model_dir), args.quantile, Path(args.archive) if args.archive else None)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "scenarios"}, indent=2))
    for scenario in result["scenarios"]:
        print(scenario["scenario"], scenario["macro_supervised_sgd_classifier"])
