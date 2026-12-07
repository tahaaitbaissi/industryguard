"""Generate the Round-4 result figures from the CSV/NPZ artefacts."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
FIG = ROOT / "paper" / "figs"
FIG.mkdir(exist_ok=True)

SETS = ["FordA", "CWRU", "Paderborn"]
NICE = {"LogReg[v3]": "LogReg v3", "RF[v3]": "RF v3", "XGBoost[v3]": "XGB v3",
        "SVM[v3]": "SVM v3", "MLP[v3]": "MLP v3",
        "LogReg[v1]": "LogReg v1", "RF[v1]": "RF v1", "XGBoost[v1]": "XGB v1",
        "SVM[v1]": "SVM v1", "MLP[v1]": "MLP v1",
        "CNN1D": "1D CNN", "TCN": "TCN", "LSTM": "LSTM", "GRU": "GRU",
        "ResNet1D": "ResNet1D", "Inception1D": "InceptionTime",
        "ROCKET": "ROCKET", "MiniRocket": "MiniRocket"}


def load(ds):
    p = OUT / ds / "round4" / "finals.csv"
    return pd.read_csv(p) if p.exists() else None


def fig_f1():
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), sharex=False)
    for ax, ds in zip(axes, SETS):
        f = load(ds)
        if f is None:
            ax.set_visible(False); continue
        g = f.groupby("model").f1_macro.agg(["mean", "std"]).sort_values("mean")
        y = np.arange(len(g))
        ax.barh(y, g["mean"], xerr=g["std"], color="#4C72B0", alpha=0.85,
                error_kw=dict(lw=1, capsize=2))
        ax.set_yticks(y); ax.set_yticklabels([NICE.get(m, m) for m in g.index], fontsize=7)
        ax.set_xlim(0, 1.02); ax.set_title(ds, fontsize=9)
        ax.set_xlabel("test macro-F1")
        ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG / "fig_r4_f1.png", dpi=200, bbox_inches="tight")
    plt.close()


def fig_robust():
    rows = []
    for ds in SETS:
        p = OUT / ds / "round4" / "robustness.csv"
        if p.exists():
            r = pd.read_csv(p); r["dataset"] = ds; rows.append(r)
    if not rows:
        return
    r = pd.concat(rows)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, ds in zip(axes, SETS):
        sub = r[(r.dataset == ds) & (r.perturbation == "noise")]
        if not len(sub):
            ax.set_visible(False); continue
        for m, g in sub.groupby("model"):
            g = g.sort_values("severity")
            ax.plot(g.severity, g.f1, marker="o", ms=3, label=NICE.get(m, m))
        ax.set_xlabel("SNR (dB)"); ax.set_ylabel("macro-F1")
        ax.set_title(ds, fontsize=9); ax.invert_xaxis()
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=6, ncol=1)
    plt.tight_layout()
    plt.savefig(FIG / "fig_r4_robust.png", dpi=200, bbox_inches="tight")
    plt.close()


def fig_cost():
    rows = []
    p = OUT / "round4" / "latency.csv"
    if p.exists():
        lat = pd.read_csv(p)
        cnn = lat[(lat.model == "CNN1D") & (lat.path == "in-process") & (lat.batch == 1)]
        tcn = lat[(lat.model == "TCN") & (lat.path == "in-process") & (lat.batch == 1)]
        lr = lat[(lat.model == "LogReg[v3]")]
        for m, d in (("CNN1D", cnn), ("TCN", tcn), ("LogReg[v3]", lr)):
            if len(d):
                rows.append(dict(model=m, p50=float(d.p50.iloc[0])))
    if not rows:
        return
    lat = pd.DataFrame(rows)
    f = load("FordA")
    if f is None:
        return
    g = f.groupby("model").f1_macro.mean()
    pts = [(NICE.get(m, m), float(lat[lat.model == m].p50.iloc[0]), float(g.get(m, np.nan)))
           for m in lat.model if m in g.index and float(lat[lat.model == m].p50.iloc[0]) > 0]
    if not pts:
        return
    fig, ax = plt.subplots(figsize=(5.4, 3.2))
    for name, x, y in pts:
        ax.scatter(x, y, s=40)
        ax.annotate(name, (x, y), textcoords="offset points", xytext=(5, 4), fontsize=7)
    ax.set_xscale("log"); ax.set_xlabel("p50 latency (ms, log scale)")
    ax.set_ylabel("FordA test macro-F1")
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG / "fig_r4_cost.png", dpi=200, bbox_inches="tight")
    plt.close()


def fig_calib():
    """Reliability diagram for the best model on FordA."""
    import ig_data as D
    p = OUT / "FordA" / "round4" / "finals.csv"
    if not p.exists():
        return
    f = pd.read_csv(p)
    best = f.groupby("model").f1_macro.mean().idxmax()
    z = OUT / "FordA" / "round4" / f"probs_{best}_seed42.npz"
    if not z.exists():
        return
    P = np.load(z)["prob"]
    y = D.load_forda()["yte"]
    conf = P if P.ndim == 1 else P.max(1)
    pred = (P >= 0.5).astype(int) if P.ndim == 1 else P.argmax(1)
    acc = (pred == y).astype(float)
    bins = np.linspace(0, 1, 11)
    xs, ys = [], []
    for i in range(10):
        m = (conf >= bins[i]) & (conf <= bins[i + 1])
        if m.sum():
            xs.append(conf[m].mean()); ys.append(acc[m].mean())
    fig, ax = plt.subplots(figsize=(3.6, 3.2))
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    ax.plot(xs, ys, marker="o", ms=4, label=NICE.get(best, best))
    ax.set_xlabel("confidence"); ax.set_ylabel("accuracy")
    ax.set_title("FordA reliability", fontsize=9)
    ax.legend(fontsize=7); ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(FIG / "fig_r4_calib.png", dpi=200, bbox_inches="tight")
    plt.close()


if __name__ == "__main__":
    fig_f1(); fig_robust(); fig_cost(); fig_calib()
    print("figures written to", FIG)
