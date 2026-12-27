import numpy as np
import pandas as pd

from research.s_isie_apexasset import evaluate
from research.s_isie_apexasset.run_transfer import early_warning_summary


def _series(life, seed):
    rng = np.random.default_rng(seed)
    t = np.linspace(0.1, life, 150)
    rms = 0.1 * np.exp(2.0 * (t / life) ** 3) * np.exp(rng.normal(0, 0.02, len(t)))
    return pd.DataFrame({"t": t, "rul": life - t, "rms": rms})


def test_grouped_evaluation_holds_out_all_axes_of_a_physical_bearing():
    series = {
        ("xjtu", "35Hz", "B1", "H"): _series(10, 1),
        ("xjtu", "35Hz", "B1", "V"): _series(10, 2),
        ("xjtu", "35Hz", "B2", "H"): _series(12, 3),
        ("femto", "Learning", "B3", "H"): _series(14, 4),
    }
    out = evaluate.run_grouped(series, group_level="bearing")
    assert out["held_out"].nunique() == 3
    assert (out["n_bearings"] == 1).all()
    point = out[out.method == "point"].set_index("held_out")
    lower = out[out.method == "lower_bound"].set_index("held_out")
    assert (lower.unsafe_all <= point.unsafe_all + 1e-9).all()


def test_leave_one_dataset_out_produces_two_transfer_folds():
    series = {
        ("xjtu", "35Hz", "B1", "H"): _series(10, 1),
        ("xjtu", "35Hz", "B2", "H"): _series(12, 2),
        ("femto", "Learning", "B3", "H"): _series(14, 3),
        ("femto", "Full_Test", "B4", "V"): _series(16, 4),
    }
    out = evaluate.run_grouped(series, group_level="dataset")
    assert out["held_out"].nunique() == 2
    assert set(out.method) == {"constant_life", "point", "lower_bound"}


def test_sustained_rms_ratio_early_warning_separates_late_detection_from_early_alarm():
    t = np.linspace(6.1, 10.0, 40)
    life = 10.0
    late_hi = np.where(t >= 9.0, np.log(1.35), 0.0)
    early_hi = np.where(t >= 7.0, np.log(1.35), 0.0)
    series = {
        ("xjtu", "35Hz", "B1", "H"): pd.DataFrame({"t": t, "rul": life - t, "hi": late_hi}),
        ("xjtu", "35Hz", "B1", "V"): pd.DataFrame({"t": t, "rul": life - t, "hi": late_hi}),
        ("femto", "Learning", "B2", "H"): pd.DataFrame({"t": t, "rul": life - t, "hi": early_hi}),
    }
    out = early_warning_summary(series, thresholds=(1.2,), persistence=3, healthy_fraction=0.85)
    any_axis = next(x for x in out["thresholds"] if x["axis_policy"] == "any_axis")
    assert any_axis["detection_rate"] == 0.5
    assert any_axis["false_alarm_rate"] == 0.5
