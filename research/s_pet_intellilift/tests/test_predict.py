import numpy as np
import pandas as pd

from research.s_pet_intellilift.train import SENSORS, STEP, WARMUP_SAMPLES, make_features
from research.s_pet_intellilift.predict import score_frame, add_event_type_predictions


class _DummyModel:
    def predict_proba(self, x):
        p = np.full(len(x), 0.1)
        p[WARMUP_SAMPLES:WARMUP_SAMPLES+3] = [0.1, 0.55, 0.8]
        return np.column_stack([1 - p, p])


def test_inference_maps_probabilities_to_non_actuating_review_states():
    frame = pd.DataFrame({name: np.ones(33 * STEP) for name in SENSORS})
    frame["class"] = 0
    bundle = {"model": _DummyModel(), "features": list(make_features(frame).columns),
              "baseline_warmup_samples": WARMUP_SAMPLES}
    out = score_frame(frame, bundle, watch_threshold=0.5, alarm_threshold=0.7)
    assert out["status"].iloc[:WARMUP_SAMPLES].eq("warmup").all()
    assert out["status"].iloc[WARMUP_SAMPLES:WARMUP_SAMPLES+3].tolist() == ["normal", "watch", "review_required"]
    assert out["event_probability"].iloc[:WARMUP_SAMPLES].isna().all()
    assert out["sampling_interval_seconds"].eq(STEP).all()


class _DummyEventModel:
    classes_ = np.array([2, 4, 8])

    def predict_proba(self, x):
        return np.tile([0.1, 0.7, 0.2], (len(x), 1))


def test_event_type_classifier_runs_only_on_review_required_rows():
    frame = pd.DataFrame({name: np.ones(33 * STEP) for name in SENSORS})
    frame["class"] = 0
    binary = {"model": _DummyModel(), "features": list(make_features(frame).columns),
              "baseline_warmup_samples": WARMUP_SAMPLES}
    event_type = {"model": _DummyEventModel(), "features": list(make_features(frame).columns),
                  "event_classes": [2, 4, 8]}
    scores = score_frame(frame, binary)
    out = add_event_type_predictions(frame, scores, event_type)
    assert out.loc[WARMUP_SAMPLES+2, "status"] == "review_required"
    assert out.loc[WARMUP_SAMPLES+2, "predicted_event_type"] == 4
    assert out.loc[WARMUP_SAMPLES+1, "predicted_event_type"] is pd.NA or pd.isna(out.loc[WARMUP_SAMPLES+1, "predicted_event_type"])
    assert out.loc[:WARMUP_SAMPLES-1, "predicted_event_type"].isna().all()


from research.s_pet_intellilift.predict import apply_alarm_persistence


def test_alarm_persistence_uses_dwell_time_and_hysteresis():
    scores = pd.DataFrame({
        "event_probability": [np.nan, 0.8, 0.2, 0.75, 0.82, 0.6, 0.4, 0.3, 0.9, 0.91],
        "status": ["warmup", "review_required", "normal", "review_required",
                   "review_required", "watch", "normal", "normal",
                   "review_required", "review_required"],
    })
    out = apply_alarm_persistence(scores, alarm_threshold=0.7, clear_threshold=0.5,
                                  activate_samples=2, clear_samples=2)
    assert out["alarm_transition"].tolist() == [
        "none", "none", "none", "none", "raised", "none", "none", "cleared",
        "none", "raised"
    ]
    assert out["alarm_state"].tolist() == [
        "warmup", "inactive", "inactive", "inactive", "active", "active",
        "active", "inactive", "inactive", "active"
    ]
    assert out["alarm_episode_id"].iloc[4] == 1
    assert out["alarm_episode_id"].iloc[9] == 2


def test_alarm_persistence_rejects_invalid_hysteresis():
    scores = pd.DataFrame({"event_probability": [0.8], "status": ["review_required"]})
    import pytest
    with pytest.raises(ValueError):
        apply_alarm_persistence(scores, alarm_threshold=0.5, clear_threshold=0.6)
