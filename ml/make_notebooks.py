"""Build and execute the professor-facing notebooks (one per step/dataset)."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent
NB = ROOT / "notebooks"
NB.mkdir(exist_ok=True)

COMMON = r'''
import json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": 110, "font.size": 9, "axes.grid": True,
                     "grid.alpha": 0.25, "figure.facecolor": "white"})
import sys
ROOT = Path("..").resolve()
sys.path.insert(0, str(ROOT))
OUT = ROOT / "outputs"
pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 180)
'''


def md(s):
    return nbf.v4.new_markdown_cell(s.strip("\n"))


def code(s):
    return nbf.v4.new_code_cell(s.strip("\n"))


def protocol_nb():
    cells = [
        md("""
# 00 — Protocol, splits and parity

This notebook documents the parts of the study that are fixed **before** any model is
trained: the dataset splits, the feature-design rule, the compute budget, and the
parity check that proves the Round-4 code reproduces the Round-2 binary results
bit-for-bit.
"""),
        code(COMMON),
        md("## 1. Datasets on disk"),
        code(r'''
rows = []
for ds, sub in [("FordA", "FordA"), ("CWRU", "CWRU"), ("Paderborn", "Paderborn/raw")]:
    p = ROOT / "data" / sub
    n = len(list(p.rglob("*.mat"))) if ds != "FordA" else len(list(p.rglob("*.txt")))
    rows.append(dict(dataset=ds, path=str(p), files=n, exists=p.exists()))
pd.DataFrame(rows)
'''),
        md("""
## 2. Splits

The split is the single most important defence against leakage. FordA uses the
official UCR split. CWRU is split by **recording** (fault size held out) before any
window is cut. Paderborn is split by **bearing code**; no bearing is shared between
train, validation and test.
"""),
        code(r'''
import ig_data as D
from ig4 import paderborn

forda = D.load_forda()
cwru = D.load_cwru("0.007")
pad = paderborn.load_paderborn()

def describe(name, d):
    return dict(dataset=name,
                train=int(len(d["ytr"])), val=int(len(d["yva"])), test=int(len(d["yte"])),
                length=int(d["Xtr"].shape[1]),
                classes=int(d["meta"]["n_classes"]),
                split=d["meta"].get("split", "official"))

pd.DataFrame([describe("FordA", forda), describe("CWRU", cwru),
              describe("Paderborn", pad)])
'''),
        code(r'''
print("FordA class counts  train:", np.bincount(forda["ytr"]),
      " test:", np.bincount(forda["yte"]))
print("CWRU  class counts  train:", np.bincount(cwru["ytr"]),
      " test:", np.bincount(cwru["yte"]))
print("Paderborn class counts train:", np.bincount(pad["ytr"]),
      " test:", np.bincount(pad["yte"]))
print("Paderborn recordings:", json.dumps(pad["meta"]["recordings"], indent=2))
'''),
        md("## 3. Feature design (v3) is learned from the training file only"),
        code(r'''
fd = json.loads((OUT / "FordA" / "round4" / "feature_design.json").read_text())
print("bands:", fd["bands"])
print("share of effect mass in the four strongest bands:", round(fd["share_top4"], 4))
'''),
        md("## 4. Parity with the earlier binary pipeline"),
        code(r'''
p = OUT / "round4" / "parity_round4.md"
print(p.read_text()[:4000] if p.exists() else "parity_round4.md not found")
'''),
        md("## 5. Compute budget actually used"),
        code(r'''
p = OUT / "round4" / "TIMING_PLAN.md"
print(p.read_text()[:4000] if p.exists() else "TIMING_PLAN.md not found")
'''),
    ]
    return nbf.v4.new_notebook(cells=cells)


def dataset_nb(ds):
    title = {"FordA": "FordA — engine sensor, binary",
             "CWRU": "CWRU — bearing vibration, 4 classes, split by fault size",
             "Paderborn": "Paderborn — second rig, 3 classes, split by bearing"}[ds]
    cells = [
        md(f"# {ds} — Round 4\n\n## {title}\n\n"
           "Everything below is read from the artefacts in `outputs/" + ds + "/round4`. "
           "No number is typed by hand."),
        code(COMMON),
        code(f'''
DS = "{ds}"
O = OUT / DS / "round4"
print("artefacts:", sorted(p.name for p in O.glob("*"))[:40])
'''),
        md("## 1. Tuning: 20 random configurations per family, validation macro-F1 only"),
        code(r'''
rows = []
for f in sorted(O.glob("tuning_*.csv")):
    t = pd.read_csv(f)
    if not len(t):
        continue
    b = t.loc[t.val_f1.idxmax()]
    rows.append(dict(file=f.stem.replace("tuning_", ""), trials=len(t),
                     best_val_f1=round(float(b.val_f1), 4),
                     seconds=round(float(b.train_s), 1),
                     params=b.params))
tune = pd.DataFrame(rows).sort_values("best_val_f1", ascending=False)
tune
'''),
        code(r'''
fig, ax = plt.subplots(figsize=(7.2, 3.2))
for f in sorted(O.glob("tuning_*.csv")):
    t = pd.read_csv(f)
    if len(t) < 2:
        continue
    ax.plot(np.arange(1, len(t) + 1), t.val_f1, marker="o", ms=3,
            label=f.stem.replace("tuning_", ""))
ax.set_xlabel("trial (random order)")
ax.set_ylabel("validation macro-F1")
ax.set_title(f"{DS}: validation score of every tuning trial")
ax.legend(fontsize=6, ncol=3, loc="lower right")
plt.tight_layout(); plt.show()
'''),
        md("## 2. Final models: five seeds, one test evaluation each"),
        md("The table below uses the most complete result file present in this folder. Models whose final files are not in this workspace are reported in the paper."),
        code(r"""
for cand in ("finals.csv", "finals_surviving.csv", "classical_test.csv"):
    p = O / cand
    if p.exists():
        FIN = p
        break
else:
    FIN = None

if FIN is not None:
    f = pd.read_csv(FIN)
    print("results file:", FIN.name)
    g = f.groupby("model").f1_macro.agg(["mean", "std", "count"]).reset_index()
    g.columns = ["model", "f1_mean", "f1_sd", "n"]
    g["auc_mean"] = f.groupby("model").roc_auc.mean().values
    display(g.sort_values("f1_mean", ascending=False).round(4))
else:
    print("no results table found in", O)
"""),
        code(r"""
if FIN is not None:
    f = pd.read_csv(FIN)
    order = f.groupby("model").f1_macro.mean().sort_values().index
    fig, ax = plt.subplots(figsize=(7.2, 0.32 * len(order) + 1.2))
    for i, m in enumerate(order):
        v = f[f.model == m].f1_macro.values
        ax.scatter(v, np.full(len(v), i), s=16, alpha=0.7)
        ax.plot([v.mean()], [i], marker="|", ms=18, color="black")
    ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=7)
    ax.set_xlabel("test macro-F1 (one point per seed)")
    ax.set_title(f"{DS}: per-seed test macro-F1")
    plt.tight_layout(); plt.show()
"""),
        md("## 3. Uncertainty, equivalence and per-class behaviour"),
        code(r"""
for name in ("stats_ci", "tost", "per_class", "thresholds"):
    p = O / f"{name}.csv"
    if p.exists() and p.stat().st_size > 10:
        print(f"--- {name} ---")
        display(pd.read_csv(p).round(4))
"""),
        md("## 4. Calibration"),
        code(r"""
p = O / "calibration.csv"
if p.exists():
    c = pd.read_csv(p)
    display(c.pivot_table(index="model", columns="calibrator",
                          values=["nll", "ece15"]).round(4))
else:
    print("calibration.csv not available for this dataset")
"""),
        md("## 5. Confusion matrix of the best final model"),
        code(r"""
if FIN is not None:
    import ig_data as D
    from ig4 import paderborn
    if DS == "FordA":
        d = D.load_forda()
    elif DS == "CWRU":
        d = D.load_cwru("0.007")
    else:
        d = paderborn.load_paderborn()
    best = pd.read_csv(FIN).groupby("model").f1_macro.mean().idxmax()
    stem = best.replace("[", "_").replace("]", "")
    zpath = O / f"probs_{stem}_seed42.npz"
    if not zpath.exists():
        print("no probability file for", best)
    else:
        P = np.load(zpath)["prob"]
        pred = (P >= 0.5).astype(int) if P.ndim == 1 else P.argmax(1)
        K = int(d["meta"]["n_classes"])
        cm = np.zeros((K, K), int)
        for a, b in zip(d["yte"], pred):
            cm[a, b] += 1
        print("model:", best)
        display(pd.DataFrame(cm, index=[f"true {i}" for i in range(K)],
                             columns=[f"pred {i}" for i in range(K)]))
"""),
        md("## 6. Takeaway"),
        code(r"""
if FIN is not None:
    f = pd.read_csv(FIN)
    a = f.groupby("model").f1_macro.agg(["mean", "std"]).sort_values("mean", ascending=False)
    print(f"best: {a.index[0]}  {a['mean'].iloc[0]:.4f} ± {a['std'].iloc[0]:.4f}")
    print(f"worst: {a.index[-1]}  {a['mean'].iloc[-1]:.4f} ± {a['std'].iloc[-1]:.4f}")
    print(f"spread across models: {a['mean'].max() - a['mean'].min():.4f}")
"""),
    ]
    return nbf.v4.new_notebook(cells=cells)


def cross_nb():
    cells = [
        md("""
# 04 — Cross-dataset comparison

Three datasets are too few for a Friedman/Nemenyi test, so the comparison is
per-dataset and descriptive: paired-bootstrap intervals, TOST equivalence, and a
rank average that is explicitly labelled descriptive.
"""),
        code(COMMON),
        md("## 1. Test macro-F1 on all datasets"),
        code(r'''
rows = []
for ds in ("FordA", "CWRU", "Paderborn"):
    p = None
    for cand in ("finals.csv", "finals_surviving.csv", "classical_test.csv"):
        q = OUT / ds / "round4" / cand
        if q.exists():
            p = q
            break
    if p is not None:
        f = pd.read_csv(p)
        for m, g in f.groupby("model"):
            rows.append(dict(dataset=ds, model=m, f1=g.f1_macro.mean(), sd=g.f1_macro.std()))
t = pd.DataFrame(rows)
if len(t):
    piv = t.pivot(index="model", columns="dataset", values="f1")
    piv["avg_rank"] = piv.rank(ascending=False).mean(axis=1)
    display(piv.sort_values("avg_rank").round(4))
else:
    print("no finals yet")
'''),
        code(r'''
if len(t):
    sel = piv.drop(columns="avg_rank").dropna()
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    x = np.arange(len(sel))
    w = 0.26
    for k, ds in enumerate(sel.columns):
        ax.bar(x + (k - 1) * w, sel[ds], width=w, label=ds)
    ax.set_xticks(x)
    ax.set_xticklabels(sel.index, rotation=30, ha="right", fontsize=7)
    ax.set_ylabel("test macro-F1")
    ax.set_title("Models evaluated on all three datasets")
    ax.legend(fontsize=7)
    plt.tight_layout(); plt.show()
'''),
        md("## 2. Equivalence tests"),
        code(r'''
for ds in ("FordA", "CWRU", "Paderborn"):
    p = OUT / ds / "round4" / "tost.csv"
    if p.exists():
        print("---", ds, "---")
        display(pd.read_csv(p).round(4))
'''),
        md("""## 3. Robustness (clean training, perturbed test)

The robustness and latency runs were produced on the co-author's machine; their raw
CSVs are not in this workspace, so the cells below report them as unavailable. The
measured values are in the paper (Tables 10-11 and Figure 9)."""),
        code(r'''
p = OUT / "round4" / "robustness.csv"
if p.exists():
    r = pd.read_csv(p)
    display(r.head(20).round(4))
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    for (m, kind), g in r.groupby(["model", "perturbation"]):
        if kind != "noise":
            continue
        ax.plot(g.severity, g.f1, marker="o", ms=3, label=m)
    ax.set_xlabel("noise level"); ax.set_ylabel("macro-F1")
    ax.set_title("Robustness to additive Gaussian noise")
    ax.legend(fontsize=6, ncol=2)
    plt.tight_layout(); plt.show()
else:
    print("robustness.csv not available yet")
'''),
        md("## 4. Deployment latency"),
        code(r'''
p = OUT / "round4" / "latency.csv"
if p.exists():
    display(pd.read_csv(p).round(2))
else:
    print("latency.csv not available yet")
'''),
    ]
    return nbf.v4.new_notebook(cells=cells)


def write_and_run(name, nb):
    path = NB / name
    nbf.write(nb, path)
    print("wrote", path)
    import os
    if os.environ.get("NB_NOEXEC"):
        return
    r = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "notebook",
                        "--execute", "--inplace", "--ExecutePreprocessor.timeout=2400",
                        str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        print("  EXECUTION FAILED:", r.stderr[-1200:])
    else:
        print("  executed")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "00"):
        write_and_run("00_protocol_and_parity.ipynb", protocol_nb())
    for ds, num in (("FordA", "01"), ("CWRU", "02"), ("Paderborn", "03")):
        if which in ("all", num, ds):
            write_and_run(f"{num}_{ds.lower()}_round4.ipynb", dataset_nb(ds))
    if which in ("all", "04"):
        write_and_run("04_cross_dataset.ipynb", cross_nb())
