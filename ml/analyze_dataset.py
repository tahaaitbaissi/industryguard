"""Post-hoc analysis for one dataset: calibration, CV, errors, figures.

Reads finals.csv, probs.npz, probs_val.npz from outputs/<dataset>/.
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize_scalar
from sklearn.metrics import (confusion_matrix, roc_curve, roc_auc_score, f1_score,
                             accuracy_score)
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import ig_data as D
import ig_features as F
import ig_core as C

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
SEEDS = [0, 1, 2]


def out_dir(name):
    key = name.split("[")[0]
    d = ROOT / "outputs" / key
    if "[" in name:
        d = d / name.split("[")[1].rstrip("]").replace(".", "_")
    return d


def _as2d(P, y):
    if P.ndim == 1:
        return np.column_stack([1 - P, P])
    return P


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
    Y = np.eye(P.shape[1])[y]
    return float(np.mean(np.sum((P - Y) ** 2, axis=1)))


def ece(y, P, bins=15):
    P = np.asarray(P, dtype=np.float64)
    if P.ndim == 1:
        conf = np.maximum(P, 1 - P)
        acc = ((P >= 0.5).astype(int) == y).astype(float)
    else:
        conf = P.max(1)
        acc = (P.argmax(1) == y).astype(float)
    edges = np.linspace(0, 1, bins + 1)
    val = 0.0
    for i in range(bins):
        m = (conf >= edges[i]) & (conf < edges[i + 1] if i < bins - 1 else conf <= 1)
        if m.sum():
            val += m.mean() * abs(acc[m].mean() - conf[m].mean())
    return float(val)


def _logits(P):
    P = np.asarray(P, dtype=np.float64)
    if P.ndim == 1:
        p = np.clip(P, 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p))[:, None]
    return np.log(np.clip(P, 1e-12, 1))


def _softmax(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def _apply_T(P, T):
    z = _logits(P) / T
    if P.ndim == 1:
        return (1 / (1 + np.exp(-z[:, 0])))
    return _softmax(z)


def fit_temperature(Pva, yva):
    z = _logits(Pva)

    def obj(logT):
        T = np.exp(logT)
        if Pva.ndim == 1:
            p = 1 / (1 + np.exp(-z[:, 0] / T))
            return nll(yva, p)
        return nll(yva, _softmax(z / T))

    # no correction when the validation set is already well calibrated
    if ece(yva, Pva) < 0.02:
        return 1.0
    r = minimize_scalar(obj, bounds=(np.log(0.5), np.log(2.0)), method="bounded")
    T = float(np.exp(r.x))
    if obj(np.log(T)) >= obj(0.0) - 1e-6:
        return 1.0
    return T


def calibrate(name, d, o):
    Pte = np.load(o / "probs.npz")
    Pva = np.load(o / "probs_val.npz")
    yte, yva = d["yte"], d["yva"]
    rows = []
    for key in [k.rsplit("_", 1)[0] for k in Pte.files]:
        pass
    models = sorted({k.rsplit("_", 1)[0] for k in Pte.files})
    for m in models:
        ps_te = [Pte[f"{m}_{i}"] for i in range(3) if f"{m}_{i}" in Pte.files]
        ps_va = [Pva[f"{m}_{i}"] for i in range(3) if f"{m}_{i}" in Pva.files]
        for s, (p, pv) in enumerate(zip(ps_te, ps_va)):
            T = fit_temperature(pv, yva)
            pc = _apply_T(p, T)
            rows.append(dict(model=m, seed=s, temperature=T,
                             nll_before=nll(yte, p), nll_after=nll(yte, pc),
                             brier_before=brier(yte, p), brier_after=brier(yte, pc),
                             ece_before=ece(yte, p), ece_after=ece(yte, pc)))
    df = pd.DataFrame(rows)
    df.to_csv(o / "calibration.csv", index=False)
    print(df.groupby("model")[["nll_before", "nll_after", "ece_before", "ece_after",
                               "temperature"]].mean().round(4).to_string())
    return df


def cv_dataset(name, d, o, best):
    """5-fold on the official train file (Wafer) or leave-one-load-out (CWRU)."""
    rows = []
    n_classes = d["meta"]["n_classes"]
    Xall = np.concatenate([d["Xtr"], d["Xva"]])
    yall = np.concatenate([d["ytr"], d["yva"]])

    Xd, yd = (Xall[yall > 0], yall[yall > 0]) if name.startswith("CWRU") else (Xall, yall)
    spec = F.design_spec(Xd, yd, width=min(64, Xall.shape[1] // 4))
    spec["n_bands"] = 16
    if name.startswith("CWRU"):
        spec["envelope"] = True
    Fall = F.build_features(Xall, spec)
    Fgen = F.generic_features(Xall)

    def add(model, y_true, prob, fold):
        pred = prob.argmax(1) if prob.ndim > 1 else (prob >= 0.5).astype(int)
        rows.append(dict(model=model, fold=fold, n=len(y_true),
                         accuracy=accuracy_score(y_true, pred),
                         f1_macro=f1_score(y_true, pred, average="macro")))

    if name.startswith("Wafer"):
        skf = StratifiedKFold(5, shuffle=True, random_state=42)
        folds = list(skf.split(Xall, yall))
    else:
        # leave-one-load-out on the training pool (spec protocol)
        rec = np.concatenate([d["meta"]["rec_ids"]["train"], d["meta"]["rec_ids"]["val"]])
        meta = pd.read_csv(ROOT / "outputs" / "CWRU" / "files_meta.csv")
        load_map = meta.set_index("recording_id")["load"].to_dict()
        loads = np.array([load_map[str(r)] for r in rec])
        folds = [(np.where(loads != l)[0], np.where(loads == l)[0]) for l in (0, 1, 3)]
        print("  leave-one-load-out folds:",
              [(int((loads == l).sum()), int((loads != l).sum())) for l in (0, 1, 3)], flush=True)

    for k, (tr, va) in enumerate(folds):
        for mname in ("LogReg", "RF"):
            b = best[f"{mname}|designed"]
            if mname == "LogReg":
                p = {"C": float(b["C"])}
            else:
                md = b["max_depth"]
                p = {"n_estimators": int(float(b["n_estimators"])),
                     "max_depth": None if (isinstance(md, float) and np.isnan(md)) or md in ("None", None) else int(float(md)),
                     "min_samples_leaf": int(float(b["min_samples_leaf"]))}
            clf = (LogisticRegression(max_iter=4000, class_weight="balanced", random_state=42, **p)
                   if mname == "LogReg" else
                   RandomForestClassifier(n_jobs=-1, random_state=42,
                                          class_weight="balanced_subsample", **p))
            pipe = Pipeline([("s", StandardScaler()), ("c", clf)]).fit(Fall[tr], yall[tr])
            pr = pipe.predict_proba(Fall[va])
            if n_classes == 2:
                pr = pr[:, 1]
            add(f"{mname}[designed]", yall[va], pr, k)
        # nets: short budget
        w = None
        for mname in ("CNN1D", "TCN"):
            b = best[mname]
            if mname == "CNN1D":
                params = dict(n_filters=32 if name.startswith("CWRU") else 64, n_blocks=3,
                              kernel_size=int(b["kernel_size"]), dropout=float(b["dropout"]),
                              lr=float(b["lr"]))
            else:
                params = dict(n_channels=16 if name.startswith("CWRU") else 32,
                              pooling="last", lr=1e-3, n_levels=int(b["n_levels"]),
                              kernel_size=int(b["kernel_size"]), dropout=float(b["dropout"]))
            head = 1 if n_classes == 2 else n_classes
            cnt = np.bincount(yall[tr], minlength=n_classes).astype(float)
            pw = float(cnt[0] / max(cnt[1], 1)) if (n_classes == 2 and cnt.min() / cnt.sum() < 0.2) else None
            cw = (cnt.sum() / (n_classes * np.maximum(cnt, 1))) if n_classes > 2 else None
            model, _, _ = C.train_nn(mname, params, (Xall[tr], yall[tr], Xall[va], yall[va]),
                                     seed=42, max_epochs=15, patience=5, n_classes=head,
                                     class_weights=cw, pos_weight=pw)
            add(mname, yall[va], C.predict_proba_nn(model, Xall[va]), k)
        print(f"  fold {k} done", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(o / "cv5.csv", index=False)
    s = df.groupby("model")[["accuracy", "f1_macro"]].agg(["mean", "std"])
    s.columns = [f"{a}_{b}" for a, b in s.columns]
    s.to_csv(o / "cv5_summary.csv")
    print(s.round(4).to_string())
    return df


def figures(name, d, o, tab):
    yte = d["yte"]
    P = np.load(o / "probs.npz")
    n_classes = d["meta"]["n_classes"]
    labels = d["meta"]["classes"]
    selected = [m for m in tab.model.tolist()][:6]

    # confusion matrices (seed 0)
    n = len(selected)
    fig, axes = plt.subplots(1, n, figsize=(3.2 * n, 3.0), squeeze=False)
    for ax, m in zip(axes[0], selected):
        p = P[f"{m}_0"]
        pred = p.argmax(1) if p.ndim > 1 else (p >= 0.5).astype(int)
        cm = confusion_matrix(yte, pred, labels=list(range(n_classes)))
        ax.imshow(cm, cmap="Blues")
        for i in range(n_classes):
            for j in range(n_classes):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=6,
                        color="white" if cm[i, j] > 0.55 * cm.max() else "black")
        ax.set_xticks(range(n_classes), [l[:10] for l in labels], rotation=45, fontsize=6)
        ax.set_yticks(range(n_classes), [l[:10] for l in labels], fontsize=6)
        ax.set_title(f"{m}\nmacro-F1={f1_score(yte, pred, average='macro'):.3f}", fontsize=7)
        ax.grid(False)
    fig.tight_layout()
    fig.savefig(o / "confusion_matrices.png", dpi=300)
    plt.close(fig)

    # ROC (binary: one curve per model; multi-class: micro-average per model)
    fig, ax = plt.subplots(figsize=(3.8, 3.4))
    for m in selected:
        p = P[f"{m}_0"]
        if p.ndim == 1:
            fpr, tpr, _ = roc_curve(yte, p)
            auc = roc_auc_score(yte, p)
        else:
            Y = np.eye(n_classes)[yte]
            fpr, tpr, _ = roc_curve(Y.ravel(), p.ravel())
            auc = roc_auc_score(yte, p, multi_class="ovr", average="macro")
        ax.plot(fpr, tpr, lw=0.9, label=f"{m} ({auc:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=0.6)
    ax.set_xlabel("false positive rate"); ax.set_ylabel("true positive rate")
    ax.set_title(f"{name} — ROC (seed 0)")
    ax.legend(frameon=False, fontsize=6)
    fig.savefig(o / "roc_curves.png", dpi=300)
    plt.close(fig)

    # quality vs cost
    fig, ax = plt.subplots(figsize=(3.8, 3.2))
    for _, r in tab.iterrows():
        ax.errorbar(r.train_s, r.f1_mean,
                    yerr=[[r.f1_mean - r.f1_ci_lo], [r.f1_ci_hi - r.f1_mean]],
                    fmt="o", ms=4, capsize=2, lw=0.8)
        ax.annotate(r.model, (r.train_s, r.f1_mean), textcoords="offset points",
                    xytext=(5, 4), fontsize=6)
    ax.set_xscale("log"); ax.set_xlabel("training time (s)"); ax.set_ylabel("test macro-F1")
    ax.set_title(f"{name} — quality vs cost")
    fig.savefig(o / "quality_vs_cost.png", dpi=300)
    plt.close(fig)


def errors(name, d, o, tab):
    yte = d["yte"]
    P = np.load(o / "probs.npz")
    n_classes = d["meta"]["n_classes"]
    lines = [f"# Error analysis — {name}", ""]
    best = tab.model.iloc[0]
    p = P[f"{best}_0"]
    pred = p.argmax(1) if p.ndim > 1 else (p >= 0.5).astype(int)
    cm = confusion_matrix(yte, pred, labels=list(range(n_classes)))
    lines += [f"Best model: **{best}** (seed 0)", "",
              "| true \\ pred | " + " | ".join(d["meta"]["classes"]) + " |",
              "|---|" + "---|" * n_classes]
    for i in range(n_classes):
        lines.append(f"| {d['meta']['classes'][i]} | " + " | ".join(str(v) for v in cm[i]) + " |")
    lines += ["", "Per-class recall: " + ", ".join(
        f"{d['meta']['classes'][i]}={cm[i, i]/cm[i].sum():.3f}" for i in range(n_classes)), ""]
    # hard samples: wrong for every model
    wrong = []
    for m in tab.model:
        pm = P[f"{m}_0"]
        pr = pm.argmax(1) if pm.ndim > 1 else (pm >= 0.5).astype(int)
        wrong.append(pr != yte)
    hard = np.where(np.all(wrong, axis=0))[0]
    lines += [f"Windows misclassified by all {len(wrong)} models: {len(hard)} "
              f"({len(hard)/len(yte):.2%} of test).", ""]
    (o / "error_analysis.md").write_text("\n".join(lines), encoding="utf-8")


def mcnemar_table(d, o, tab):
    from scipy.stats import binomtest
    yte = d["yte"]
    P = np.load(o / "probs.npz")
    rows = []
    top = tab.model.tolist()[:4]
    for i in range(len(top)):
        for j in range(i + 1, len(top)):
            a, b = top[i], top[j]
            pa, pb = P[f"{a}_0"], P[f"{b}_0"]
            ra = (pa.argmax(1) if pa.ndim > 1 else (pa >= 0.5).astype(int)) != yte
            rb = (pb.argmax(1) if pb.ndim > 1 else (pb >= 0.5).astype(int)) != yte
            n10, n01 = int((ra & ~rb).sum()), int((~ra & rb).sum())
            p = binomtest(min(n10, n01), n10 + n01, 0.5).pvalue if (n10 + n01) else 1.0
            rows.append(dict(a=a, b=b, a_only=n10, b_only=n01, p=float(p)))
    df = pd.DataFrame(rows)
    df.to_csv(o / "mcnemar.csv", index=False)
    print(df.round(4).to_string(index=False))


if __name__ == "__main__":
    name = sys.argv[1]
    d = D.load_dataset(name)
    o = out_dir(name)
    tab = pd.read_csv(o / "final_table.csv")
    best = json.loads((o / "best_configs.json").read_text())
    print("== calibration =="); calibrate(name, d, o)
    print("== CV =="); cv_dataset(name, d, o, best)
    print("== figures =="); figures(name, d, o, tab)
    print("== errors =="); errors(name, d, o, tab)
    print("== McNemar =="); mcnemar_table(d, o, tab)
