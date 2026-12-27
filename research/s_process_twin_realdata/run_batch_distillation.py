"""Leave-one-mixture-out anomaly benchmark for the 119-run batch-distillation dataset."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GroupKFold

LABEL = "Label (anomaly)"
SEED = 42
STRIDE = 5
CAP_PER_EXPERIMENT_CLASS = 50

def build_features(sensor: pd.DataFrame, actuator: pd.DataFrame, uncertainty: pd.DataFrame,
                   labels: pd.DataFrame, sample_stride: int = 1) -> tuple[pd.DataFrame, np.ndarray, int]:
    merged = sensor.merge(actuator, on="Time", how="inner", validate="one_to_one")
    merged = merged.merge(uncertainty, on="Time", how="inner", validate="one_to_one")
    merged = merged.merge(labels, on="Time", how="inner", validate="one_to_one")
    original_rows = len(merged)
    # Downsample before feature engineering to avoid building rolling windows over unused 1 Hz rows.
    merged = merged.iloc[::sample_stride].reset_index(drop=True)
    y = pd.to_numeric(merged[LABEL], errors="coerce").fillna(0).astype(int).clip(0, 1).to_numpy()
    raw = merged.drop(columns=["Time", LABEL]).apply(pd.to_numeric, errors="coerce")
    raw = raw.replace([np.inf, -np.inf], np.nan)
    delta = raw.diff().fillna(0).add_suffix("__diff1")
    window = max(1, int(round(10 / sample_stride)))
    mean10 = raw.rolling(window=window, min_periods=1).mean().add_suffix("__mean10")
    features = pd.concat([raw, delta, mean10], axis=1)
    return features, y, original_rows

def make_model():
    return ExtraTreesClassifier(
        n_estimators=100, max_depth=14, min_samples_leaf=4, max_features="sqrt",
        class_weight="balanced", n_jobs=2, random_state=SEED)

def metrics(y: np.ndarray, pred: np.ndarray, score: np.ndarray) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    out = {
        "n_rows": int(len(y)), "n_anomaly_rows": int(y.sum()), "anomaly_prevalence": float(y.mean()),
        "accuracy": float(accuracy_score(y, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "false_alarm_rate": float(fp / (fp + tn)) if fp + tn else None,
        "specificity": float(tn / (tn + fp)) if tn + fp else None,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
    out["roc_auc"] = float(roc_auc_score(y, score)) if len(np.unique(y)) == 2 else None
    out["average_precision"] = float(average_precision_score(y, score)) if y.sum() else None
    return out

def select_threshold_oof(x: np.ndarray, y: np.ndarray, groups: np.ndarray) -> tuple[float, dict]:
    unique = np.unique(groups)
    n_splits = min(2, len(unique))
    if n_splits < 2:
        return 0.5, {"selection": "fallback_0.5", "folds": 0}
    oof = np.full(len(y), np.nan)
    splitter = GroupKFold(n_splits=n_splits)
    folds = 0
    for tr, va in splitter.split(x, y, groups):
        if len(np.unique(y[tr])) < 2:
            continue
        model = make_model()
        model.fit(x[tr], y[tr])
        oof[va] = model.predict_proba(x[va])[:, 1]
        folds += 1
    valid = np.isfinite(oof)
    if valid.sum() < 20 or len(np.unique(y[valid])) < 2:
        return 0.5, {"selection": "fallback_0.5", "folds": folds, "oof_rows": int(valid.sum())}
    candidates = np.unique(np.r_[oof[valid], np.nextafter(np.max(oof[valid]), np.inf)])
    choices = []
    for threshold in candidates:
        pred = oof[valid] >= threshold
        tn, fp, fn, tp = confusion_matrix(y[valid], pred, labels=[0, 1]).ravel()
        far = float(fp / (fp + tn)) if fp + tn else 0.0
        recall = float(tp / (tp + fn)) if tp + fn else 0.0
        precision = float(tp / (tp + fp)) if tp + fp else 0.0
        f1 = float(f1_score(y[valid], pred, zero_division=0))
        choices.append((far, recall, precision, f1, float(threshold)))
    eligible = [v for v in choices if v[0] <= 0.10]
    if eligible:
        best = max(eligible, key=lambda v: (v[1], v[2], v[3], -v[0]))
        rule = "max_recall_subject_to_oof_false_alarm_le_10pct"
    else:
        best = min(choices, key=lambda v: v[0])
        rule = "minimum_oof_false_alarm_fallback"
    return best[4], {"selection": rule, "folds": folds, "oof_rows": int(valid.sum()),
        "oof_false_alarm_rate": best[0], "oof_recall": best[1],
        "oof_precision": best[2], "oof_f1": best[3], "target_false_alarm_rate": 0.10}

def robust_z_score(x: np.ndarray, med: np.ndarray, scale: np.ndarray) -> np.ndarray:
    return np.nanmax(np.abs((x - med) / scale), axis=1)

def run(data_dir: Path, model_dir: Path, output: Path, sample_stride: int = STRIDE) -> dict:
    label_root = data_dir / "00_Batch_Distillation_Plant_M-202210_Timeseries_Label_Anomaly_Metadata" / "Operation"
    sensor_root = data_dir / "01_Batch_Distillation_Plant_M-202210_Timeseries_Sensors" / "Operation"
    actuator_root = data_dir / "02_Batch_Distillation_Plant_M-202210_Timeseries_Actuators" / "Operation"
    uncertainty_root = data_dir / "03_Batch_Distillation_Plant_M-202210_Timeseries_Sensor_Uncertainties" / "Operation"
    if not label_root.exists() or not sensor_root.exists() or not actuator_root.exists() or not uncertainty_root.exists():
        raise FileNotFoundError("Expected Operation folders for labels, sensors, actuators and uncertainties were not found.")
    experiments = []
    for label_path in sorted(label_root.rglob("*.csv")):
        rel = label_path.relative_to(label_root)
        sensor_path, actuator_path, uncertainty_path = sensor_root / rel, actuator_root / rel, uncertainty_root / rel
        if not sensor_path.exists() or not actuator_path.exists() or not uncertainty_path.exists():
            raise FileNotFoundError(f"Missing process modality for {rel}")
        mixture, operating_point = rel.parts[0], rel.parts[1]
        sensor = pd.read_csv(sensor_path)
        actuator = pd.read_csv(actuator_path)
        uncertainty = pd.read_csv(uncertainty_path)
        labels = pd.read_csv(label_path)
        features, y, original_rows = build_features(sensor, actuator, uncertainty, labels, sample_stride)
        x = features.to_numpy(dtype=float)
        ys = y
        # Bound each experiment's contribution while retaining both classes and the entire experiment group.
        rng = np.random.default_rng(SEED)
        selected = []
        for cls in (0, 1):
            idx = np.flatnonzero(ys == cls)
            if len(idx):
                selected.extend(rng.choice(idx, size=min(CAP_PER_EXPERIMENT_CLASS, len(idx)), replace=False).tolist())
        train_idx = np.sort(np.asarray(selected, dtype=int))
        experiments.append({
            "mixture": mixture, "operating_point": operating_point,
            "group": f"{mixture}/{operating_point}", "experiment": str(rel).replace("\\", "/"),
            "x_sampled": x, "y_sampled": ys, "x_train": x[train_idx], "y_train": ys[train_idx],
            "feature_names": list(features.columns),
            "n_original_rows": int(original_rows), "n_sampled_rows": int(len(features)),
        })
    mixtures = sorted({e["mixture"] for e in experiments})
    if len(mixtures) < 2:
        raise RuntimeError("Need at least two mixtures for leave-one-mixture-out validation.")
    model_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for held_mixture in mixtures:
        train = [e for e in experiments if e["mixture"] != held_mixture]
        test = [e for e in experiments if e["mixture"] == held_mixture]
        x_train = np.vstack([e["x_train"] for e in train])
        y_train = np.concatenate([e["y_train"] for e in train])
        groups = np.concatenate([np.repeat(e["group"], len(e["y_train"])) for e in train])
        x_test = np.vstack([e["x_sampled"] for e in test])
        y_test = np.concatenate([e["y_sampled"] for e in test])
        # Training-only imputation; feature definitions are identical across experiments.
        med = np.nanmedian(x_train, axis=0)
        med = np.where(np.isfinite(med), med, 0.0)
        x_train = np.where(np.isfinite(x_train), x_train, med)
        x_test = np.where(np.isfinite(x_test), x_test, med)
        threshold, threshold_info = select_threshold_oof(x_train, y_train, groups)
        model = make_model()
        model.fit(x_train, y_train)
        score = model.predict_proba(x_test)[:, 1]
        pred = (score >= threshold).astype(int)

        normal = x_train[y_train == 0]
        rz_med = np.median(normal, axis=0)
        q25, q75 = np.quantile(normal, [0.25, 0.75], axis=0)
        scale = q75 - q25
        std = np.std(normal, axis=0)
        scale = np.where(scale > 1e-9, scale, np.where(std > 1e-9, std, 1.0))
        rz_train = robust_z_score(normal, rz_med, scale)
        rz_test = robust_z_score(x_test, rz_med, scale)
        rz_threshold = float(np.quantile(rz_train, 0.99))
        rz_pred = (rz_test >= rz_threshold).astype(int)

        model_path = model_dir / f"batchdist_leaveout_{mixtures.index(held_mixture)+1}.joblib"
        import joblib
        feature_names = experiments[0]["feature_names"]
        top_idx = np.argsort(model.feature_importances_)[-15:][::-1]
        top_features = [{"feature": feature_names[i], "importance": float(model.feature_importances_[i])} for i in top_idx]
        joblib.dump({"model": model, "threshold": threshold, "threshold_info": threshold_info,
            "feature_names": feature_names, "top_features": top_features,
            "training_mixtures": sorted({e["mixture"] for e in train}),
            "held_out_mixture": held_mixture, "sample_stride_seconds": sample_stride,
            "cap_per_experiment_class": CAP_PER_EXPERIMENT_CLASS, "seed": SEED}, model_path)
        results.append({
            "held_out_mixture": held_mixture, "n_train_experiments": len(train),
            "n_test_experiments": len(test), "n_train_rows": int(len(y_train)),
            "n_test_rows": int(len(y_test)), "n_features": int(x_train.shape[1]),
            "threshold": threshold, "threshold_selection": threshold_info,
            "extra_trees_classifier": metrics(y_test, pred, score),
            "robust_z_baseline_threshold": rz_threshold,
            "robust_z_baseline": metrics(y_test, rz_pred, rz_test),
            "model_artifact": model_path.name, "top_features": top_features,
        })
    def macro(key: str) -> dict:
        names = ["accuracy", "balanced_accuracy", "precision", "recall", "f1",
            "false_alarm_rate", "specificity", "roc_auc", "average_precision"]
        return {m: (float(np.mean([r[key][m] for r in results if r[key][m] is not None]))
            if any(r[key][m] is not None for r in results) else None) for m in names}
    output_data = {
        "product": "Process Twin / batch-distillation anomaly detection",
        "dataset": {"record": "10.5281/zenodo.19520510", "version": "1.1.0",
            "license": "CC BY 4.0", "experiments": len(experiments),
            "mixtures": mixtures, "operating_point_groups": len({e["group"] for e in experiments}),
            "original_rows": int(sum(e["n_original_rows"] for e in experiments)),
            "sampled_rows": int(sum(e["n_sampled_rows"] for e in experiments)),
            "modalities": ["sensor time series", "actuator time series", "anomaly labels",
                "sensor uncertainty and interpolation-quality time series integrated", "ambient/mixture/plant/operation metadata downloaded and verified"],
            "downloaded_data_bytes": 162875157,
            "note": "Audio and image modalities were intentionally not downloaded; they account for most of the full multi-modal archive."},
        "method": {"split": "leave-one-mixture-out; no experiment or time point from held-out mixture appears in training",
            "features": "31 sensor/actuator plus 19 uncertainty/quality channels, with first differences and causal 10-second rolling means",
            "sample_stride_seconds": sample_stride, "cap_per_experiment_class": CAP_PER_EXPERIMENT_CLASS,
            "model": "ExtraTreesClassifier with class-balanced trees",
            "threshold": "grouped out-of-fold training threshold: maximize recall subject to 10% false-alarm ceiling",
            "baseline": "99th percentile robust max-|z| score fitted on training-normal rows",
            "caveat": "Laboratory batch plant external benchmark; not target-site validation or proof of operational readiness."},
        "macro_extra_trees_classifier": macro("extra_trees_classifier"),
        "macro_robust_z_baseline": macro("robust_z_baseline"),
        "folds": results,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(output_data, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in output_data.items() if k != "folds"}, indent=2))
    for fold in results:
        print("FOLD", fold["held_out_mixture"], fold["extra_trees_classifier"])
    return output_data

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--output", default="research/s_process_twin_realdata/batch_distillation_uncertainty_results.json")
    parser.add_argument("--stride", type=int, default=STRIDE)
    args = parser.parse_args()
    run(Path(args.data_dir), Path(args.model_dir), Path(args.output), args.stride)
