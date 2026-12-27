"""Loading of NASA IMS run-to-failure feature tables.

The add-on post-processes remaining-useful-life estimates; raw IMS data remain
subject to the original provider terms.
"""
from pathlib import Path
import numpy as np
import pandas as pd

FAILED = [("T1", 3), ("T1", 4), ("T2", 1), ("T3", 3)]
FILES = {"T1": ("test1.csv", "test1_features.csv"),
         "T2": ("test2.csv", "test2_features.csv"),
         "T3": ("test3.csv", "test3_features.csv")}


def operating_hours(ts, pause_threshold_minutes=15.0, collapsed_pause_minutes=10.0):
    """Cumulative operating time; long pauses count as one collapsed interval."""
    t = pd.to_datetime(pd.Series(ts), errors="coerce").reset_index(drop=True)
    if t.isna().any():
        raise ValueError("timestamps contain invalid values")
    dt = t.diff().dt.total_seconds().fillna(0.0) / 60.0
    dt = np.where(dt > pause_threshold_minutes, collapsed_pause_minutes, dt)
    return np.cumsum(dt) / 60.0


def load_bearing(folder, run, bearing):
    candidates = [Path(folder) / name for name in FILES[run]]
    csv_path = next((p for p in candidates if p.exists()), None)
    if csv_path is None:
        raise FileNotFoundError(f"Missing IMS feature table; checked: {candidates}")
    d = pd.read_csv(csv_path, parse_dates=["timestamp"])
    d = d[d.bearing == bearing].groupby("timestamp", as_index=False)[
        ["rms", "kurtosis_pearson", "peak2peak"]
    ].mean().sort_values("timestamp")
    d["t"] = operating_hours(d.timestamp)
    d["rul"] = d.t.iloc[-1] - d.t
    return d.reset_index(drop=True)
