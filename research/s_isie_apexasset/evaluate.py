"""Leave-one-failure-out evaluation of the RUL lower bound on the four documented NASA IMS bearing failures."""
import numpy as np
import pandas as pd

from . import ims, rul

FINAL_H, ALERT_H = 48.0, 48.0


def metrics(d, pred):
    """unsafe = predicted RUL above the true RUL (an overestimate).
    unsafe_final: share of the last FINAL_H hours with an overestimate. false_alert: share of snapshots whose prediction is <= ALERT_H while the
    true RUL is more than 4 x ALERT_H. first_alert_true_rul: true remaining life at the first snapshot predicted <= ALERT_H (0 = never alerted)."""
    true = d.rul.to_numpy()
    hit = np.where(pred <= ALERT_H)[0]
    final = true <= FINAL_H
    return {"unsafe_all": float((pred > true).mean()),
            "unsafe_final": float((pred > true)[final].mean()) if final.any() else 0.0,
            "false_alert": float(((pred <= ALERT_H) & (true > 4 * ALERT_H)).mean()),
            "first_alert_true_rul": float(true[hit[0]]) if len(hit) else 0.0}


def run(folder, alpha=0.1, model_cls=rul.HIRegressor, series=None):
    series = series or {k: ims.load_bearing(folder, *k) for k in ims.FAILED}
    rows = []
    for held, d in series.items():
        train = [s for k, s in series.items() if k != held]
        pt = model_cls().fit(train).predict(d)
        q = rul.overestimation_quantile(model_cls, train, alpha)
        for name, pred in (("constant_life", rul.ConstantLife().fit(train).predict(d)), ("point", pt), ("lower_bound", rul.lower_bound(pt, q))):
            rows.append({"held_out": f"{held[0]}-B{held[1]}", "life_h": float(d.t.iloc[-1]), "method": name, "q_hours": q if name == "lower_bound" else np.nan, **metrics(d, pred)})
    return pd.DataFrame(rows)


def summary(r):
    return r.groupby("method")[["unsafe_all", "unsafe_final", "false_alert", "first_alert_true_rul"]].mean().round(3)


def _bearing_group(key):
    if isinstance(key, tuple):
        return key[:3] if len(key) >= 3 else key
    return key


def _grouped_quantile(model_cls, series, groups, alpha):
    """Inner grouped cross-validation: all axes from one physical bearing stay together."""
    from sklearn.model_selection import GroupKFold
    groups = np.asarray([str(g) for g in groups], dtype=object)
    unique = np.unique(groups)
    if len(unique) < 2:
        return 0.0
    splitter = GroupKFold(n_splits=min(3, len(unique)))
    errors = []
    for tr, va in splitter.split(np.zeros(len(series)), groups=groups):
        model = model_cls().fit([series[i] for i in tr])
        for i in va:
            errors.extend((model.predict(series[i]) - series[i].rul.to_numpy()).tolist())
    return float(max(np.quantile(np.asarray(errors), 1.0 - alpha), 0.0)) if errors else 0.0


def run_grouped(series, group_level="bearing", alpha=0.1, model_cls=rul.HIRegressor):
    """Grouped evaluation for multi-axis run-to-failure datasets.

    Keys should be (dataset, operating_group, bearing, axis). Leave-one-bearing-out
    keeps all axes of a physical bearing together; group_level='dataset' performs
    leave-one-dataset-out transfer. Threshold uncertainty is calibrated with
    grouped inner folds on training bearings only.
    """
    if not series:
        return pd.DataFrame()
    keys = list(series.keys())
    values = [series[k].reset_index(drop=True) for k in keys]
    bearing_groups = [_bearing_group(k) for k in keys]
    if group_level == "dataset":
        outer_groups = [k[0] if isinstance(k, tuple) else k for k in keys]
    elif group_level == "bearing":
        outer_groups = bearing_groups
    else:
        raise ValueError("group_level must be 'bearing' or 'dataset'")
    rows = []
    for held in sorted(set(outer_groups), key=str):
        train_idx = [i for i, g in enumerate(outer_groups) if g != held]
        test_idx = [i for i, g in enumerate(outer_groups) if g == held]
        if len(train_idx) < 2 or not test_idx:
            continue
        train = [values[i] for i in train_idx]
        train_groups = [bearing_groups[i] for i in train_idx]
        model = model_cls().fit(train)
        q = _grouped_quantile(model_cls, train, train_groups, alpha)
        truth, point, lower = [], [], []
        for i in test_idx:
            d = values[i]
            y = d.rul.to_numpy(dtype=float)
            p = np.maximum(model.predict(d), 0.0)
            lb = rul.lower_bound(p, q)
            truth.extend(y.tolist()); point.extend(p.tolist()); lower.extend(lb.tolist())
        y = np.asarray(truth); point = np.asarray(point); lower = np.asarray(lower)
        constant = np.concatenate([rul.ConstantLife().fit(train).predict(values[i]) for i in test_idx])
        life_h = float(max((values[i].t.iloc[-1] + values[i].rul.iloc[-1]) for i in test_idx))
        for method, pred in (("constant_life", constant), ("point", point), ("lower_bound", lower)):
            m = metrics(pd.DataFrame({"rul": y, "t": np.zeros(len(y))}), pred)
            err = pred - y
            rows.append({
                "held_out": str(held), "life_h": life_h, "method": method,
                "q_hours": q if method == "lower_bound" else np.nan,
                **m, "mae_h": float(np.mean(np.abs(err))),
                "rmse_h": float(np.sqrt(np.mean(err ** 2))),
                "mean_overestimate_h": float(np.mean(np.maximum(err, 0.0))),
                "mean_underestimate_h": float(np.mean(np.maximum(-err, 0.0))),
                "mean_predicted_rul_h": float(np.mean(pred)),
                "mean_true_rul_h": float(np.mean(y)),
                "coverage": float(np.mean(err <= 1e-9)),
                "lower_bound_gap_h": float(np.mean(point - lower)) if method == "lower_bound" else 0.0,
                "n_points": int(len(y)),
                "n_bearings": int(len(set(bearing_groups[i] for i in test_idx))),
            })
    return pd.DataFrame(rows)
