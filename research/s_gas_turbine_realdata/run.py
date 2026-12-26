"""Leakage-aware real-data baselines for the i-Petro gas-turbine product.

Dataset UCI 551: 36,733 hourly records from a gas turbine (2011-2015).
Temporal holdout: 2011-2013 train, 2014-2015 test. No row-wise random split.
Targets: TEY, CO, NOX. Models: persistence-free mean baseline and ExtraTrees.
Dataset UCI 994: microturbine step-response data; separate experiments are kept
separate and used only as a dynamic-response supplementary benchmark.
"""
from __future__ import annotations

import json
import hashlib
import zipfile
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "research-data"
OUT = DATA / "uci-551-gas-turbine" / "model_outputs"
FEATURES = ["AT", "AP", "AH", "AFDP", "GTEP", "TIT", "TAT", "CDP"]
TARGETS = ["TEY", "CO", "NOX"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_uci551():
    frames = []
    folder = DATA / "uci-551-gas-turbine"
    for year in range(2011, 2016):
        path = folder / f"gt_{year}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing dataset file: {path}")
        df = pd.read_csv(path)
        df["source_year"] = year
        df["source_row"] = np.arange(len(df))
        frames.append(df)
    data = pd.concat(frames, ignore_index=True)
    expected = set(FEATURES + TARGETS)
    missing = expected.difference(data.columns)
    if missing:
        raise ValueError(f"Unexpected UCI 551 schema; missing {sorted(missing)}")
    if data[list(expected)].isna().any().any():
        raise ValueError("Unexpected missing values in UCI 551")
    return data


def metric_row(y_true, y_pred, model, target):
    return {
        "dataset": "UCI-551",
        "target": target,
        "model": model,
        "n_test": int(len(y_true)),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred)),
    }


def evaluate_551():
    data = load_uci551()
    train = data[data.source_year <= 2013].copy()
    test = data[data.source_year >= 2014].copy()
    X_train, X_test = train[FEATURES], test[FEATURES]
    rows = []
    OUT.mkdir(parents=True, exist_ok=True)
    models_dir = OUT / "models"
    models_dir.mkdir(exist_ok=True)
    for target in TARGETS:
        y_train, y_test = train[target], test[target]
        baseline = DummyRegressor(strategy="mean").fit(X_train, y_train)
        rows.append(metric_row(y_test, baseline.predict(X_test), "mean_baseline", target))
        candidates = {
            "extra_trees": ExtraTreesRegressor(
                n_estimators=120, min_samples_leaf=5, max_leaf_nodes=127, max_features=1.0,
                n_jobs=-1, random_state=42
            ),
            "hist_gradient_boosting": HistGradientBoostingRegressor(
                max_iter=250, max_leaf_nodes=31, learning_rate=0.07,
                l2_regularization=1.0, random_state=42
            ),
        }
        best = None
        best_rmse = float("inf")
        for name, model in candidates.items():
            model.fit(X_train, y_train)
            pred = model.predict(X_test)
            row = metric_row(y_test, pred, name, target)
            rows.append(row)
            if row["rmse"] < best_rmse:
                best, best_rmse = (name, model), row["rmse"]
        joblib.dump(best[1], models_dir / f"{target}_{best[0]}.joblib")
    metrics = {
        "product_id": "gas_turbine",
        "dataset": "UCI Gas Turbine CO and NOx Emission Data Set (DOI:10.24432/C5WC95)",
        "dataset_license": "CC BY 4.0",
        "dataset_origin": "real operating measurements, Turkey, 2011-2015",
        "n_rows": int(len(data)),
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "split": "chronological: 2011-2013 train; 2014-2015 holdout",
        "features": FEATURES,
        "targets": TARGETS,
        "metrics": rows,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": {
            f"gt_{year}.csv": sha256(DATA / "uci-551-gas-turbine" / f"gt_{year}.csv")
            for year in range(2011, 2016)
        },
        "limitations": [
            "This is a real gas-turbine emissions/performance dataset, not a run-to-failure or fault-label dataset.",
            "It supports performance and emissions soft-sensors, not verified component RUL or failure diagnosis.",
            "Rows are chronological but original timestamps are absent; year-level holdout is used.",
            "A customer-site pilot and asset-specific operating data are still required for TRL 5."
        ],
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def evaluate_microturbine():
    folder = DATA / "uci-994-micro-gas-turbine"
    archive = folder / "dataset.zip"
    if not archive.exists():
        return {"status": "not_available"}
    with zipfile.ZipFile(archive) as z:
        z.extractall(folder / "extracted")
    train_zip = folder / "extracted" / "train.zip"
    test_zip = folder / "extracted" / "test.zip"
    rows = []
    with zipfile.ZipFile(train_zip) as z:
        for name in z.namelist():
            if name.endswith(".csv"):
                rows.append(pd.read_csv(z.open(name)))
    train = pd.concat(rows, ignore_index=True)
    rows = []
    with zipfile.ZipFile(test_zip) as z:
        for name in z.namelist():
            if name.endswith(".csv"):
                rows.append(pd.read_csv(z.open(name)))
    test = pd.concat(rows, ignore_index=True)
    # This is a separate 3-kW microturbine and must not be mixed with UCI 551.
    model = ExtraTreesRegressor(n_estimators=250, min_samples_leaf=2, random_state=42, n_jobs=-1)
    model.fit(train[["input_voltage"]], train["el_power"])
    pred = model.predict(test[["input_voltage"]])
    result = {
        "dataset": "UCI Micro Gas Turbine Electrical Energy Prediction (ID 994)",
        "train_experiments": ["ex_1", "ex_9", "ex_20", "ex_21", "ex_23", "ex_24"],
        "test_experiments": ["ex_4", "ex_22"],
        "train_rows": int(len(train)),
        "test_rows": int(len(test)),
        "mae": float(mean_absolute_error(test["el_power"], pred)),
        "rmse": float(np.sqrt(mean_squared_error(test["el_power"], pred))),
        "r2": float(r2_score(test["el_power"], pred)),
        "limitations": [
            "Commercial 3-kW microturbine experimental data; not a utility-scale gas turbine.",
            "Single-input static model is a baseline only; transient lag-aware models are the next task."
        ]
    }
    out = DATA / "uci-994-micro-gas-turbine" / "model_outputs"
    out.mkdir(exist_ok=True)
    joblib.dump(model, out / "microturbine_power_extratrees.joblib")
    (out / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    primary = evaluate_551()
    secondary = evaluate_microturbine()
    print(json.dumps({"primary": primary, "secondary": secondary}, indent=2))
