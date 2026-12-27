import numpy as np
import pandas as pd

from research.s_process_twin_realdata.run_batch_distillation import (
    LABEL, build_features, metrics, select_threshold_oof,
)


def test_build_features_joins_modalities_and_excludes_labels():
    times = ["10:00:00", "10:00:01", "10:00:02", "10:00:03"]
    sensor = pd.DataFrame({"Time": times, "T701": [20.0, 21.0, 22.0, 23.0]})
    actuator = pd.DataFrame({"Time": times, "H701": [1.0, 1.0, 2.0, 2.0]})
    uncertainty = pd.DataFrame({"Time": times, "u_T701": [0.1, 0.1, 0.2, 0.2],
        "Data_interpolated": [0, 0, 1, 0]})
    labels = pd.DataFrame({"Time": times, LABEL: [0, 0, 1, 1]})
    x, y, original_rows = build_features(sensor, actuator, uncertainty, labels, sample_stride=1)
    assert len(x) == 4
    assert original_rows == 4
    assert "u_T701" in x and "Data_interpolated" in x
    x5, y5, n5 = build_features(sensor, actuator, uncertainty, labels, sample_stride=2)
    assert len(x5) == 2 and n5 == 4 and y5.tolist() == [0, 1]
    assert y.tolist() == [0, 0, 1, 1]
    assert "T701" in x and "H701" in x
    assert "T701__diff1" in x and "H701__mean10" in x
    assert "Time" not in x and LABEL not in x


def test_metrics_counts_anomalies_and_false_alarms():
    y = np.array([0, 0, 1, 1])
    pred = np.array([0, 1, 1, 1])
    score = np.array([0.1, 0.6, 0.7, 0.9])
    m = metrics(y, pred, score)
    assert m["confusion_matrix"] == {"tn": 1, "fp": 1, "fn": 0, "tp": 2}
    assert m["recall"] == 1.0


def test_threshold_selection_is_grouped_and_records_oof_fpr():
    rng = np.random.default_rng(42)
    groups = np.repeat(["mix_a/op1", "mix_a/op2", "mix_b/op1"], 100)
    x = rng.normal(size=(len(groups), 4))
    y = (x[:, 0] + x[:, 1] * 0.3 > 0.9).astype(int)
    threshold, info = select_threshold_oof(x, y, groups)
    assert np.isfinite(threshold)
    assert info["folds"] == 2
    assert info["oof_rows"] == len(y)
    assert info["target_false_alarm_rate"] == 0.10
