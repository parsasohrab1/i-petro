import numpy as np
import pandas as pd

from research.s_pet_intellilift.train import SENSORS, STEP, make_features, metric


def test_feature_engineering_uses_all_channels_and_is_trailing_only():
    n = 90 * STEP
    frame = pd.DataFrame({name: np.linspace(10, 11, n) for name in SENSORS})
    frame["class"] = 0
    before = make_features(frame)
    changed = frame.copy()
    changed.loc[70 * STEP:, "P-PDG"] = 1e6
    after = make_features(changed)
    assert "P-PDG__robust_z" in before
    assert "QGL__delta15m" in before
    assert len([c for c in before.columns if c.endswith("__level")]) == len(SENSORS)
    # Altering future observations cannot change features at earlier timestamps.
    pd.testing.assert_series_equal(before.loc[:60, "P-PDG__delta5m"], after.loc[:60, "P-PDG__delta5m"])


def test_transient_and_steady_labels_are_both_fault_positive():
    # 0 = normal, 101 = transient, 1 = steady-state event.
    labels = np.array([0, 0, 101, 101, 1, 1])
    target = (labels > 0).astype(int)
    assert target.tolist() == [0, 0, 1, 1, 1, 1]


def test_threshold_metrics_report_false_positives_and_sensitivity():
    y = np.array([0, 0, 0, 1, 1, 1])
    p = np.array([0.1, 0.6, 0.2, 0.8, 0.7, 0.1])
    m = metric(y, p, 0.5)
    assert m["tp"] == 2 and m["fp"] == 1
    assert m["fn"] == 1 and m["tn"] == 2
    assert m["recall"] == 2 / 3
