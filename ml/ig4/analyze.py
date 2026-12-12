"""Round-4 analysis: CIs, TOST, two-source uncertainty, per-class, thresholds, calibration."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

import ig_core as C
from ig4 import stats

ROOT = Path(__file__).resolve().parent.parent


def out_dir(ds):
    return ROOT / "outputs" / ds / "round4"


def load_probs(o, model):
    stem = model.replace("[", "_").replace("]", "")
    te, va = [], []
    for f in sorted(o.glob(f"probs_{stem}_seed*.npz")):
        if "_val_" in f.name:
            continue
        z = np.load(f)
        p = z["prob"]
        if p.ndim == 2 and p.shape[1] == 2:
            p = p[:, 1]
        te.append(p)
        v = z["val"] if "val" in z.files else None
        if v is not None and v.ndim == 2 and v.shape[1] == 2:
            v = v[:, 1]
        va.append(v)
    return te, va


def nll(y, P):
    P = np.asarray(P, dtype=np.float64)
    if P.ndim == 1:
        p = np.clip(P, 1e-12, 1 - 1e-12)
        return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    P = np.clip(P, 1e-12, 1)
    return float(-np.mean(np.log(P[np.arange(len(y)), y])))


def brier(y, P):
    P = np.asarray(P, dtype=np.float64)
    if P.ndim == 1:
        return float(np.mean((P - y) ** 2))
    return float(np.mean(np.sum((P - np.eye(P.shape[1])[y]) ** 2, axis=1)))


def ece(y, P, bins=15):
    P = np.asarray(P, dtype=np.float64)
    if P.ndim == 1:
        conf = np.maximum(P, 1 - P)
        acc = ((P >= 0.5).astype(int) == y).astype(float)
    else:
        conf = P.max(1)
        acc = (P.argmax(1) == y).astype(float)
    edges = np.linspace(0, 1, bins + 1)
    v = 0.0
    for i in range(bins):
        m = (conf >= edges[i]) & (conf < edges[i + 1] if i < bins - 1 else conf <= 1)
        if m.sum():
            v += m.mean() * abs(acc[m].mean() - conf[m].mean())
    return float(v)


def _logit(p):
    p = np.clip(np.asarray(p, dtype=np.float64), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def fit_temperature(Pva, yva):
    if ece(yva, Pva) < 0.02:
        return 1.0
    if Pva.ndim == 1:
        z = _logit(Pva)

        def obj(lt):
            return nll(yva, 1 / (1 + np.exp(-z / np.exp(lt))))
    else:
        lp = np.log(np.clip(Pva, 1e-12, 1))

        def obj(lt):
            T = np.exp(lt)
            q = lp / T
            q -= q.max(1, keepdims=True)
            q = np.exp(q)
            q /= q.sum(1, keepdims=True)
            return nll(yva, q)
    r = minimize_scalar(obj, bounds=(np.log(0.5), np.log(2.0)), method="bounded")
    T = float(np.exp(r.x))
    return T if obj(np.log(T)) < obj(0.0) - 1e-6 else 1.0


def apply_temperature(P, T):
    if P.ndim == 1:
        return 1 / (1 + np.exp(-_logit(P) / T))
    lp = np.log(np.clip(P, 1e-12, 1)) / T
    lp -= lp.max(1, keepdims=True)
    q = np.exp(lp)
    return q / q.sum(1, keepdims=True)


def fit_platt(Pva, yva):
    """Binary only: logistic regression on the validation logit."""
    if Pva.ndim > 1:
        return None
    lr = LogisticRegression()
    lr.fit(_logit(Pva).reshape(-1, 1), yva)
    return lr


def apply_platt(lr, P):
    return lr.predict_proba(_logit(P).reshape(-1, 1))[:, 1]


def fit_isotonic(Pva, yva):
    if Pva.ndim > 1:
        models = []
        for c in range(Pva.shape[1]):
            ir = IsotonicRegression(out_of_bounds="clip")
            ir.fit(Pva[:, c], (yva == c).astype(int))
            models.append(ir)
        return models
    ir = IsotonicRegression(out_of_bounds="clip")
    ir.fit(Pva, yva)
    return ir


def apply_isotonic(model, P):
    if isinstance(model, list):
        cols = [m.predict(P[:, c]) for c, m in enumerate(model)]
        q = np.column_stack(cols) + 1e-9
        return q / q.sum(1, keepdims=True)
    return np.clip(model.predict(P), 1e-6, 1 - 1e-6)


def main(ds):
    o = out_dir(ds)
    finals = pd.read_csv(o / "finals.csv")
    yte = None
    # labels come from the dataset loader
    import ig_data as D
    if ds == "FordA":
        d = D.load_forda()
    elif ds == "CWRU":
        d = D.load_cwru("0.007")
    else:
        from ig4 import paderborn
        d = paderborn.load_paderborn()
    yte, yva = d["yte"], d["yva"]
    n_classes = d["meta"]["n_classes"]

    rows, cal_rows, pc_rows, thr_rows = [], [], [], []
    store = {}
    for model in finals.model.unique():
        te, va = load_probs(o, model)
        if not te:
            continue
        store[model] = (te, va)
        f1s = [stats.macro_f1(yte, p) for p in te]
        two = stats.two_source(yte, te, kind="f1")
        rows.append(dict(model=model, f1_mean=float(np.mean(f1s)),
                         f1_sd=float(np.std(f1s, ddof=1)), f1_lo=two["lo"], f1_hi=two["hi"],
                         var_seed=two["var_seed"], var_test=two["var_test"],
                         share_seed=two["share_seed"]))
        # per-class (first seed)
        for r in stats.per_class(yte, te[0], d["meta"]["classes"]):
            pc_rows.append(dict(model=model, **r))
        # thresholds chosen on validation, applied to test
        if n_classes == 2 and va[0] is not None:
            tr = stats.threshold_report(yva, va[0], target_recall=0.95, costs=(1, 5, 10))
            for k, v in tr.items():
                pred = (te[0] >= v["threshold"]).astype(int)
                thr_rows.append(dict(model=model, rule=k, threshold=v["threshold"],
                                     fn=int(((yte == 1) & (pred == 0)).sum()),
                                     fp=int(((yte == 0) & (pred == 1)).sum())))
        # calibration: temperature, Platt (binary), isotonic
        if va[0] is None:
            continue
        T = fit_temperature(va[0], yva)
        pl = fit_platt(va[0], yva)
        iso = fit_isotonic(va[0], yva)
        variants = {"raw": te[0], "temperature": apply_temperature(te[0], T)}
        if pl is not None:
            variants["platt"] = apply_platt(pl, te[0])
        variants["isotonic"] = apply_isotonic(iso, te[0])
        for name, p in variants.items():
            cal_rows.append(dict(model=model, calibrator=name, T=T,
                                 nll=nll(yte, p), brier=brier(yte, p),
                                 ece15=ece(yte, p, 15), ece10=ece(yte, p, 10)))

    pd.DataFrame(rows).to_csv(o / "stats_ci.csv", index=False)
    pd.DataFrame(cal_rows).to_csv(o / "calibration.csv", index=False)
    pd.DataFrame(pc_rows).to_csv(o / "per_class.csv", index=False)
    pd.DataFrame(thr_rows).to_csv(o / "thresholds.csv", index=False)

    # TOST on pairs of interest
    pairs = [("CNN1D", "TCN"), ("LogReg[v3]", "RF[v3]"),
             ("LogReg[v3]", "CNN1D"), ("RF[v3]", "CNN1D"),
             ("LogReg[v3]", "Inception1D")]
    trows = []
    for a, b in pairs:
        if a in store and b in store:
            for delta in (0.01, 0.02):
                r = stats.tost(yte, store[a][0][0], store[b][0][0], delta=delta)
                trows.append(dict(a=a, b=b, **r))
    pd.DataFrame(trows).to_csv(o / "tost.csv", index=False)

    print(pd.DataFrame(rows).round(4).to_string(index=False))
    print()
    print(pd.DataFrame(trows).round(4).to_string(index=False))
    print()
    print(pd.DataFrame(cal_rows).round(4).to_string(index=False))


if __name__ == "__main__":
    import sys
    main(sys.argv[1])
