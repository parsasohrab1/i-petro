import numpy as np
import pandas as pd

from research.s_pet_intellilift.train import SENSORS, STEP
from research.s_pet_intellilift.train_early_warning import load_early_warning_rows


def _frame(rows, onset=None):
    data = {name: np.linspace(1.0, 2.0, rows) for name in SENSORS}
    labels = np.zeros(rows, dtype=int)
    if onset is not None:
        labels[onset:] = 101
    data["class"] = labels
    return pd.DataFrame(data)


def test_30_minute_early_warning_uses_only_pre_onset_rows(tmp_path):
    normal = tmp_path / "0"
    fault = tmp_path / "1"
    normal.mkdir()
    fault.mkdir()
    _frame(100 * STEP).to_parquet(normal / "WELL-NORMAL_20200101000000.parquet")
    _frame(100 * STEP, onset=80 * STEP).to_parquet(fault / "WELL-FAULT_20200101000000.parquet")

    x, y, groups, records = load_early_warning_rows(tmp_path)
    assert len(x) == len(y) == len(groups)
    assert int(y.sum()) == 10
    event = next(r for r in records if r["event_type"] == 1)
    assert event["positive_rows"] == 10
    assert event["positive_start"] == 60
    assert set(y.tolist()) == {0, 1}
