"""Generate the additional figures for paper2 from the real result files (v2)."""
from __future__ import annotations
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parent.parent
PAPER = Path(__file__).resolve().parent
FIG = PAPER / "figs"
OUT = ROOT / "outputs"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 220, "font.size": 8,
    "axes.grid": True, "grid.alpha": 0.25, "axes.spines.top": False,
    "axes.spines.right": False, "figure.facecolor": "white",
})
C = {"blue": "#3b6ea5", "orange": "#d9822b", "green": "#3f8f5a",
     "red": "#b8433f", "grey": "#777777"}


def confusion_panels():
    sys.path.insert(0, str(ROOT))
    import ig_data as D
    from ig4 import paderborn

    cw = D.load_cwru("0.007")
    pad = paderborn.load_paderborn()
    specs = [
        ("CWRU", cw, [("LogReg_v3", "LogReg v3"), ("CNN1D", "1D CNN"), ("TCN", "TCN")],
         ["Normal", "IR", "B", "OR"]),
        ("Paderborn", pad, [("ROCKET", "ROCKET"), ("TCN", "TCN"), ("LogReg_v3", "LogReg v3")],
         ["healthy", "IR", "OR"]),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(7.6, 5.2))
    fig.subplots_adjust(hspace=0.62, wspace=0.28)
    for row, (ds, d, models, names) in enumerate(specs):
        y = d["yte"]; K = len(names)
        for col, (stem, label) in enumerate(models):
            P = np.load(OUT / ds / "round4" / f"probs_{stem}_seed42.npz")["prob"]
            cm = np.zeros((K, K), int)
            for a, b in zip(y, P.argmax(1)):
                cm[a, b] += 1
            cmn = cm / cm.sum(1, keepdims=True)
            ax = axes[row, col]
            im = ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
            for i in range(K):
                for j in range(K):
                    ax.text(j, i, f"{cmn[i, j]:.2f}", ha="center", va="center",
                            fontsize=7, color="white" if cmn[i, j] > 0.55 else "black")
            ax.set_xticks(range(K)); ax.set_yticks(range(K))
            ax.set_xticklabels(names, fontsize=6, rotation=30)
            ax.set_yticklabels(names, fontsize=6)
            ax.set_title(f"{ds} — {label}", fontsize=8, pad=6)
            if row == 1:
                ax.set_xlabel("predicted", fontsize=6.5)
            if col == 0:
                ax.set_ylabel("true", fontsize=6.5)
            ax.grid(False)
    fig.colorbar(im, ax=axes, fraction=0.02, pad=0.02, label="row-normalised rate")
    fig.savefig(FIG / "fig_r4_confusion.png", bbox_inches="tight")
    plt.close(fig)
    print("confusion done")


def ece(y, P, bins=10):
    conf = P.max(1); pred = P.argmax(1); acc = (pred == y).astype(float)
    edges = np.linspace(0, 1, bins + 1); v = 0.0
    for i in range(bins):
        m = (conf >= edges[i]) & (conf < edges[i + 1] if i < bins - 1 else conf <= 1)
        if m.sum():
            v += m.mean() * abs(acc[m].mean() - conf[m].mean())
    return float(v)


def reliability_panels():
    sys.path.insert(0, str(ROOT))
    import ig_data as D
    from ig4 import paderborn

    cw = D.load_cwru("0.007")
    pad = paderborn.load_paderborn()
    specs = [
        ("CWRU", cw, [("LogReg_v3", "LogReg v3"), ("CNN1D", "1D CNN"), ("TCN", "TCN")]),
        ("Paderborn", pad, [("LogReg_v3", "LogReg v3"), ("TCN", "TCN"), ("CNN1D", "1D CNN")]),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(7.6, 4.8))
    fig.subplots_adjust(hspace=0.55, wspace=0.28)
    for row, (ds, d, models) in enumerate(specs):
        y = d["yte"]
        for col, (stem, label) in enumerate(models):
            P = np.load(OUT / ds / "round4" / f"probs_{stem}_seed42.npz")["prob"]
            conf = P.max(1); pred = P.argmax(1); acc = (pred == y).astype(float)
            xs, ys = [], []
            edges = np.linspace(0, 1, 11)
            for i in range(10):
                m = (conf >= edges[i]) & (conf < edges[i + 1] if i < 9 else conf <= 1)
                if m.sum() >= 5:
                    xs.append(conf[m].mean()); ys.append(acc[m].mean())
            ax = axes[row, col]
            ax.plot([0, 1], [0, 1], "--", color=C["grey"], lw=0.8)
            ax.plot(xs, ys, "o-", ms=3, lw=1, color=C["blue"])
            ax.set_xlim(0, 1); ax.set_ylim(0, 1)
            ax.set_title(f"{ds} — {label}  (ECE {ece(y, P):.3f})", fontsize=7.5, pad=5)
            if row == 1:
                ax.set_xlabel("confidence", fontsize=6.5)
            if col == 0:
                ax.set_ylabel("accuracy", fontsize=6.5)
    fig.savefig(FIG / "fig_r4_reliability.png", bbox_inches="tight")
    plt.close(fig)
    print("reliability done")


def tost_forest():
    tex = (PAPER / "tables_round4.tex").read_text(encoding="utf-8")
    rows = []
    for line in tex.splitlines():
        m = re.match(r"^(FordA|CWRU|Paderborn)\s*&\s*(.+?)\s*&\s*0\.01\s*&\s*"
                     r"([+-]?[\d.]+)\s*&\s*\[([+-]?[\d.]+),\s*([+-]?[\d.]+)\]\s*&\s*"
                     r"(equivalent|inconclusive|not equivalent)", line.strip())
        if m:
            rows.append(dict(ds=m.group(1), pair=m.group(2), delta=float(m.group(3)),
                             lo=float(m.group(4)), hi=float(m.group(5)), verdict=m.group(6)))
    if not rows:
        print("TOST parse failed"); return
    colors = {"equivalent": C["green"], "not equivalent": C["red"],
              "inconclusive": C["grey"]}
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 3.0),
                             gridspec_kw={"width_ratios": [1.5, 1.1, 1.1]})
    for ax, ds in zip(axes, ("FordA", "CWRU", "Paderborn")):
        sub = [r for r in rows if r["ds"] == ds]
        y = np.arange(len(sub))[::-1]
        for yi, r in zip(y, sub):
            ax.plot([r["lo"], r["hi"]], [yi, yi], color=colors[r["verdict"]], lw=1.6)
            ax.plot(r["delta"], yi, "o", color=colors[r["verdict"]], ms=4)
        ax.axvline(0, color="black", lw=0.8)
        for x, ls in ((0.01, ":"), (-0.01, ":"), (0.02, "--"), (-0.02, "--")):
            ax.axvline(x, color=C["grey"], lw=0.55, ls=ls)
        ax.set_yticks(y)
        ax.set_yticklabels([r["pair"] for r in sub], fontsize=5.6)
        ax.set_title(ds, fontsize=8)
        ax.set_xlabel(r"$\Delta$ macro-F1", fontsize=7)
        lo = min(r["lo"] for r in sub); hi = max(r["hi"] for r in sub)
        pad = 0.15 * (hi - lo + 1e-6)
        ax.set_xlim(min(lo, -0.02) - pad, max(hi, 0.02) + pad)
    fig.legend(handles=[Patch(color=colors[k], label=k) for k in colors],
               fontsize=6, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.06))
    fig.subplots_adjust(wspace=0.55, bottom=0.28)
    fig.savefig(FIG / "fig_r4_tost.png", bbox_inches="tight")
    plt.close(fig)
    print("tost done")


def perseed_spread():
    tex = (PAPER / "appendix_perseed.tex").read_text(encoding="utf-8")
    blocks = re.split(r"\\subsection\*\{([^}]+)\}", tex)
    data = {}
    for i in range(1, len(blocks), 2):
        ds, body = blocks[i], blocks[i + 1]
        rows = []
        for line in body.splitlines():
            m = re.match(r"^([A-Za-z0-9\[\]]+)\s*&\s*(\d+)\s*&\s*[\d.]+\s*&\s*([\d.]+)", line.strip())
            if m:
                rows.append((m.group(1), float(m.group(3))))
        data[ds] = rows
    fig, axes = plt.subplots(1, 3, figsize=(7.8, 3.6),
                             gridspec_kw={"width_ratios": [1.35, 1, 1]})
    fig.subplots_adjust(wspace=0.62)
    for ax, ds in zip(axes, ("FordA", "CWRU", "Paderborn")):
        rows = data.get(ds, [])
        models = []
        for m, _ in rows:
            if m not in models:
                models.append(m)
        vals = {m: [] for m in models}
        for m, v in rows:
            vals[m].append(v)
        models = sorted(models, key=lambda m: np.mean(vals[m]))
        for i, m in enumerate(models):
            v = vals[m]
            ax.scatter(v, np.full(len(v), i), s=9, alpha=0.7, color=C["blue"])
            ax.plot([np.mean(v)], [i], marker="|", ms=9, color="black")
        ax.set_yticks(range(len(models)))
        ax.set_yticklabels(models, fontsize=4.9)
        ax.set_xlabel("test macro-F1", fontsize=7)
        ax.set_title(ds, fontsize=8)
        ax.set_xlim(-0.02, 1.02)
    fig.savefig(FIG / "fig_r4_perseed.png", bbox_inches="tight")
    plt.close(fig)
    print("perseed done")


def cost_plot():
    tex = (PAPER / "tables_round4.tex").read_text(encoding="utf-8")
    block = tex.split(r"\label{tab:forda}")[1].split(r"\end{table*}")[0]
    pts = []
    for line in block.splitlines():
        m = re.match(r"^(.+?)\s*&\s*([\d.]+)\s*\$\\pm\$.*?&\s*\[.*?\]\s*&\s*[\d.]+\s*&\s*([\d.]+|--)\s*&", line.strip())
        if m and m.group(3) != "--":
            pts.append((m.group(1).strip(), float(m.group(2)), float(m.group(3))))
    if not pts:
        print("cost parse failed"); return
    label_these = {"LogReg (v3)", "1D CNN", "TCN", "InceptionTime", "ResNet1D",
                   "LSTM", "GRU", "MLP (v3)", "XGBoost (v1)"}
    fig, ax = plt.subplots(figsize=(3.6, 3.0))
    for name, f1, t in pts:
        deep = name in {"1D CNN", "TCN", "InceptionTime", "ResNet1D", "LSTM", "GRU"}
        col = C["orange"] if deep else C["blue"]
        ax.scatter(max(t, 0.02), f1, s=16, color=col, zorder=3)
        if name in label_these:
            ax.annotate(name, (max(t, 0.02), f1), textcoords="offset points",
                        xytext=(4, 2), fontsize=5.2)
    ax.set_xscale("log")
    ax.set_xlabel("training time per seed (s, log)")
    ax.set_ylabel("FordA test macro-F1")
    ax.legend(handles=[Patch(color=C["blue"], label="classical"),
                       Patch(color=C["orange"], label="deep")],
              fontsize=5.5, loc="lower right", frameon=False)
    fig.savefig(FIG / "fig_r4_cost2.png", bbox_inches="tight")
    plt.close(fig)
    print("cost done")


def heatmap():
    tex = (PAPER / "tables_round4.tex").read_text(encoding="utf-8")
    block = tex.split(r"\label{tab:cross}")[1].split(r"\end{table*}")[0]
    rows = []
    for line in block.splitlines():
        parts = [p.strip() for p in line.rstrip("\\ ").split("&")]
        if len(parts) == 5 and parts[0] not in ("Model",):
            try:
                vals = [float(p) if p != "--" else np.nan for p in parts[1:4]]
                rows.append((parts[0], vals))
            except ValueError:
                continue
    if not rows:
        print("heatmap parse failed"); return
    M = np.array([r[1] for r in rows])
    fig, ax = plt.subplots(figsize=(3.3, 0.24 * len(rows) + 0.8))
    im = ax.imshow(M, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(3)); ax.set_xticklabels(["FordA", "CWRU", "Paderborn"], fontsize=7)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=5.4)
    for i in range(M.shape[0]):
        for j in range(3):
            if np.isnan(M[i, j]):
                ax.text(j, i, "—", ha="center", va="center", fontsize=6, color="grey")
            else:
                ax.text(j, i, f"{M[i, j]:.3f}", ha="center", va="center", fontsize=5.2)
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03, label="macro-F1")
    fig.savefig(FIG / "fig_r4_heatmap.png", bbox_inches="tight")
    plt.close(fig)
    print("heatmap done")


if __name__ == "__main__":
    confusion_panels()
    reliability_panels()
    tost_forest()
    perseed_spread()
    cost_plot()
    heatmap()
    print("figures written to", FIG)
