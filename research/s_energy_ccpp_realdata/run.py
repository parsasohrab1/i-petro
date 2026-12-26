"""Real-data power-output soft-sensor baseline on UCI Combined Cycle Power Plant."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "research-data/uci-294-ccpp/CCPP/Folds5x2_pp.xlsx"
OUT = ROOT / "research-data/uci-294-ccpp/model_outputs"
FEATURES = ["AT", "V", "AP", "RH"]
TARGET = "PE"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    df = pd.read_excel(FILE)
    X = df[FEATURES]
    y = df[TARGET]
    xtr, xte, ytr, yte = train_test_split(X, y, test_size=0.20, random_state=42)
    models = {
        "mean_baseline": DummyRegressor(strategy="mean"),
        "extra_trees": ExtraTreesRegressor(n_estimators=500, min_samples_leaf=2, max_features=1.0, n_jobs=-1, random_state=42),
        "hist_gradient_boosting": HistGradientBoostingRegressor(max_iter=250, max_leaf_nodes=31, learning_rate=0.07, l2_regularization=1.0, random_state=42),
        "random_forest": RandomForestRegressor(n_estimators=400, min_samples_leaf=2, max_features=1.0, n_jobs=-1, random_state=42),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    results, best, best_rmse = [], None, float("inf")
    for name, model in models.items():
        model.fit(xtr, ytr)
        pred = model.predict(xte)
        row = {
            "model": name,
            "n_test": int(len(yte)),
            "mae": float(mean_absolute_error(yte, pred)),
            "rmse": float(np.sqrt(mean_squared_error(yte, pred))),
            "r2": float(r2_score(yte, pred)),
        }
        results.append(row)
        if name != "mean_baseline" and row["rmse"] < best_rmse:
            best, best_rmse = (name, model), row["rmse"]
    joblib.dump({"model": best[1], "features": FEATURES, "target": TARGET}, OUT / f"ccpp_{best[0]}.joblib")
    payload = {
        "product_ids": ["iems", "petro_energy"],
        "dataset": "UCI Combined Cycle Power Plant (ID 294)",
        "source_url": "https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant",
        "dataset_rows": int(len(df)),
        "features": FEATURES,
        "target": TARGET,
        "split": "random 80/20 holdout; source data do not provide a usable timestamp column",
        "train_rows": int(len(xtr)),
        "test_rows": int(len(xte)),
        "sha256_xlsx": sha256(FILE),
        "metrics": results,
        "best_model": best[0],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "limitations": [
            "Real combined-cycle power plant measurements, but not refinery or petrochemical energy-accounting data.",
            "No time column; random holdout is used and does not measure future-time generalisation.",
            "This is a power-output soft sensor, not a complete energy management system or measured energy-savings verification.",
            "Customer-site meters and fuel/steam/electricity boundaries are required for TRL 5."
        ]
    }
    (OUT / "metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
