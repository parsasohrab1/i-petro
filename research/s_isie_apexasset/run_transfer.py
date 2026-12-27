"""Independent XJTU-SY/FEMTO RUL transfer benchmark for ApexAsset."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

from . import evaluate, ims

def _trim_trailing_invalid(group: pd.DataFrame) -> pd.DataFrame:
    wide = group.pivot_table(index="snapshot", columns="axis", values="rms", aggfunc="median").sort_index()
    med = wide.median(axis=0)
    low = (wide < (0.1 * med)).all(axis=1).fillna(False)
    cutoff = wide.index.max()
    for snap in sorted(wide.index, reverse=True):
        if bool(low.loc[snap]):
            cutoff = snap - 1
        else:
            break
    return group[group["snapshot"] <= cutoff].copy()


def _to_series(frame: pd.DataFrame, dataset: str, sample_seconds: float) -> dict:
    output = {}
    group_cols = ["group", "bearing"]
    for (condition, bearing), physical in frame.groupby(group_cols, sort=True):
        physical = _trim_trailing_invalid(physical)
        if physical["snapshot"].nunique() < 120:
            continue
        life_snapshot = float(physical["snapshot"].max())
        life_h = life_snapshot * sample_seconds / 3600.0
        for axis, axis_df in physical.groupby("axis", sort=True):
            axis_df = axis_df.sort_values("snapshot").copy()
            # Run-in 1-10; use snapshots 11-60 as a label-free baseline.
            baseline_rows = axis_df[(axis_df.snapshot >= 11) & (axis_df.snapshot <= 60)]
            if len(baseline_rows) < 20:
                continue
            base = float(baseline_rows.rms.median())
            if not np.isfinite(base) or base <= 0:
                continue
            axis_df["hi"] = np.log(np.maximum(axis_df.rms.to_numpy(dtype=float), 1e-12) / base)
            axis_df["hi"] = axis_df["hi"].rolling(15, min_periods=1).median()
            monitor = axis_df[axis_df.snapshot >= 61].copy()
            if len(monitor) < 60:
                continue
            t = monitor.snapshot.to_numpy(dtype=float) * sample_seconds / 3600.0
            rul = np.maximum(life_h - t, 0.0)
            d = pd.DataFrame({
                "t": t, "rul": rul,
                "rms": monitor.rms.to_numpy(dtype=float),
                "hi": monitor.hi.to_numpy(dtype=float),
            })
            key = (dataset, str(condition), str(bearing), str(axis))
            output[key] = d.reset_index(drop=True)
    return output


def load_series(data_dir: Path) -> tuple[dict, dict]:
    xjtu = pd.read_csv(data_dir / "xjtu_features.csv")
    femto = pd.read_csv(data_dir / "femto_features.csv")
    # Dataset protocol: XJTU one snapshot/minute; FEMTO one snapshot/10 seconds.
    series = {}
    series.update(_to_series(xjtu, "xjtu", 60.0))
    series.update(_to_series(femto, "femto", 10.0))
    # Four documented NASA IMS failure bearings; timestamps are converted to operating hours.
    for run, bearing in ims.FAILED:
        d = ims.load_bearing(data_dir, run, bearing)
        if len(d) < 120:
            continue
        life_h = float(d.t.iloc[-1])
        base = float(d.rms.iloc[10:60].median())
        if not np.isfinite(base) or base <= 0:
            continue
        d = d.copy()
        d["hi"] = np.log(np.maximum(d.rms.to_numpy(dtype=float), 1e-12) / base)
        d["hi"] = d["hi"].rolling(15, min_periods=1).median()
        monitor = d.iloc[60:].copy()
        if len(monitor) < 60:
            continue
        series[("ims", run, f"B{bearing}", "aggregate")] = pd.DataFrame({
            "t": monitor.t.to_numpy(dtype=float),
            "rul": np.maximum(life_h - monitor.t.to_numpy(dtype=float), 0.0),
            "rms": monitor.rms.to_numpy(dtype=float),
            "hi": monitor.hi.to_numpy(dtype=float),
        }).reset_index(drop=True)
    counts = {}
    for key in series:
        counts[key[0]] = counts.get(key[0], set())
        counts[key[0]].add(key[:3])
    return series, {name: len(groups) for name, groups in counts.items()}


def _summary(frame: pd.DataFrame) -> dict:
    metrics = ["unsafe_all", "unsafe_final", "false_alert", "mae_h", "rmse_h", "mean_overestimate_h", "mean_underestimate_h", "mean_predicted_rul_h", "mean_true_rul_h", "coverage", "lower_bound_gap_h"]
    return {method: {m: float(values[m].mean()) for m in metrics}
            for method, values in frame.groupby("method")}


def early_warning_summary(series: dict, thresholds=(1.2, 1.5, 2.0), persistence=None, healthy_fraction=0.85):
    """Score sustained RMS-ratio alarms; the 85% life boundary is evaluation-only."""
    physical = {}
    for key, frame in series.items():
        group = key[:3] if isinstance(key, tuple) and len(key) >= 3 else key
        physical.setdefault(group, []).append(frame)
    events = []
    for threshold in thresholds:
        for policy in ("any_axis", "all_axes"):
            for group, axes in physical.items():
                life = max(float(d.t.iloc[-1] + d.rul.iloc[-1]) for d in axes)
                alarm_times = []
                persistence_used = []
                for d in axes:
                    ratio = np.exp(d.hi.to_numpy(dtype=float))
                    required = int(persistence) if persistence is not None else max(3, int(np.ceil(0.01 * len(d))))
                    persistence_used.append(required)
                    sustained = pd.Series(ratio >= threshold).rolling(required, min_periods=required).sum().ge(required)
                    hits = np.flatnonzero(sustained.to_numpy())
                    alarm_times.append(float(d.t.iloc[hits[0]]) if len(hits) else None)
                valid = [t for t in alarm_times if t is not None]
                if policy == "any_axis":
                    alarm = min(valid) if valid else None
                else:
                    alarm = max(valid) if len(valid) == len(axes) else None
                if alarm is None:
                    status, lead = "miss", None
                elif alarm <= healthy_fraction * life:
                    status, lead = "false_alarm", life - alarm
                else:
                    status, lead = "detected", life - alarm
                events.append({
                    "dataset": group[0] if isinstance(group, tuple) else "unknown",
                    "bearing_group": str(group), "threshold_ratio": float(threshold),
                    "axis_policy": policy, "alarm_time_h": alarm, "life_h": life,
                    "lead_time_h": lead, "status": status, "n_axes": len(axes), "persistence_snapshots": persistence_used,
                })
    event_frame = pd.DataFrame(events)
    summary = []
    for (threshold, policy), g in event_frame.groupby(["threshold_ratio", "axis_policy"]):
        summary.append({
            "threshold_ratio": float(threshold), "axis_policy": policy,
            "n_bearings": int(len(g)),
            "detection_rate": float((g.status == "detected").mean()),
            "false_alarm_rate": float((g.status == "false_alarm").mean()),
            "miss_rate": float((g.status == "miss").mean()),
            "mean_lead_time_h_detected": float(g.loc[g.status == "detected", "lead_time_h"].mean()) if (g.status == "detected").any() else None,
        })
    by_dataset = []
    for (dataset, threshold, policy), g in event_frame.groupby(["dataset", "threshold_ratio", "axis_policy"]):
        by_dataset.append({
            "dataset": dataset, "threshold_ratio": float(threshold), "axis_policy": policy,
            "n_bearings": int(len(g)),
            "detection_rate": float((g.status == "detected").mean()),
            "false_alarm_rate": float((g.status == "false_alarm").mean()),
            "miss_rate": float((g.status == "miss").mean()),
        })
    return {"thresholds": summary, "by_dataset": by_dataset, "events": events,
            "evaluation_only_healthy_boundary": healthy_fraction}


def run(data_dir: Path, output: Path) -> dict:
    series, bearing_counts = load_series(data_dir)
    if not series:
        raise RuntimeError("No evaluable NASA IMS/XJTU-SY/FEMTO bearing series were loaded.")
    lobo = evaluate.run_grouped(series, group_level="bearing", alpha=0.1)
    lodo = evaluate.run_grouped(series, group_level="dataset", alpha=0.1)
    result = {
        "product": "ApexAsset / bearing RUL and conservative warning",
        "source": {
            "repository": "https://github.com/bhavjeetsinghh/bearing-early-warning-transfer",
            "license": "MIT for code; original NASA IMS, XJTU-SY and FEMTO datasets remain under provider terms",
            "data_type": "derived time-domain feature tables, not raw vibration signals",
            "datasets": ["NASA IMS", "XJTU-SY", "FEMTO/PRONOSTIA"],
            "evaluable_bearings": bearing_counts,
            "series_axes": len(series),
        },
        "protocol": {
            "run_in_discarded": "snapshots 1-10",
            "baseline": "snapshots 11-60; per-axis median RMS, no failure labels used for baseline",
            "monitoring": "snapshot 61 onward",
            "alarm_persistence": "at least 1% of the monitored series (minimum 3 consecutive snapshots)",
            "invalid_tail": "trim trailing snapshots only when all axes are below 10% of their axis median RMS",
            "time_units": {"ims": "operating hours with long pauses collapsed", "xjtu": "1 snapshot/minute", "femto": "1 snapshot/10 seconds"},
            "outer_validation": "leave-one-physical-bearing-out; all axes from a held-out bearing stay outside training",
            "transfer_validation": "leave-one-dataset-out across NASA IMS, XJTU-SY and FEMTO",
            "uncertainty": "one-sided overestimation quantile calibrated with inner GroupKFold on training bearings only",
        },
        "lobo_summary": _summary(lobo),
        "lodo_summary": _summary(lodo),
        "early_warning": early_warning_summary(series),
        "leave_one_bearing_out": lobo.to_dict(orient="records"),
        "leave_one_dataset_out": lodo.to_dict(orient="records"),
        "readiness": "external run-to-failure feature benchmark only; not raw-signal validation or customer-site TRL 5",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("leave_one_bearing_out", "leave_one_dataset_out")}, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--output", default="research/s_isie_apexasset/transfer_results.json")
    args = parser.parse_args()
    run(Path(args.data_dir), Path(args.output))
