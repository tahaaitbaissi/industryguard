"""F2 + G5: bootstrap CIs, paired bootstrap, calibration (fast numpy metrics).

No retraining: saved test probabilities (+ saved models for validation probabilities).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import torch
from scipy.stats import rankdata

import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
SEEDS = [0, 1, 2]
(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()
F = {fs: (C.FEATURE_FN[fs](Xtr), C.FEATURE_FN[fs](Xva), C.FEATURE_FN[fs](Xte))
     for fs in ("v1", "v2")}
Y = yte.astype(np.int8)


# ------------------------------------------------------------ fast metrics
def fast_acc(y, pred):
    return float(np.mean(pred == y))


def fast_f1_macro(y, pred):
    y = y.astype(bool); pred = pred.astype(bool)
    tp1 = np.count_nonzero(pred & y); fp1 = np.count_nonzero(pred & ~y)
    fn1 = np.count_nonzero(~pred & y)
    tp0 = np.count_nonzero(~pred & ~y); fp0 = np.count_nonzero(~pred & y)
    fn0 = np.count_nonzero(pred & ~y)
    f1s = []
    for tp, fp, fn in ((tp1, fp1, fn1), (tp0, fp0, fn0)):
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1s.append(2 * p * r / (p + r) if (p + r) else 0.0)
    return float(np.mean(f1s))


def fast_auc(y, p):
    y = y.astype(bool)
    r = rankdata(p)
    n1 = int(y.sum()); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


METRICS = {"accuracy": fast_acc, "f1_macro": fast_f1_macro, "roc_auc": fast_auc}


def bootstrap(y, preds, probs, n_boot=10000, seed=0):
    rng = np.random.RandomState(seed)
    n = len(y)
    out = {k: np.empty(n_boot) for k in METRICS}
    for b in range(n_boot):
        idx = rng.randint(0, n, n)
        yy = y[idx]
        if yy.min() == yy.max():
            for k in out:
                out[k][b] = np.nan
            continue
        for k, fn in METRICS.items():
            if k == "roc_auc":
                out[k][b] = np.mean([fn(yy, p[idx]) for p in probs])
            else:
                out[k][b] = np.mean([fn(yy, pr[idx]) for pr in preds])
    return out


# ------------------------------------------------------------------ registry
def probs_for(key):
    if key in ("LogReg-v1", "RF-v1"):
        name = "LogReg" if key.startswith("LogReg") else "RandomForest"
        p = json.loads((OUT2 / f"best_{name}_v1.json").read_text())
        te, va = [], []
        for s in SEEDS:
            pipe = joblib.load(OUT / f"model_{name}_seed{s}.joblib")
            te.append(pipe.predict_proba(F["v1"][2])[:, 1])
            va.append(pipe.predict_proba(F["v1"][1])[:, 1])
        return te, va, dict(features="v1", params=p, family="classical")
    if key in ("LogReg-v2", "RF-v2"):
        name = "LogReg" if key.startswith("LogReg") else "RandomForest"
        p = json.loads((OUT2 / f"best_{name}_v2.json").read_text())
        te = [np.load(OUT2 / f"probs_test_{name}_v2_seed{s}.npy") for s in SEEDS]
        va = [np.load(OUT2 / f"probs_val_{name}_v2_seed{s}.npy") for s in SEEDS]
        return te, va, dict(features="v2", params=p, family="classical")
    if key in ("CNN1D", "TCN"):
        params = C.BEST_V1[key]
        te, va = [], []
        for s in SEEDS:
            model = C.build_nn(key, params)
            model.load_state_dict(torch.load(OUT / f"model_{key}_seed{s}.pt", map_location="cpu", weights_only=True))
            model.eval()
            te.append(C.predict_proba_nn(model, Xte))
            va.append(C.predict_proba_nn(model, Xva))
        return te, va, dict(features="raw", params=params, family="deep")
    if key in ("CNN1D-ext", "TCN-ext"):
        name = key.replace("-ext", "")
        pth = OUT2 / f"best_{name}_ext.json"
        params = json.loads(pth.read_text()) if pth.exists() else C.BEST_V1[name]
        te = [np.load(OUT2 / f"probs_test_{name}_ext_seed{s}.npy") for s in SEEDS]
        va = [np.load(OUT2 / f"probs_val_{name}_ext_seed{s}.npy") for s in SEEDS]
        return te, va, dict(features="raw", params=params, family="deep")
    raise KeyError(key)


KEYS = ["LogReg-v1", "RF-v1", "LogReg-v2", "RF-v2", "CNN1D", "TCN"]
if (OUT2 / "probs_test_CNN1D_ext_seed0.npy").exists():
    KEYS.append("CNN1D-ext")
if (OUT2 / "probs_test_TCN_ext_seed0.npy").exists():
    KEYS.append("TCN-ext")
store, rows, per_seed_rows, calib_rows, reliability_rows = {}, [], [], [], []

for key in KEYS:
    te, va, meta = probs_for(key)
    store[key] = (te, va, meta)
    preds = [(p >= 0.5).astype(np.int8) for p in te]
    boot = bootstrap(Y, preds, te, n_boot=10000, seed=123)
    for mname, vals in boot.items():
        lo, hi = np.nanpercentile(vals, [2.5, 97.5])
        point = float(np.mean([METRICS[mname](Y, pr if mname != "roc_auc" else p)
                               for pr, p in zip(preds, te)]))
        per_seed = [METRICS[mname](Y, pr if mname != "roc_auc" else p)
                    for pr, p in zip(preds, te)]
        rows.append(dict(model=key, metric=mname, mean=point,
                         std_seeds=float(np.std(per_seed, ddof=1)),
                         ci_lo=float(lo), ci_hi=float(hi)))
    for s, (p, vp) in enumerate(zip(te, va)):
        m = C.classification_metrics(yte, p)
        mv = C.classification_metrics(yva, vp)
        per_seed_rows.append(dict(model=key, seed=s,
                                  **{f"test_{k}": v for k, v in m.items()},
                                  **{f"val_{k}": v for k, v in mv.items()}))
        T, _ = C.fit_temperature(yva, vp)
        p_cal = C.apply_temperature(p, T)
        ece_b, tab = C.ece_binary(yte, p)
        ece_a, _ = C.ece_binary(yte, p_cal)
        calib_rows.append(dict(model=key, seed=s,
                               nll_before=C.nll_binary(yte, p),
                               nll_after=C.nll_binary(yte, p_cal),
                               brier_before=C.brier_binary(yte, p),
                               brier_after=C.brier_binary(yte, p_cal),
                               ece_before=ece_b, ece_after=ece_a, temperature=T))
        if s == 0:
            for _, r in tab.iterrows():
                reliability_rows.append(dict(model=key, **r.to_dict()))
    print(f"done {key}", flush=True)

pd.DataFrame(rows).to_csv(OUT2 / "bootstrap_ci.csv", index=False)
pd.DataFrame(per_seed_rows).to_csv(OUT2 / "per_seed.csv", index=False)
pd.DataFrame(calib_rows).to_csv(OUT2 / "calibration.csv", index=False)
pd.DataFrame(reliability_rows).to_csv(OUT2 / "reliability.csv", index=False)

piv = pd.DataFrame(rows).pivot(index="model", columns="metric", values="mean")
ci = pd.DataFrame(rows)
print("\n=== point estimates ===")
print(piv.round(4).to_string())
print("\n=== 95% bootstrap CIs ===")
for _, r in ci.iterrows():
    print(f"  {r['model']:12s} {r['metric']:9s} {r['mean']:.4f} "
          f"[{r['ci_lo']:.4f}, {r['ci_hi']:.4f}]  sd_seeds={r['std_seeds']:.4f}")

cal = pd.DataFrame(calib_rows)
print("\n=== calibration (mean over seeds) ===")
print(cal.groupby("model")[["nll_before", "nll_after", "brier_before", "brier_after",
                            "ece_before", "ece_after", "temperature"]].mean().round(4).to_string())

# --------------------------------------------------------- paired bootstrap
pairs = [("TCN", "CNN1D"), ("RF-v2", "TCN"), ("LogReg-v2", "RF-v2"),
         ("RF-v2", "RF-v1"), ("LogReg-v2", "LogReg-v1"), ("RF-v2", "CNN1D")]
if "CNN1D-ext" in KEYS:
    pairs += [("CNN1D-ext", "TCN"), ("CNN1D-ext", "CNN1D"), ("RF-v2", "CNN1D-ext")]
prow = []
rng_pairs = np.random.RandomState(321)
n = len(Y)
idx_list = [rng_pairs.randint(0, n, n) for _ in range(10000)]
for a, b in pairs:
    pa, pb = store[a][0][0], store[b][0][0]
    for mname, fn in METRICS.items():
        d = np.empty(10000)
        for i, idx in enumerate(idx_list):
            yy = Y[idx]
            if yy.min() == yy.max():
                d[i] = np.nan
                continue
            if mname == "roc_auc":
                d[i] = fn(yy, pa[idx]) - fn(yy, pb[idx])
            else:
                d[i] = (fn(yy, (pa[idx] >= 0.5).astype(np.int8))
                        - fn(yy, (pb[idx] >= 0.5).astype(np.int8)))
        dd = d[~np.isnan(d)]
        lo, hi = np.percentile(dd, [2.5, 97.5])
        p = 2 * min((dd <= 0).mean(), (dd >= 0).mean())
        prow.append(dict(comparison=f"{a} - {b}", metric=mname, delta=float(dd.mean()),
                         ci_lo=float(lo), ci_hi=float(hi), p_value=float(min(p, 1.0))))
pd.DataFrame(prow).to_csv(OUT2 / "paired_bootstrap.csv", index=False)
print("\n=== paired bootstrap (seed-0 probabilities, 10k resamples) ===")
print(pd.DataFrame(prow).round(4).to_string(index=False))

mrows = []
for a, b in pairs:
    wa = (store[a][0][0] >= 0.5).astype(int) != yte
    wb = (store[b][0][0] >= 0.5).astype(int) != yte
    n10, n01, p = C.mcnemar_exact(wa, wb)
    mrows.append(dict(a=a, b=b, a_only=int(n10), b_only=int(n01), p_value=p))
pd.DataFrame(mrows).to_csv(OUT2 / "mcnemar.csv", index=False)
print("\n=== McNemar (seed 0) ===")
print(pd.DataFrame(mrows).round(4).to_string(index=False))
