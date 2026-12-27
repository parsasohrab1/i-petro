import numpy as np
import pandas as pd

from research.s_process_twin_realdata.run import (
    LABEL, choose_group_oof_threshold, feature_frame, metric_pack,
)


def test_feature_frame_excludes_time_and_target_and_casts_boolean():
    df = pd.DataFrame({
        "Time": ["00:00", "00:01"],
        LABEL: [0, 1],
        "Label (advanced/all)": [0, 1],
        "sensor": [1.2, 2.3],
        "valve_open": [True, False],
    })
    x = feature_frame(df)
    assert list(x.columns) == ["sensor", "valve_open"]
    assert x["valve_open"].dtype.kind == "f"
    assert x["valve_open"].tolist() == [1.0, 0.0]


def test_metric_pack_reports_confusion_and_rank_metrics():
    y = np.array([0, 0, 1, 1])
    pred = np.array([0, 1, 1, 1])
    score = np.array([0.1, 0.6, 0.7, 0.9])
    m = metric_pack(y, pred, score)
    assert m["confusion_matrix"] == {"tn": 1, "fp": 1, "fn": 0, "tp": 2}
    assert m["recall"] == 1.0
    assert 0.0 <= m["roc_auc"] <= 1.0


def test_threshold_selection_uses_grouped_oof_and_records_false_alarm_target():
    rng = np.random.default_rng(7)
    groups = np.repeat(["op_a", "op_b", "op_c"], 80)
    x = rng.normal(size=(len(groups), 3))
    y = (x[:, 0] + 0.25 * x[:, 1] > 1.0).astype(int)
    threshold, info = choose_group_oof_threshold(x, y, groups)
    assert np.isfinite(threshold)
    assert info["folds"] == 3
    assert info["oof_rows"] == len(y)
    assert info["target_false_alarm_rate"] == 0.10
    assert info["selection"] in {
        "max_recall_subject_to_oof_false_alarm_rate_le_10pct",
        "minimum_oof_false_alarm_fallback",
    }
