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
    parser.add_argument("--output", type=Path, default=Path("research-data/intellilift/inference_output.csv"))
    args = parser.parse_args()
    bundle = joblib.load(args.model)
    frame = pd.read_parquet(args.parquet_file, columns=SENSORS + ["class"])
    result = score_frame(frame, bundle)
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
