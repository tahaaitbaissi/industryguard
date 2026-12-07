"""Round-4 statistics: TOST equivalence, two-source uncertainty, per-class metrics."""
from __future__ import annotations
import numpy as np
from sklearn.metrics import (f1_score, precision_score, recall_score, confusion_matrix,
                             roc_auc_score, average_precision_score)


def macro_f1(y, p):
    pred = p.argmax(1) if np.ndim(p) > 1 else (p >= 0.5).astype(int)
    return f1_score(y, pred, average="macro")


def _metric(y, p, kind):
    pred = p.argmax(1) if np.ndim(p) > 1 else (p >= 0.5).astype(int)
    if kind == "f1":
        return f1_score(y, pred, average="macro")
    if kind == "acc":
        return float((pred == y).mean())
    if kind == "auc":
        return roc_auc_score(y, p, multi_class="ovr", average="macro") if np.ndim(p) > 1 \
            else roc_auc_score(y, p)
    raise ValueError(kind)


def paired_bootstrap(y, pa, pb, kind="f1", n_boot=10000, seed=0, alpha=0.05):
    """Percentile bootstrap of metric(a) - metric(b) on the same resamples."""
    rng = np.random.RandomState(seed)
    n = len(y)
    d = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.randint(0, n, n)
        yy = y[idx]
        if len(np.unique(yy)) < 2:
            d[i] = np.nan
            continue
        d[i] = _metric(yy, pa[idx], kind) - _metric(yy, pb[idx], kind)
    dd = d[~np.isnan(d)]
    lo, hi = np.percentile(dd, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    p = 2 * min((dd <= 0).mean(), (dd >= 0).mean())
    return dict(delta=float(dd.mean()), lo=float(lo), hi=float(hi),
                p_value=float(min(p, 1.0)), n=int(len(dd)))


def tost(y, pa, pb, delta=0.01, n_boot=10000, seed=0):
    """Paired-bootstrap TOST: equivalent if the 90% CI of Δ lies inside (-δ, +δ)."""
    r = paired_bootstrap(y, pa, pb, kind="f1", n_boot=n_boot, seed=seed, alpha=0.10)
    if r["lo"] > -delta and r["hi"] < delta:
        verdict = "equivalent"
    elif r["lo"] >= delta or r["hi"] <= -delta:
        verdict = "not equivalent"
    else:
        verdict = "inconclusive"
    return dict(**r, margin=delta, verdict=verdict)


def two_source(y, probs_by_seed, kind="f1", n_boot=10000, seed=0):
    """Nested resampling: draw a seed, then bootstrap the test set with its predictions.

    Returns the combined interval and a variance decomposition (seed vs test sampling).
    """
    rng = np.random.RandomState(seed)
    S = len(probs_by_seed)
    n = len(y)
    vals = np.empty(n_boot)
    for i in range(n_boot):
        s = rng.randint(0, S)
        idx = rng.randint(0, n, n)
        yy = y[idx]
        if len(np.unique(yy)) < 2:
            vals[i] = np.nan
            continue
        vals[i] = _metric(yy, probs_by_seed[s][idx], kind)
    v = vals[~np.isnan(vals)]
    lo, hi = np.percentile(v, [2.5, 97.5])
    seed_means = np.array([_metric(y, p, kind) for p in probs_by_seed])
    var_seed = float(np.var(seed_means, ddof=1)) if S > 1 else 0.0
    var_total = float(np.var(v, ddof=1))
    var_test = max(var_total - var_seed, 0.0)
    share_seed = var_seed / var_total if var_total > 0 else np.nan
    return dict(mean=float(np.mean(seed_means)), lo=float(lo), hi=float(hi),
                var_total=var_total, var_seed=var_seed, var_test=var_test,
                share_seed=float(share_seed))


def per_class(y, p, classes):
    pred = p.argmax(1) if np.ndim(p) > 1 else (p >= 0.5).astype(int)
    n = len(classes)
    cm = confusion_matrix(y, pred, labels=list(range(n)))
    rows = []
    for c in range(n):
        tp = cm[c, c]
        fn = cm[c, :].sum() - tp
        fp = cm[:, c].sum() - tp
        tn = cm.sum() - tp - fn - fp
        rows.append(dict(cls=classes[c], support=int(cm[c].sum()),
                         precision=float(tp / (tp + fp)) if tp + fp else 0.0,
                         recall=float(tp / (tp + fn)) if tp + fn else 0.0,
                         specificity=float(tn / (tn + fp)) if tn + fp else 0.0,
                         f1=float(2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0))
    return rows


def threshold_report(y, p, target_recall=0.95, costs=(1, 5, 10)):
    """Operating points chosen on the given split (must be validation only)."""
    p = np.asarray(p)
    if p.ndim > 1:
        return {}
    order = np.argsort(-p)
    y = np.asarray(y)
    out = {}
    # threshold achieving the target recall on the positive class
    tp = np.cumsum(y[order]); k = np.arange(1, len(y) + 1)
    rec = tp / max(y.sum(), 1)
    hit = np.where(rec >= target_recall)[0]
    thr = float(p[order][hit[0]]) if len(hit) else 0.0
    pred = (p >= thr).astype(int)
    out[f"recall_{target_recall}"] = dict(threshold=thr,
                                          fn=int(((y == 1) & (pred == 0)).sum()),
                                          fp=int(((y == 0) & (pred == 1)).sum()))
    for c in costs:
        best, bthr = None, 0.5
        for t in np.unique(np.round(np.linspace(0.01, 0.99, 99), 2)):
            pr = (p >= t).astype(int)
            cost = c * ((y == 1) & (pr == 0)).sum() + ((y == 0) & (pr == 1)).sum()
            if best is None or cost < best:
                best, bthr = cost, t
        pr = (p >= bthr).astype(int)
        out[f"cost_{c}_1"] = dict(threshold=float(bthr), cost=float(best),
                                  fn=int(((y == 1) & (pr == 0)).sum()),
                                  fp=int(((y == 0) & (pr == 1)).sum()))
    return out
