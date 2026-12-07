"""Generate all paper figures (300 dpi) from outputs/ and outputs/round2/."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from matplotlib.lines import Line2D
from scipy.stats import mannwhitneyu, rankdata
import joblib
import torch

import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
FIG = C.ROOT / "paper" / "figs"
FIG.mkdir(parents=True, exist_ok=True)
SEEDS = [0, 1, 2]

plt.rcParams.update({
    "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "legend.fontsize": 7.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight",
    "axes.spines.top": False, "axes.spines.right": False,
})
PAL = {"LogReg-v1": "#9aa0a6", "RF-v1": "#c8b08a",
       "LogReg-v2": "#1f77b4", "RF-v2": "#2ca02c",
       "CNN1D": "#d62728", "TCN": "#9467bd"}
LBL = {"LogReg-v1": "Logistic regression (v1 features)",
       "RF-v1": "Random forest (v1 features)",
       "LogReg-v2": "Logistic regression (v2 features)",
       "RF-v2": "Random forest (v2 features)",
       "CNN1D": "1D CNN", "TCN": "TCN"}
PAL["CNN1D-ext"] = PAL["CNN1D"]
LBL["CNN1D-ext"] = LBL["CNN1D"]

(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()
boot = pd.read_csv(OUT2 / "bootstrap_ci.csv")
per_seed = pd.read_csv(OUT2 / "per_seed.csv")
calib = pd.read_csv(OUT2 / "calibration.csv")
cost = pd.read_csv(OUT2 / "cost_table.csv") if (OUT2 / "cost_table.csv").exists() else None
ablation = pd.read_csv(OUT2 / "ablation_seqlen.csv") if (OUT2 / "ablation_seqlen.csv").exists() else None


def probs(key, split="test"):
    if key in ("LogReg-v1", "RF-v1"):
        name = "LogReg" if key.startswith("LogReg") else "RandomForest"
        pipe = joblib.load(OUT / f"model_{name}_seed0.joblib")
        F = C.extract_features_v1(Xte if split == "test" else Xva)
        return pipe.predict_proba(F)[:, 1]
    if key in ("LogReg-v2", "RF-v2"):
        name = "LogReg" if key.startswith("LogReg") else "RandomForest"
        tag = "test" if split == "test" else "val"
        return np.load(OUT2 / f"probs_{tag}_{name}_v2_seed0.npy")
    if key in ("CNN1D", "TCN"):
        return np.load(OUT2 / f"probs_test_{key}_ext_seed0.npy") if split == "test" \
            else np.load(OUT2 / f"probs_val_{key}_ext_seed0.npy")
    raise KeyError(key)


# =============================================================== Fig 1 workflow
def fig_workflow():
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.set_xlim(0, 11.0); ax.set_ylim(0.85, 5.45); ax.axis("off")
    W, H = 1.55, 0.95
    XS = [0.10, 1.87, 3.64, 5.41, 7.18, 8.95]

    def box(x, y, text, fc="#eef2f7", ec="#4a5568", ls="-"):
        ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.04",
                                    fc=fc, ec=ec, lw=0.8, ls=ls))
        ax.text(x + W / 2, y + H / 2, text, ha="center", va="center", fontsize=5.7)

    def arrow(x1, y1, x2, y2, ls="-", color="#4a5568"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=8, lw=0.8, color=color, ls=ls))

    ya = 4.10
    row_a = ["FordA\n3601 / 1320\n500 steps", "Integrity checks\n(train only)",
             "Fixed split\n2880/721/1320", "Features v1\n(24 features)",
             "Tune + final\n(validation)", "Test eval.\n(round 1)"]
    for x, txt in zip(XS, row_a):
        if txt.startswith("Test eval"):
            box(x, ya, txt, fc="#fdecec", ec="#c53030", ls="--")
        else:
            box(x, ya, txt)
    for x in XS[:-1]:
        arrow(x + W, ya + H / 2, x + W + 0.20, ya + H / 2)

    # feedback loop
    ax.plot([XS[-1] + W, 10.78, 10.78, XS[0] + W / 2],
            [ya + H / 2, ya + H / 2, 3.10, 3.10], color="#c53030", lw=0.9, ls="--")
    arrow(XS[0] + W / 2, 3.10, XS[0] + W / 2, 2.78, ls="--", color="#c53030")
    ax.text(5.5, 3.20, "round-1 diagnosis (disclosed): test errors + training spectrum "
                       "motivate a finer descriptor", ha="center", fontsize=5.7,
            color="#c53030", style="italic")

    yb = 1.55
    row_b = ["Features v2\n(92 features)", "Retune\n(validation only)",
             "Final training\n3 seeds", "Single test\nevaluation",
             "Metrics, CIs,\ncalibration", "Error analysis\n+ model choice"]
    for x, txt in zip(XS, row_b):
        box(x, yb, txt, fc="#eaf5ea", ec="#2f855a")
    for x in XS[:-1]:
        arrow(x + W, yb + H / 2, x + W + 0.20, yb + H / 2)

    ax.text(0.10, 5.30, "Round 1 (pre-registered descriptor)", fontsize=6.4, style="italic")
    ax.text(0.10, 1.02, "Round 2 (corrected descriptor; the only results reported as final)",
            fontsize=6.4, style="italic", color="#2f855a")
    fig.savefig(FIG / "fig01_workflow.png"); plt.close(fig)


# ========================================================== Fig 2 architectures
def fig_architectures():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.4))
    for ax in (ax1, ax2):
        ax.axis("off"); ax.set_xlim(0, 4.4); ax.set_ylim(0.05, 6.2)

    def block(ax, y, h, text, fc="#eef2f7", ec="#4a5568"):
        ax.add_patch(FancyBboxPatch((0.30, y), 3.8, h, boxstyle="round,pad=0.04",
                                    fc=fc, ec=ec, lw=0.7))
        ax.text(2.2, y + h / 2, text, ha="center", va="center", fontsize=5.8)

    ax1.set_title("(a) 1D CNN", fontsize=8)
    block(ax1, 5.45, 0.55, "input  $1\\times500$")
    for i, y in enumerate((4.35, 3.30, 2.25)):
        block(ax1, y, 0.80,
              f"Conv1d(1→64, $k$) → BN → ReLU   (block {i+1}/3)\n64 filters, kernel $k$ (selected 11)")
    block(ax1, 1.35, 0.65, "Dropout($p$) → global average pooling\nLinear(64→1) → sigmoid")
    for y in (5.20, 4.15, 3.10, 2.05):
        ax1.annotate("", xy=(2.2, y), xytext=(2.2, y + 0.15),
                     arrowprops=dict(arrowstyle="-|>", lw=0.6, color="#4a5568"))
    ax1.text(2.2, 0.75, "dropout $p\\in\\{0,0.3\\}$ tuned", ha="center", fontsize=5.7,
             style="italic")

    ax2.set_title("(b) TCN residual stack", fontsize=8)
    block(ax2, 5.45, 0.55, "input  $1\\times500$")
    for y, d in ((4.35, "1"), (3.30, "2")):
        block(ax2, y, 0.80,
              f"residual block, dilation $d={d}$\n"
              "Conv1d(32→32, $k$) + weight norm\nReLU → Dropout(0.3), ×2", fc="#f3eef8")
    ax2.text(2.2, 2.95, "$\\vdots$   $n=7$ levels", ha="center", fontsize=6.4)
    block(ax2, 2.05, 0.80,
          "residual block, dilation $d=64$\n"
          "Conv1d(32→32, $k$) + weight norm\nReLU → Dropout(0.3), ×2", fc="#f3eef8")
    ax2.annotate("", xy=(2.2, 5.25), xytext=(2.2, 5.42),
                 arrowprops=dict(arrowstyle="-|>", lw=0.6, color="#4a5568"))
    ax2.text(2.2, 1.45, "last step → Linear(32→1) → sigmoid", ha="center", fontsize=5.8)
    ax2.text(2.2, 0.75, "32 channels, dropout 0.3 tuned", ha="center", fontsize=5.7,
             style="italic")
    fig.tight_layout(); fig.savefig(FIG / "fig02_architectures.png"); plt.close(fig)


# ==================================================================== Fig 3 EDA
def fig_eda():
    spec = np.abs(np.fft.rfft(Xtr.astype(np.float64), axis=1))
    m0, m1 = spec[ytr == 0].mean(0), spec[ytr == 1].mean(0)
    s0, s1 = spec[ytr == 0].std(0), spec[ytr == 1].std(0)
    eff = (m1 - m0) / (np.sqrt((s0 ** 2 + s1 ** 2) / 2) + 1e-12)
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.4))
    ax = axes[0]
    h0 = ax.plot(Xtr[np.where(ytr == 0)[0][0]], color="#d62728", lw=0.7,
                 label="class 0 (label −1)")[0]
    h1 = ax.plot(Xtr[np.where(ytr == 1)[0][0]], color="#1f77b4", lw=0.7,
                 label="class 1 (label +1)")[0]
    ax.set_xlabel("time step"); ax.set_ylabel("amplitude"); ax.set_title("(a) One series per class")

    ax = axes[1]
    ax.semilogy(m0, color="#d62728", lw=0.8, label="class 0")
    ax.semilogy(m1, color="#1f77b4", lw=0.8, label="class 1")
    ax.axvspan(1, 64, color="#ffd166", alpha=0.25, lw=0)
    ax.set_xlabel("FFT bin"); ax.set_ylabel("mean magnitude")
    ax.set_title("(b) Mean spectrum (train)")
    ax.annotate("bins 1–64\n97.4% of effect", xy=(0.5, 0.06), xycoords="axes fraction",
                ha="center", fontsize=6.2,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#c9a227", lw=0.4, alpha=0.95))
    ax.legend(frameon=False, fontsize=6.3, loc="upper right")

    ax = axes[2]
    ax.plot(eff, color="#2d3748", lw=0.8)
    ax.axhline(0, color="grey", lw=0.5)
    ax.axvspan(1, 64, color="#ffd166", alpha=0.25, lw=0)
    ax.set_xlabel("FFT bin"); ax.set_ylabel("standardised effect")
    ax.set_title("(c) Class effect per bin")
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.legend([h0, h1], ["class 0 (label −1)", "class 1 (label +1)"],
               loc="lower center", ncol=2, frameon=False, fontsize=6.8)
    fig.savefig(FIG / "fig03_eda.png"); plt.close(fig)


# ========================================================= Fig 4 learning curves
def fig_learning():
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.0))
    for j, (name, fname) in enumerate((("CNN1D", "hist_CNN1D_seed0.json"),
                                       ("TCN", "hist_TCN_seed0.json"))):
        h = json.loads((OUT / fname).read_text())
        ep = np.arange(1, len(h["train_loss"]) + 1)
        axes[0, j].plot(ep, h["train_loss"], color="#1f77b4", lw=0.9, label="train")
        axes[0, j].plot(ep, h["val_loss"], color="#d62728", lw=0.9, label="validation")
        axes[0, j].set_title(f"({'ab'[j]}) {LBL[name]} — loss")
        axes[0, j].set_xlabel("epoch"); axes[0, j].legend(frameon=False)
        axes[1, j].plot(ep, h["train_acc"], color="#1f77b4", lw=0.9, label="train")
        axes[1, j].plot(ep, h["val_acc"], color="#d62728", lw=0.9, label="validation")
        axes[1, j].set_title(f"({'cd'[j]}) {LBL[name]} — accuracy")
        axes[1, j].set_xlabel("epoch"); axes[1, j].legend(frameon=False)
    fig.tight_layout(); fig.savefig(FIG / "fig04_learning_curves_nn.png"); plt.close(fig)

    # classical learning curves on v2 features
    from sklearn.model_selection import learning_curve
    Ftr = C.extract_features_v2(Xtr)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.4))
    for ax, name in zip(axes, ("LogReg", "RandomForest")):
        params = json.loads((OUT2 / f"best_{name}_v2.json").read_text())
        pipe = C.make_sklearn(name, params, C.SEED)
        sizes, tr_sc, va_sc = learning_curve(pipe, Ftr, ytr, cv=3,
                                             train_sizes=np.linspace(0.1, 1.0, 6),
                                             scoring="f1_macro", n_jobs=1,
                                             shuffle=True, random_state=C.SEED)
        ax.plot(sizes, tr_sc.mean(1), "o-", ms=3, lw=0.9, color="#1f77b4", label="train")
        ax.plot(sizes, va_sc.mean(1), "o-", ms=3, lw=0.9, color="#d62728",
                label="3-fold cross-validation")
        ax.set_title(f"{'ab'[0 if name=='LogReg' else 1]}) {LBL['LogReg-v2' if name == 'LogReg' else 'RF-v2']}")
        ax.set_xlabel("training series"); ax.set_ylabel("macro-F1"); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(FIG / "fig04_learning_curves_classical.png"); plt.close(fig)


# ==================================================================== Fig 5 ROC
def fig_roc():
    from sklearn.metrics import roc_curve, roc_auc_score
    keys = ["LogReg-v1", "RF-v1", "LogReg-v2", "RF-v2", "CNN1D", "TCN"]
    fig, ax = plt.subplots(figsize=(3.6, 3.9))
    for k in keys:
        p = probs(k)
        fpr, tpr, _ = roc_curve(yte, p)
        ax.plot(fpr, tpr, lw=0.9, color=PAL[k],
                label=f"{LBL[k]} ({roc_auc_score(yte, p):.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=0.6)
    ax.set_xlabel("false positive rate"); ax.set_ylabel("true positive rate")
    ax.set_title("ROC — official test set (seed 0)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2,
              fontsize=5.9, handlelength=1.4, columnspacing=1.0)
    ins = ax.inset_axes([0.46, 0.10, 0.50, 0.40])
    for k in keys:
        p = probs(k)
        fpr, tpr, _ = roc_curve(yte, p)
        ins.plot(fpr, tpr, lw=0.8, color=PAL[k])
    ins.set_xlim(0, 0.22); ins.set_ylim(0.75, 1.0)
    ins.tick_params(labelsize=5.5); ins.grid(alpha=0.3, lw=0.3)
    ins.set_title("zoom", fontsize=6)
    fig.savefig(FIG / "fig05_roc.png"); plt.close(fig)


# =========================================================== Fig 6 confusion
def _macro_f1_cm(cm):
    f1s = []
    for c in (0, 1):
        tp = cm[c, c]
        fp = cm[:, c].sum() - tp
        fn = cm[c, :].sum() - tp
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1s.append(2 * p * r / (p + r) if (p + r) else 0.0)
    return float(np.mean(f1s))


def fig_confusion():
    keys = ["LogReg-v2", "RF-v2", "CNN1D", "TCN"]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.3))
    for ax, k in zip(axes, keys):
        p = probs(k)
        pred = (p >= 0.5).astype(int)
        cm = np.array([[np.sum((yte == 0) & (pred == 0)), np.sum((yte == 0) & (pred == 1))],
                       [np.sum((yte == 1) & (pred == 0)), np.sum((yte == 1) & (pred == 1))]])
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=cm.max())
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{cm[i, j]}", ha="center", va="center", fontsize=7,
                        color="white" if cm[i, j] > 0.55 * cm.max() else "#1a202c")
        ax.set_xticks([0, 1], ["pred 0", "pred 1"], fontsize=7)
        ax.set_yticks([0, 1], ["true 0", "true 1"], fontsize=7)
        ax.grid(False)
        ax.set_title(f"{LBL[k]}\nmacro-F1 = {_macro_f1_cm(cm):.3f}", fontsize=7.2)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "fig06_confusion.png"); plt.close(fig)
    for k in keys:
        p = probs(k); pred = (p >= 0.5).astype(int)
        cm = np.array([[np.sum((yte == 0) & (pred == 0)), np.sum((yte == 0) & (pred == 1))],
                       [np.sum((yte == 1) & (pred == 0)), np.sum((yte == 1) & (pred == 1))]])
        print(f"  {k}: matrix macro-F1 = {_macro_f1_cm(cm):.4f}")


# ====================================================== Fig 7 quality vs cost
def fig_quality_cost():
    keys = ["LogReg-v1", "RF-v1", "LogReg-v2", "RF-v2", "CNN1D", "TCN"]
    short = {"LogReg-v1": "LogReg v1", "RF-v1": "RF v1", "LogReg-v2": "LogReg v2",
             "RF-v2": "RF v2", "CNN1D": "CNN k=11", "TCN": "TCN"}
    place = {"LogReg-v1": ((7, -10), "left"), "RF-v1": ((7, -10), "left"),
             "LogReg-v2": ((0, 11), "center"), "RF-v2": ((0, 11), "center"),
             "CNN1D": ((7, 8), "left"), "TCN": ((7, -12), "left")}
    fig, ax = plt.subplots(figsize=(3.6, 3.1))
    for k in keys:
        b = boot[(boot.model == k) & (boot.metric == "f1_macro")].iloc[0]
        tag = {"CNN1D": "CNN1D-ext", "TCN": "TCN-ext"}.get(k, k)
        row = cost[(cost.model == tag) & (cost.threads == 8)].iloc[0]
        x = row["infer_ms_single_p50"]
        ax.errorbar(x, b["mean"], yerr=[[b["mean"] - b["ci_lo"]], [b["ci_hi"] - b["mean"]]],
                    fmt="o", ms=4.5, color=PAL[k], capsize=2, lw=0.8)
        (off, ha) = place[k]
        ax.annotate(short[k], (x, b["mean"]), textcoords="offset points", xytext=off,
                    fontsize=6.2, color=PAL[k], ha=ha)
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 5, 10, 25])
    ax.set_xticklabels(["1", "2", "5", "10", "25"])
    ax.minorticks_off()
    ax.set_xlim(0.55, 60)
    ax.set_xlabel("single-sample latency, p50 (ms, 8 threads)")
    ax.set_ylabel("test macro-F1 (mean, 95% CI)")
    ax.set_title("Quality vs. inference cost")
    ax.set_ylim(0.50, 1.00)
    fig.savefig(FIG / "fig07_quality_cost.png"); plt.close(fig)


# ================================================================== Fig 8 errors
def fig_errors():
    keys = ["LogReg-v2", "RF-v2", "CNN1D", "TCN"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    fig.subplots_adjust(left=0.07, right=0.985, top=0.86, bottom=0.30, wspace=0.42)

    ax = axes[0]
    w = 0.2
    for i, k in enumerate(keys):
        p = probs(k); pred = (p >= 0.5).astype(int)
        e0 = np.sum((yte == 0) & (pred == 1)) / np.sum(yte == 0)
        e1 = np.sum((yte == 1) & (pred == 0)) / np.sum(yte == 1)
        ax.bar(np.array([0, 1]) + (i - 1.5) * w, [e0, e1], width=w, color=PAL[k], label=LBL[k])
    ax.set_xticks([0, 1], ["class 0 → 1", "class 1 → 0"])
    ax.set_ylabel("error rate"); ax.set_title("(a) Per-class error rate", fontsize=8)
    ax.set_ylim(0, 0.11)
    ax.legend(frameon=False, fontsize=5.2, ncol=2, loc="upper center",
              bbox_to_anchor=(0.5, -0.16), handlelength=1.0, columnspacing=0.7,
              labelspacing=0.3)

    ax = axes[1]
    for k in keys:
        p = probs(k); pred = (p >= 0.5).astype(int); wrong = pred != yte
        conf = np.maximum(p, 1 - p)
        ax.hist(conf[wrong], bins=np.linspace(0.5, 1, 16), histtype="step", lw=0.9,
                color=PAL[k], label=f"{k} (n={wrong.sum()})")
    ax.set_ylabel("count"); ax.set_title("(b) Confidence of wrong predictions", fontsize=8)
    ax.legend(frameon=False, fontsize=5.0, ncol=2, loc="upper center",
              bbox_to_anchor=(0.5, -0.16), handlelength=1.0, columnspacing=0.7,
              labelspacing=0.3)

    def ratio(X):
        e1 = (X[:, :250] ** 2).sum(1); e2 = (X[:, 250:] ** 2).sum(1)
        return e2 / (e1 + 1e-12)
    r_all = ratio(Xte)
    ax = axes[2]
    data, labels, colors = [], [], []
    for k in ("CNN1D", "TCN"):
        p = probs(k); wrong = ((p >= 0.5).astype(int) != yte)
        data += [r_all[wrong], r_all[~wrong]]
        labels += [f"{k}\nerrors", f"{k}\ncorrect"]
        colors += [PAL[k], PAL[k]]
    bp = ax.boxplot(data, patch_artist=True, widths=0.55, showfliers=False,
                    medianprops=dict(color="black", lw=0.9))
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c); patch.set_alpha(0.35); patch.set_edgecolor(c)
    ax.set_yscale("log"); ax.set_xticklabels(labels, fontsize=5.5)
    ax.set_ylabel("energy ratio (2nd / 1st half)", fontsize=7.5)
    ax.set_title("(c) No separation", fontsize=8)
    fig.savefig(FIG / "fig08_errors.png"); plt.close(fig)

    rows = []
    for k in ("CNN1D", "TCN"):
        p = probs(k); wrong = ((p >= 0.5).astype(int) != yte)
        u, pv = mannwhitneyu(r_all[wrong], r_all[~wrong], alternative="two-sided")
        rows.append(dict(model=k, n_errors=int(wrong.sum()),
                         median_ratio_errors=float(np.median(r_all[wrong])),
                         median_ratio_correct=float(np.median(r_all[~wrong])),
                         mannwhitney_p=float(pv)))
    pd.DataFrame(rows).to_csv(OUT2 / "error_stationarity.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False))


# ============================================================== Fig 9 calibration
def fig_calibration():
    rel = pd.read_csv(OUT2 / "reliability.csv")
    keys = [("LogReg-v2", "LogReg-v2"), ("RF-v2", "RF-v2"),
            ("CNN", "CNN1D-ext"), ("TCN", "TCN")]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.15), sharey=True)
    for ax, (label, key) in zip(axes, keys):
        r = rel[rel.model == key]
        ax.plot([0, 1], [0, 1], "k--", lw=0.6)
        ax.plot(r["conf"], r["acc"], "o-", ms=2.6, lw=0.9, color=PAL[key])
        c = calib[(calib.model == key)]
        ax.set_title(f"{LBL[key]}\nECE {c.ece_before.mean():.3f} → {c.ece_after.mean():.3f}",
                     fontsize=7)
        ax.set_xlabel("predicted probability", fontsize=7.5)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.tick_params(labelsize=7)
        if key == "LogReg-v2":
            ax.set_ylabel("observed frequency", fontsize=7.5)
    fig.tight_layout(); fig.savefig(FIG / "fig09_calibration.png"); plt.close(fig)


# ================================================================ Fig 10 ablation
def fig_ablation():
    if ablation is None:
        print("no ablation file yet"); return
    fig, ax = plt.subplots(figsize=(3.6, 2.7))
    conds = ["full500", "downsample250", "truncate250"]
    names = {"full500": "500\n(full)", "downsample250": "250\n(down-sampled)",
             "truncate250": "250\n(truncated)"}
    w = 0.35
    for i, (m, col) in enumerate((("CNN1D", PAL["CNN1D"]), ("TCN", PAL["TCN"]))):
        sub = ablation[ablation.model == m].set_index("condition")
        vals = [sub.loc[c, "val_f1_macro"] if c in sub.index else np.nan for c in conds]
        bars = ax.bar(np.arange(3) + (i - 0.5) * w, vals, width=w, color=col, label=LBL[m])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.3f}",
                    ha="center", fontsize=5.6, color="#222")
    # delta labels relative to the full window
    for i, m in enumerate(("CNN1D", "TCN")):
        sub = ablation[ablation.model == m].set_index("condition")
        full = sub.loc["full500", "val_f1_macro"]
        for j, c in enumerate(("downsample250", "truncate250")):
            d = sub.loc[c, "val_f1_macro"] - full
            ax.text(1 + j + (i - 0.5) * w, 0.03, f"{d:+.3f}", ha="center", fontsize=5.4,
                    color="white" if abs(d) > 0.02 else "#333", rotation=90)
    ax.set_xticks(range(3), [names[c] for c in conds], fontsize=7)
    ax.set_ylabel("validation macro-F1")
    ax.set_ylim(0, 1.0)
    ax.set_title("Sequence-length ablation (1 seed)")
    ax.legend(frameon=False, fontsize=6.5, loc="upper center", ncol=2,
              bbox_to_anchor=(0.5, -0.28))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(FIG / "fig10_ablation.png"); plt.close(fig)


if __name__ == "__main__":
    fig_workflow(); print("fig01")
    fig_architectures(); print("fig02")
    fig_eda(); print("fig03")
    fig_learning(); print("fig04")
    fig_roc(); print("fig05")
    fig_confusion(); print("fig06")
    fig_quality_cost(); print("fig07")
    fig_errors(); print("fig08")
    fig_calibration(); print("fig09")
    fig_ablation(); print("fig10")
