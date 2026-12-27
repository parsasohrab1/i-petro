"""Offline inference entry point for IntelliLift research models."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from .train import make_features, SENSORS


def score_frame(frame: pd.DataFrame, bundle: dict, watch_threshold: float = 0.50,
                alarm_threshold: float = 0.70) -> pd.DataFrame:
    if alarm_threshold <= watch_threshold:
        raise ValueError("alarm_threshold must be greater than watch_threshold")
    features = make_features(frame).reindex(columns=bundle["features"])
    probability = bundle["model"].predict_proba(features)[:, 1]
    warmup = np.arange(len(probability)) < int(bundle.get("baseline_warmup_samples", 10))
    probability[warmup] = np.nan
    status = np.where(warmup, "warmup",
             np.where(probability >= alarm_threshold, "review_required",
             np.where(probability >= watch_threshold, "watch", "normal")))
    return pd.DataFrame({
        "sample_index": np.arange(len(probability)),
        "event_probability": probability,
        "status": status,
        "sampling_interval_seconds": int(bundle.get("sampling_seconds", 180)),
    })


def apply_alarm_persistence(scores: pd.DataFrame, alarm_threshold: float = 0.70,
                            clear_threshold: float = 0.50, activate_samples: int = 2,
                            clear_samples: int = 2) -> pd.DataFrame:
    """Convert noisy point scores into alarm episodes using dwell time and hysteresis.

    Samples are assumed to be equally spaced. Activation requires consecutive
    probabilities >= alarm_threshold; clearing requires consecutive probabilities
    < clear_threshold. Warm-up/invalid samples never activate an alarm.
    """
    if not 0 <= clear_threshold < alarm_threshold <= 1:
        raise ValueError("Require 0 <= clear_threshold < alarm_threshold <= 1")
    if activate_samples < 1 or clear_samples < 1:
        raise ValueError("Persistence lengths must be positive integers")
    out = scores.copy()
    probability = out["event_probability"].to_numpy(dtype=float)
    warmup = out["status"].eq("warmup").to_numpy()
    active = False
    high_run = low_run = 0
    episode = 0
    states, transitions, episode_ids = [], [], []
    for i, p in enumerate(probability):
        transition = "none"
        if warmup[i] or not np.isfinite(p):
            high_run = low_run = 0
            state = "warmup" if warmup[i] else ("active" if active else "inactive")
        elif not active:
            high_run = high_run + 1 if p >= alarm_threshold else 0
            low_run = 0
            if high_run >= activate_samples:
                active = True
                episode += 1
                transition = "raised"
                high_run = 0
            state = "active" if active else "inactive"
        else:
            low_run = low_run + 1 if p < clear_threshold else 0
            high_run = 0
            if low_run >= clear_samples:
                active = False
                transition = "cleared"
                low_run = 0
            state = "active" if active else "inactive"
        states.append(state)
        transitions.append(transition)
        episode_ids.append(episode if episode else pd.NA)
    out["alarm_state"] = states
    out["alarm_transition"] = transitions
    out["alarm_episode_id"] = pd.array(episode_ids, dtype="Int64")
    out["alarm_activation_samples"] = int(activate_samples)
    out["alarm_clear_samples"] = int(clear_samples)
    return out


def add_event_type_predictions(frame: pd.DataFrame, scores: pd.DataFrame,
                               bundle: dict) -> pd.DataFrame:
    """Classify only high-risk review rows; classifier was trained on labelled event rows."""
    features = make_features(frame).reindex(columns=bundle["features"])
    probabilities = bundle["model"].predict_proba(features)
    classes = np.asarray(bundle.get("event_classes", bundle["model"].classes_), dtype=int)
    predicted = classes[np.argmax(probabilities, axis=1)]
    confidence = probabilities.max(axis=1)
    review = scores["status"].eq("review_required").to_numpy()
    warmup = scores["status"].eq("warmup").to_numpy()
    predicted_out = np.full(len(scores), np.nan)
    confidence_out = np.full(len(scores), np.nan)
    predicted_out[review] = predicted[review]
    confidence_out[review] = confidence[review]
    predicted_out[warmup] = np.nan
    confidence_out[warmup] = np.nan
    out = scores.copy()
    out["predicted_event_type"] = pd.array(predicted_out, dtype="Int64")
    out["event_type_confidence"] = confidence_out
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("parquet_file", type=Path)
    parser.add_argument("--model", type=Path, default=Path("research-data/intellilift/intellilift_event_model.joblib"))
    parser.add_argument("--event-type-model", type=Path, default=None)
    parser.add_argument("--alarm-threshold", type=float, default=0.70)
    parser.add_argument("--clear-threshold", type=float, default=0.50)
    parser.add_argument("--activate-samples", type=int, default=2)
    parser.add_argument("--clear-samples", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("research-data/intellilift/inference_output.csv"))
    args = parser.parse_args()
    bundle = joblib.load(args.model)
    frame = pd.read_parquet(args.parquet_file, columns=SENSORS + ["class"])
    result = score_frame(frame, bundle, alarm_threshold=args.alarm_threshold)
    result = apply_alarm_persistence(result, alarm_threshold=args.alarm_threshold,
                                     clear_threshold=args.clear_threshold,
                                     activate_samples=args.activate_samples,
                                     clear_samples=args.clear_samples)
    if args.event_type_model is not None:
        event_bundle = joblib.load(args.event_type_model)
        result = add_event_type_predictions(frame, result, event_bundle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    summary = {
        "input": args.parquet_file.name,
        "samples": len(result),
        "review_required": int((result.status == "review_required").sum()),
        "watch": int((result.status == "watch").sum()),
        "normal": int((result.status == "normal").sum()),
        "output": str(args.output),
        "warning": "Research-only thresholds; not approved for live control or autonomous intervention."
    }
    if "predicted_event_type" in result:
        summary["event_type_predictions"] = int(result["predicted_event_type"].notna().sum())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
