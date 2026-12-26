"""Scaffold-held-out Morgan-fingerprint baseline for LNP transfection prediction.

AGILE is split by Bemis-Murcko scaffold (not random rows). CisTrans is audited
for overlap and is not treated as an external test if its molecules overlap.
This is a public-data research benchmark only.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import numpy as np
import pandas as pd
import joblib
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from rdkit.Chem.Scaffolds import MurckoScaffold
from scipy.stats import pearsonr

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "research-data/LANTERN/data"
OUT = ROOT / "research-data/LANTERN/model_outputs"


def canonical(s):
    mol = Chem.MolFromSmiles(str(s))
    if mol is None:
        return None
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True)


def fingerprints(smiles, gen):
    arr = []
    bad = 0
    for s in smiles:
        mol = Chem.MolFromSmiles(str(s))
        if mol is None:
            arr.append(np.zeros(2048, dtype=np.uint8))
            bad += 1
            continue
        fp = gen.GetFingerprint(mol)
        v = np.zeros((2048,), dtype=np.uint8)
        DataStructs.ConvertToNumpyArray(fp, v)
        arr.append(v)
    return np.asarray(arr), bad


def metrics(y, pred, name):
    return {
        "model": name,
        "n": int(len(y)),
        "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(np.sqrt(mean_squared_error(y, pred))),
        "r2": float(r2_score(y, pred)),
        "pearson_r": float(pearsonr(y, pred).statistic) if len(y) > 2 and np.std(y) > 1e-12 and np.std(pred) > 1e-12 else None,
    }


def main():
    agile = pd.read_csv(DATA / "AGILE.csv")
    cistrans = pd.read_csv(DATA / "CisTrans.csv")
    agile["_canonical"] = agile["SMILES"].map(canonical)
    cistrans["_canonical"] = cistrans["SMILES"].map(canonical)
    agile = agile.dropna(subset=["_canonical", "Target"]).drop_duplicates("_canonical").copy()
    cistrans = cistrans.dropna(subset=["_canonical", "Target"]).copy()
    agile_structures = set(agile["_canonical"])
    cistrans_overlap = int(cistrans["_canonical"].isin(agile_structures).sum())
    cistrans_novel = int((~cistrans["_canonical"].isin(agile_structures)).sum())

    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    X_all, bad = fingerprints(agile["SMILES"], gen)
    y_all = agile["Target"].to_numpy(dtype=float)
    groups = []
    for smiles in agile["SMILES"]:
        mol = Chem.MolFromSmiles(str(smiles))
        scaffold = MurckoScaffold.GetScaffoldForMol(mol) if mol is not None else None
        scaffold_smiles = Chem.MolToSmiles(scaffold, canonical=True) if scaffold is not None else ""
        groups.append(scaffold_smiles or canonical(smiles))
    groups = np.asarray(groups)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_idx, test_idx = next(splitter.split(X_all, y_all, groups))
    X_train, X_test = X_all[train_idx], X_all[test_idx]
    y_train, y_test = y_all[train_idx], y_all[test_idx]
    train_groups, test_groups = set(groups[train_idx]), set(groups[test_idx])
    if train_groups.intersection(test_groups):
        raise RuntimeError("Scaffold leakage detected.")

    models = {
        "mean_baseline": DummyRegressor(strategy="mean"),
        "random_forest": RandomForestRegressor(n_estimators=600, min_samples_leaf=2, max_features=0.35, n_jobs=-1, random_state=42),
        "extra_trees": ExtraTreesRegressor(n_estimators=600, min_samples_leaf=2, max_features=0.35, n_jobs=-1, random_state=42),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    results, best, best_score = [], None, float("inf")
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        row = metrics(y_test, pred, name)
        results.append(row)
        if name != "mean_baseline" and row["rmse"] < best_score:
            best, best_score = (name, model), row["rmse"]
    joblib.dump({"model": best[1], "radius": 2, "fp_size": 2048, "feature_type": "Morgan binary fingerprint", "model_name": best[0]}, OUT / f"agile_scaffold_{best[0]}.joblib")
    payload = {
        "product_ids": ["lnp", "ipind"],
        "train_dataset": "LANTERN AGILE.csv",
        "test_dataset": "AGILE 20% Bemis-Murcko scaffold holdout",
        "repository": "https://github.com/AsalMehradfar/LANTERN",
        "repository_license": "MIT; confirm any separate source-data terms before external redistribution",
        "dataset_rows": int(len(agile)),
        "train_rows": int(len(train_idx)),
        "test_rows": int(len(test_idx)),
        "train_scaffolds": int(len(train_groups)),
        "test_scaffolds": int(len(test_groups)),
        "scaffold_overlap": int(len(train_groups.intersection(test_groups))),
        "cistrans_rows": int(len(cistrans)),
        "cistrans_exact_overlap_with_agile": cistrans_overlap,
        "cistrans_novel_exact_structures": cistrans_novel,
        "invalid_smiles": int(bad),
        "fingerprint": {"type": "Morgan", "radius": 2, "bits": 2048},
        "metrics": results,
        "best_model": best[0],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "limitations": [
            "CisTrans contains structures already present in AGILE and is not an independent external test; it is reported only as an overlap audit.",
            "Public formulation data are not an independent wet-lab replication by PetroPalaToos.",
            "No lipid synthesis, particle characterisation, encapsulation, cytotoxicity or in-vivo measurements are included.",
            "This supports research benchmarking only; it does not establish TRL 5 or clinical performance."
        ]
    }
    (OUT / "agile_scaffold_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
