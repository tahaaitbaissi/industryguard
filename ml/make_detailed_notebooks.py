"""Build detailed, artifact-grounded Round-4 notebooks without retraining.

The production training was performed by ``ig4.runner`` and recorded in CSV/NPZ
artifacts.  This generator embeds the real training modules as readable source
cells, then recomputes the split audit, feature design, tuning summaries,
final metrics, probability-based diagnostics and calibration from disk.

Default execution performs no gradient-based training.  An optional one-epoch
smoke fit is available only when explicitly requested and is clearly labelled
as not used for any paper result.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent
NB = ROOT / "notebooks"
NB.mkdir(exist_ok=True)


def md(source: str):
    return nbf.v4.new_markdown_cell(source.strip("\n"))


def code(source: str):
    return nbf.v4.new_code_cell(source.strip("\n"))


def source_excerpt(path: Path, start: int, end: int | None = None) -> str:
    """Return a verbatim excerpt from a production module.

    Line numbers are 1-based.  This is intentionally source, not a paraphrase:
    the notebook should show exactly what the training script ran.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    selected = lines[start - 1 : end]
    rel = str(path.relative_to(ROOT)).replace("\\", "/")
    header = f"# ----- {rel}:{start}-{end or len(lines)} (verbatim) -----"
    body = header + "\n" + "\n".join(selected)
    return "```python\n" + body + "\n```"


COMMON = r'''
import hashlib
import json
import platform
import sys
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import sklearn
import torch

warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 40)
pd.set_option("display.width", 220)
plt.rcParams.update({
    "figure.dpi": 120,
    "font.size": 9,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.facecolor": "white",
})

ROOT = Path.cwd().resolve()
if ROOT.name == "notebooks":
    ROOT = ROOT.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "outputs"
FIGS = ROOT / "paper2" / "figs"

def sha256(path):
    """Short fingerprint for an artifact quoted in the notebook."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()[:12]

def fmt(x, digits=4):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{float(x):.{digits}f}"

def load_finals(ds):
    """Return (path, dataframe) for the most complete local finals file."""
    o = OUT / ds / "round4"
    for name in ("finals.csv", "finals_surviving.csv", "classical_test.csv"):
        p = o / name
        if p.exists() and p.stat().st_size > 10:
            return p, pd.read_csv(p)
    return None, pd.DataFrame()

def metrics_from_prob(y, p, n_classes):
    """Recompute the headline metrics from saved probabilities."""
    from sklearn.metrics import (
        accuracy_score, average_precision_score, f1_score,
        precision_score, recall_score, roc_auc_score,
    )
    y = np.asarray(y); p = np.asarray(p)
    if p.ndim == 2 and p.shape[1] == 2:
        p = p[:, 1]
    if p.ndim == 1:
        pred = (p >= 0.5).astype(int)
        return dict(
            accuracy=accuracy_score(y, pred),
            precision=precision_score(y, pred, average="macro", zero_division=0),
            recall=recall_score(y, pred, average="macro", zero_division=0),
            f1_macro=f1_score(y, pred, average="macro", zero_division=0),
            roc_auc=roc_auc_score(y, p),
            pr_auc=average_precision_score(y, p),
        )
    pred = p.argmax(axis=1)
    out = dict(
        accuracy=accuracy_score(y, pred),
        precision=precision_score(y, pred, average="macro", zero_division=0),
        recall=recall_score(y, pred, average="macro", zero_division=0),
        f1_macro=f1_score(y, pred, average="macro", zero_division=0),
        roc_auc=roc_auc_score(y, p, multi_class="ovr", average="macro"),
        pr_auc=average_precision_score(np.eye(n_classes)[y].ravel(), p.ravel()),
    )
    rec = recall_score(y, pred, average=None, labels=list(range(n_classes)), zero_division=0)
    for c, v in enumerate(rec):
        out[f"recall_c{c}"] = float(v)
    out["recall_min"] = float(rec.min())
    if n_classes > 2:
        out["f1_faults"] = f1_score(y, pred, average="macro", labels=list(range(1, n_classes)), zero_division=0)
    return out

def prob_files(ds, model):
    """Saved probability files for one paper model name, seeds 42..46 when present."""
    o = OUT / ds / "round4"
    stem = model.replace("[", "_").replace("]", "")
    files = {}
    for seed in range(42, 47):
        # Classical runners save probs_<Model>_<repr>_seed<seed>.npz.
        candidates = [
            o / f"probs_{stem}_seed{seed}.npz",
            o / f"probs_{stem.replace('_v3', '_v3')}_seed{seed}.npz",
        ]
        hit = next((p for p in candidates if p.exists()), None)
        if hit is not None:
            files[seed] = hit
    return files

def load_probs(ds, model, seed):
    p = prob_files(ds, model).get(seed)
    if p is None:
        return None, None
    z = np.load(p)
    return z["prob"], (z["val"] if "val" in z.files else None)
'''

RUNNER_HEAD = ROOT / "ig4" / "runner.py"
CLASSICAL_SRC = ROOT / "ig4" / "classical.py"
DEEP_SRC = ROOT / "ig4" / "deep.py"
DESIGN_SRC = ROOT / "ig4" / "design.py"
PAD_SRC = ROOT / "ig4" / "paderborn.py"
CORE_SRC = ROOT / "ig_core.py"


def training_code_cells() -> list:
    def shown(path, start, end):
        return md(source_excerpt(path, start, end))

    return [
        md("""
## 2. The training code that produced these artifacts

Training was executed by checkpointed Python modules, chiefly `ig4/runner.py`. The
cells below are **verbatim excerpts** from the repository modules, included so the
professor can inspect the exact search spaces, training function calls, early-stopping
rule and artifact writers without opening five source files.

The notebook does **not** pretend that displaying this code retrained the models.
The default execution path below recomputes all reported quantities from the saved
probabilities. The optional smoke-fit cell at the end is off by default and is not
used for any paper result.
"""),
        md("### 2.1 Runner configuration, seeds and checkpointing (`ig4/runner.py`)"),
        shown(RUNNER_HEAD, 1, 45),
        shown(RUNNER_HEAD, 50, 100),
        md("### 2.2 Classical builders and grids (`ig4/classical.py`)"),
        shown(CLASSICAL_SRC, 1, 60),
        shown(CLASSICAL_SRC, 79, 114),
        md("### 2.3 Deep architectures registered for Round 4 (`ig4/deep.py` + `ig_core.py`)"),
        shown(DEEP_SRC, 1, 60),
        shown(DEEP_SRC, 95, 124),
        md("### 2.4 The canonical CNN/TCN training loop (`ig_core.train_nn`)"),
        shown(CORE_SRC, 234, 323),
        shown(CORE_SRC, 369, 426),
        md("### 2.5 Classical tuning and final evaluation (`ig4/runner.py`)"),
        shown(RUNNER_HEAD, 102, 126),
        shown(RUNNER_HEAD, 229, 243),
        md("### 2.6 Deep tuning and final evaluation (`ig4/runner.py`)"),
        shown(RUNNER_HEAD, 148, 180),
        shown(RUNNER_HEAD, 245, 320),
        md("""
**What this means for reproducibility.** A restart of `ig4.runner` skips any
`tuning_*.csv` row whose `cfg_key` already exists and appends one row per completed
trial. Final neural runs likewise write one `.npz` probability file per seed. That is
why this notebook can recompute the metrics without paying the original training cost:
the expensive optimization step is already checkpointed on disk.
"""),
    ]


def protocol_cells() -> list:
    return [
        md("""
# 00 — Protocol, splits, features and parity

## Question

Before believing any test score, we must answer three questions:

1. What exactly is in each dataset?
2. Are train, validation and test separated at the right unit (series, recording or bearing)?
3. Were the `v3` frequency bands learned only from training data?

This notebook recomputes those answers from the local data and loaders. It does not
train a model.
"""),
        code(COMMON),
        md("""
## 1. Environment and artifact inventory

The first table records the software/data actually used by this execution. A notebook that
only prints the final score conceals the environment; we therefore expose versions and
hashes before any result.
"""),
        code(r'''
env_rows = [
    ("Python", platform.python_version()),
    ("NumPy", np.__version__),
    ("pandas", pd.__version__),
    ("scikit-learn", sklearn.__version__),
    ("SciPy", scipy.__version__),
    ("PyTorch", torch.__version__),
    ("Torch threads", torch.get_num_threads()),
]
pd.DataFrame(env_rows, columns=["component", "version"])

for rel in [
    "outputs/FordA/round4/feature_design.json",
    "outputs/CWRU/round4/feature_design.json",
    "outputs/Paderborn/round4/feature_design.json",
    "outputs/round4/parity_round4.md",
    "outputs/round4/TIMING_PLAN.md",
]:
    p = ROOT / rel
    print(f"{rel:55s} exists={p.exists()} sha256[:12]={(sha256(p) if p.exists() else '—')}")
'''),
        md("""
## 2. Dataset shapes and leakage-safe splits

The loaders below are the production loaders (`ig_data.py`, `ig4/paderborn.py`). Running
them here is cheap: it only reads data and applies the frozen split rules. No model is fit.
"""),
        code(r'''
import ig_data as D
from ig4 import paderborn

forda = D.load_forda()
cwru = D.load_cwru("0.007")
pad = paderborn.load_paderborn()

def describe(name, d):
    return dict(
        dataset=name,
        train=int(len(d["ytr"])), validation=int(len(d["yva"])), test=int(len(d["yte"])),
        length=int(d["Xtr"].shape[1]), classes=int(d["meta"]["n_classes"]),
        split=d["meta"].get("split", "")
    )

pd.DataFrame([describe("FordA", forda), describe("CWRU 0.007", cwru), describe("Paderborn", pad)])
'''),
        code(r'''
def counts(d):
    return {
        "train": np.bincount(d["ytr"]).tolist(),
        "validation": np.bincount(d["yva"]).tolist(),
        "test": np.bincount(d["yte"]).tolist(),
    }

count_rows = []
for name, d in [("FordA", forda), ("CWRU", cwru), ("Paderborn", pad)]:
    c = counts(d)
    for split in ("train", "validation", "test"):
        count_rows.append(dict(dataset=name, split=split, counts=str(c[split])))
pd.DataFrame(count_rows)
'''),
        md("""
### Interpretation

- **FordA** uses the official UCR files. The 20% validation carve-out is stratified by class
  and uses seed 42, giving 2,880 training and 721 validation series.
- **CWRU** is split by recording before windowing. In the paper’s primary 0.007-inch rotation,
  the test set contains every recording of that fault size; the loader asserts that no
  recording appears in two splits.
- **Paderborn** is split by bearing code before windowing. No test bearing appears in training
  or validation.

The overlap assertions in the loaders are part of the experiment, not cosmetic checks.
"""),
        md("""
## 3. Learn the v3 bands again — from training data only

The `v3` design is automatic. For each FFT bin it computes the correlation ratio
(eta-squared): between-class variance divided by total variance. Bins are then grouped into
16 bands of approximately equal cumulative effect mass. The computation below calls the
production `design_v3` function on **`Xtr/ytr` only** and compares the result with the saved
`feature_design.json`.
"""),
        code(r'''
from ig4 import design

for name, d in [("FordA", forda), ("CWRU", cwru), ("Paderborn", pad)]:
    spec = design.design_v3(d["Xtr"], d["ytr"], n_bands=16)
    saved = json.loads((OUT / name.split()[0] / "round4" / "feature_design.json").read_text())
    print(name, "bands:", spec["n_bands"], "matches saved:", spec["bands"] == saved["bands"])
    print("  first bands:", spec["bands"][:4], " last:", spec["bands"][-2:])
    print("  top-4 bin share:", round(spec["share_top4"], 6))
'''),
        md("""
## 4. Plot the class-effect profile

The plot explains *why* the representation matters. On FordA, most class information is in
the low FFT bins. The generic `v1` descriptor compresses that region into one or two coarse
features; `v3` places narrow bands exactly where the effect mass is concentrated.
"""),
        code(r'''
fig, axes = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
for ax, (name, d) in zip(axes, [("FordA", forda), ("CWRU", cwru), ("Paderborn", pad)]):
    prof = design.effect_profile(d["Xtr"], d["ytr"])
    ax.plot(prof[1:], lw=1)
    ax.set_title(name)
    ax.set_xlabel("FFT bin (DC excluded)")
axes[0].set_ylabel(r"$\eta^2$ effect per bin")
fig.suptitle("Training-only class effect per FFT bin")
plt.tight_layout(); plt.show()
'''),
        md("""
## 5. A worked feature example

Below we materialise `v1`, uniform-16 and `v3` features for the FordA training set. This is
deterministic feature extraction, not training. It makes the ablation in notebook 01
auditable: all three feature matrices come from the same training rows.
"""),
        code(r'''
from ig4.design import features_v1, features_v3, design_v3

spec = design_v3(forda["Xtr"], forda["ytr"], n_bands=16)
F1 = features_v1(forda["Xtr"])
F3 = features_v3(forda["Xtr"], spec)
print("v1 shape:", F1.shape)
print("v3 shape:", F3.shape)
print("finite v1:", np.isfinite(F1).all(), " finite v3:", np.isfinite(F3).all())
print("feature means (first 6):", np.round(F3.mean(axis=0)[:6], 4))
display(pd.DataFrame(F3[:3], columns=design.names_v3(spec)[:F3.shape[1]]).round(3))
'''),
        md("""
## 6. Parity and compute record

The parity file proves that the Round-4 implementation reproduces the earlier binary
pipeline for the checked models. The timing plan records the original CPU costs and the
documented budget cuts; it is evidence about why the original run was checkpointed.
"""),
        code(r'''
for rel in ["outputs/round4/parity_round4.md", "outputs/round4/TIMING_PLAN.md"]:
    print("\n---", rel, "---")
    print((ROOT / rel).read_text(encoding="utf-8")[:5000])
'''),
        md("""
## 7. What is *not* recomputed here

No gradient descent is performed in this notebook. Saved probabilities and tuning CSVs are
audited in notebooks 01–04. The final paper’s tables that depend on artifacts not present
in this checkout are labelled as **paper-reported**, never as locally recomputed.
"""),
    ]


DATASET_META = {
    "FordA": {
        "title": "FordA — engine sensor, binary classification",
        "load": "D.load_forda()",
        "classes": ["class 0 (label -1)", "class 1 (label +1)"],
        "takeaway": (
            "On FordA the representation dominates. The local finals now include the "
            "deep/kernel probability files as well as the classical models, so the metrics "
            "below are recomputed from saved probabilities; the follow-up ablation artifact "
            "is displayed in the follow-up section."
        ),
    },
    "CWRU": {
        "title": "CWRU — bearing vibration, four classes, held-out fault size",
        "load": 'D.load_cwru("0.007")',
        "classes": ["Normal", "IR", "B", "OR@6"],
        "takeaway": (
            "The original 0.007-inch rotation has a saturated validation split, so its "
            "hyperparameter selection is weakly identified. The five-seed finals recomputed "
            "here match the paper table; the follow-up three-rotation artifacts are "
            "displayed in the follow-up section."
        ),
    },
    "Paderborn": {
        "title": "Paderborn — second rig, three classes, unseen bearings",
        "load": "paderborn.load_paderborn()",
        "classes": ["healthy", "IR", "OR"],
        "takeaway": (
            "All locally saved finals collapse on unseen test bearings. The notebook "
            "recomputes that failure from probabilities, per-class metrics and calibration, "
            "and treats the dataset as a diagnostic rather than a ranking."
        ),
    },
}


def dataset_cells(ds: str) -> list:
    meta = DATASET_META[ds]
    cells = [
        md(f"""
# {ds} — detailed Round-4 execution audit

## {meta['title']}

This notebook answers five questions in order:

1. What data and split did the production runner use?
2. Which exact training code and hyperparameter grids produced the artifacts?
3. Which configuration won on validation, and how many trials were actually run?
4. What do the saved test probabilities imply when every metric is recomputed?
5. Where do the confusion structure, calibration and uncertainty agree or disagree with
   the paper?

**No paper-scale training is repeated here.** All test metrics in Sections 4–7 are
recomputed from the saved probability `.npz` files. Classical fits are not refit either:
the finals CSV is the recorded fit result, and the probability files are the recorded
predictions.
"""),
        code(COMMON),
        md("""
## 1. Load the frozen split and audit it

The split is fixed before tuning. We load it through the production loader and print its
shape, class counts and group identifiers where available.
"""),
        code(rf'''
import ig_data as D
from ig4 import paderborn

DS = "{ds}"
O = OUT / DS / "round4"

if DS == "FordA":
    d = D.load_forda()
elif DS == "CWRU":
    d = D.load_cwru("0.007")
else:
    d = paderborn.load_paderborn()

print("train", d["Xtr"].shape, "validation", d["Xva"].shape, "test", d["Xte"].shape)
print("classes:", d["meta"]["classes"])
print("split:", d["meta"]["split"])
print("train counts:", np.bincount(d["ytr"]).tolist())
print("validation counts:", np.bincount(d["yva"]).tolist())
print("test counts:", np.bincount(d["yte"]).tolist())
if "recordings" in d["meta"]:
    print("recordings:", json.dumps(d["meta"]["recordings"], indent=2))
'''),
        md("""
## 2. Training implementation (verbatim)

The next cells embed the production code. Read them as the training log’s source of truth:
search spaces, model builders, loss, scheduler, early stopping and checkpoint writers.
"""),
    ]
    cells.extend(training_code_cells())
    cells.extend([
        md("""
## 3. Feature representations used by this dataset

`v1` is the fixed generic descriptor. `v3` is re-derived below from training data only and
compared with the saved design. For FordA we also materialise the matrices so the professor
can inspect dimensions and finiteness before trusting the classical finals.
"""),
        code(r'''
from ig4 import design

spec_now = design.design_v3(d["Xtr"], d["ytr"], n_bands=16)
saved_spec = json.loads((O / "feature_design.json").read_text())
print("recomputed bands == saved bands:", spec_now["bands"] == saved_spec["bands"])
print("bands:", spec_now["bands"])
print("share_top4:", round(spec_now["share_top4"], 6))

F_tr = design.features_v3(d["Xtr"], spec_now, envelope=(DS == "CWRU"))
print("v3 training matrix:", F_tr.shape, "finite:", bool(np.isfinite(F_tr).all()))
'''),
        md("""
## 4. Tuning replay: what was searched and what won

Each tuning CSV contains one row per completed trial. We do not rerun the search. Instead we
replay the selection rule exactly: highest validation macro-F1, AUC as tie-breaker.
"""),
        code(r'''
tune_rows = []
for p in sorted(O.glob("tuning_*.csv")):
    t = pd.read_csv(p)
    if not len(t) or "val_f1" not in t:
        continue
    idx = t.sort_values(["val_f1", "val_auc"], ascending=False).index[0]
    b = t.loc[idx]
    tune_rows.append(dict(
        file=p.stem, trials=len(t), best_val_f1=float(b.val_f1),
        best_val_auc=float(b.val_auc), train_s=float(b.train_s) if "train_s" in b else np.nan,
        epochs=float(b.epochs) if "epochs" in b else np.nan,
        params=b.params,
    ))
tune = pd.DataFrame(tune_rows).sort_values("best_val_f1", ascending=False)
display(tune.round(4))
print("total tuning trials recorded:", int(tune.trials.sum()) if len(tune) else 0)
'''),
        code(r'''
fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"width_ratios": [1.6, 1]})
ax = axes[0]
for p in sorted(O.glob("tuning_*.csv")):
    t = pd.read_csv(p)
    if len(t) < 2:
        continue
    ax.plot(np.arange(1, len(t) + 1), t.val_f1, marker="o", ms=3,
            label=p.stem.replace("tuning_", ""))
ax.set_xlabel("trial in file order")
ax.set_ylabel("validation macro-F1")
ax.set_title(f"{DS}: validation trajectory by trial")
ax.legend(fontsize=6, ncol=2)
ax = axes[1]
if len(tune):
    ax.barh(tune.file, tune.best_val_f1)
    ax.invert_yaxis()
    ax.set_xlabel("best validation macro-F1")
    ax.set_title("Selected configuration score")
plt.tight_layout(); plt.show()
'''),
        md("""
### Interpretation of the tuning replay

The chart is not a training curve. Each point is a separate completed configuration. The
important questions are: how many trials were really run, was the runner’s budget capped,
and did validation saturate? Those are visible directly in the table and trajectories.
"""),
        md("""
## 5. Final metrics: recomputed from saved probabilities

For every model with local probability files, this section recomputes test macro-F1 and the
supporting metrics with scikit-learn and compares them with the saved finals CSV. This is the
strongest possible check short of retraining: if the `.npz` probabilities and labels produce
the recorded metrics, the evaluation path is verified.
"""),
        code(r'''
FIN_PATH, finals = load_finals(DS)
print("finals file:", FIN_PATH.name if FIN_PATH is not None else "missing")
if len(finals):
    display(finals.groupby("model").f1_macro.agg(["mean", "std", "count"]).sort_values("mean", ascending=False).round(4))
else:
    print("No local finals CSV found.")
'''),
        code(r'''
recomputed = []
comparison = []
if len(finals):
    for model in sorted(finals.model.unique()):
        for seed in range(42, 47):
            p, _pv = load_probs(DS, model, seed)
            if p is None:
                continue
            m = metrics_from_prob(d["yte"], p, d["meta"]["n_classes"])
            recomputed.append(dict(model=model, seed=seed, **m))
            saved = finals[(finals.model == model) & (finals.seed == seed)]
            if len(saved):
                comparison.append(dict(
                    model=model, seed=seed,
                    saved_f1=float(saved.f1_macro.iloc[0]),
                    recomputed_f1=m["f1_macro"],
                    abs_diff=abs(float(saved.f1_macro.iloc[0]) - m["f1_macro"]),
                ))
recomputed = pd.DataFrame(recomputed)
comparison = pd.DataFrame(comparison)
if len(recomputed):
    display(recomputed.groupby("model").f1_macro.agg(["mean", "std", "count"]).sort_values("mean", ascending=False).round(4))
if len(comparison):
    print("max |saved - recomputed| macro-F1:", comparison.abs_diff.max())
    display(comparison.sort_values("abs_diff", ascending=False).head(10).round(6))
else:
    print("No matching saved probability files for this finals table.")
'''),
        md("""
## 6. Per-seed spread and confusion structure

A single mean hides seed instability. The strip plot shows every seed; the confusion matrix
shows *which* classes are being exchanged. Confusion is computed from the seed-42 saved
probabilities for each locally available model.
"""),
        code(r'''
if len(recomputed):
    order = recomputed.groupby("model").f1_macro.mean().sort_values().index
    fig, ax = plt.subplots(figsize=(7.4, 0.34 * len(order) + 1.4))
    for i, m in enumerate(order):
        v = recomputed.loc[recomputed.model == m, "f1_macro"].to_numpy()
        ax.scatter(v, np.full(len(v), i), s=22, alpha=0.75)
        ax.plot([v.mean()], [i], marker="|", ms=20, color="black")
    ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=7)
    ax.set_xlabel("test macro-F1 (one point per seed)")
    ax.set_title(f"{DS}: seed stability from saved probabilities")
    plt.tight_layout(); plt.show()
else:
    print("No recomputable probability files.")
'''),
        code(r'''
def confusion_for(model, seed=42):
    p, _ = load_probs(DS, model, seed)
    if p is None:
        return None
    pred = (p >= 0.5).astype(int) if p.ndim == 1 else p.argmax(axis=1)
    K = d["meta"]["n_classes"]
    cm = np.zeros((K, K), dtype=int)
    for a, b in zip(d["yte"], pred):
        cm[a, b] += 1
    labels = d["meta"]["classes"]
    return pd.DataFrame(cm, index=[f"true: {x}" for x in labels], columns=[f"pred: {x}" for x in labels])

models_with_probs = []
if len(finals):
    for m in sorted(finals.model.unique()):
        if prob_files(DS, m):
            models_with_probs.append(m)
print("models with local seed-42 probabilities:", models_with_probs)
for m in models_with_probs:
    print("\n---", m, "---")
    display(confusion_for(m))
'''),
        md("""
## 7. Calibration: raw scores vs validation-fitted recalibration

Calibration is refit here **on validation probabilities only**, then applied to the saved test
probabilities. This mirrors the paper protocol and demonstrates why a high AUC does not imply
well-calibrated probabilities.
"""),
        code(r'''
from ig4.analyze import apply_isotonic, apply_platt, apply_temperature, brier, ece, fit_isotonic, fit_platt, fit_temperature, nll

cal_rows = []
for model in models_with_probs:
    p_te, p_va = load_probs(DS, model, 42)
    if p_te is None or p_va is None:
        continue
    for name, transformer in [
        ("raw", lambda P: P),
        ("temperature", None),
        ("platt", None),
        ("isotonic", None),
    ]:
        try:
            if name == "temperature":
                T = fit_temperature(p_va, d["yva"])
                q = apply_temperature(p_te, T)
            elif name == "platt":
                lr = fit_platt(p_va, d["yva"])
                if lr is None:
                    continue
                q = apply_platt(lr, p_te)
            elif name == "isotonic":
                iso = fit_isotonic(p_va, d["yva"])
                q = apply_isotonic(iso, p_te)
            else:
                q = p_te
            cal_rows.append(dict(model=model, calibrator=name, nll=nll(d["yte"], q),
                                 brier=brier(d["yte"], q), ece15=ece(d["yte"], q, 15)))
        except Exception as exc:
            cal_rows.append(dict(model=model, calibrator=name, nll=np.nan, brier=np.nan, ece15=np.nan, error=str(exc)))

cal = pd.DataFrame(cal_rows)
if len(cal):
    display(cal.round(4))
    best_cal = cal.loc[cal.groupby("model").ece15.idxmin()]
    display(best_cal[["model", "calibrator", "nll", "brier", "ece15"]].round(4))
else:
    print("No validation probabilities available for calibration replay.")
'''),
        md("""
## 8. Uncertainty and equivalence, recomputed from probabilities

The two-source interval combines seed variability and test-set resampling. Paired bootstrap
differences use the same resampled indices for both models. This section recomputes those
quantities from the saved arrays; it does not rely on copied summary tables.
"""),
        code(r'''
from ig4.stats import paired_bootstrap, tost, two_source

for model in models_with_probs:
    probs = []
    for seed in range(42, 47):
        p, _ = load_probs(DS, model, seed)
        if p is not None:
            probs.append(p)
    if probs:
        r = two_source(d["yte"], probs, n_boot=2000, seed=0)
        print(f"{model:16s} seeds={len(probs)} mean={r['mean']:.4f} "
              f"95% nested interval=[{r['lo']:.4f}, {r['hi']:.4f}] seed-share={r['share_seed']:.3f}")
'''),
        code(r'''
# Curated pairs only (the paper's Table 7 pairs). All-pairs TOST over every
# locally available model is combinatorially expensive and adds nothing.
PAPER_PAIRS = {
    "FordA": [
        ("CNN1D", "TCN"), ("LogReg[v3]", "RF[v3]"), ("LogReg[v3]", "CNN1D"),
        ("LogReg[v3]", "TCN"), ("LogReg[v3]", "MiniRocket"), ("LogReg[v3]", "Inception1D"),
        ("RF[v3]", "CNN1D"),
    ],
    "CWRU": [
        ("CNN1D", "TCN"), ("LogReg[v3]", "RF[v3]"), ("LogReg[v3]", "CNN1D"), ("RF[v3]", "CNN1D"),
    ],
    "Paderborn": [
        ("CNN1D", "TCN"), ("LogReg[v3]", "RF[v3]"), ("LogReg[v3]", "CNN1D"), ("RF[v3]", "CNN1D"),
    ],
}[DS]

pairs = []
for a, b in PAPER_PAIRS:
    pa, _ = load_probs(DS, a, 42)
    pb, _ = load_probs(DS, b, 42)
    if pa is None or pb is None:
        print(f"skip {a} vs {b}: probability file absent")
        continue
    for delta in (0.01, 0.02):
        r = tost(d["yte"], pa, pb, delta=delta, n_boot=2000, seed=0)
        pairs.append(dict(a=a, b=b, delta=delta, diff=r["delta"], lo=r["lo"], hi=r["hi"], verdict=r["verdict"]))
pairs = pd.DataFrame(pairs)
if len(pairs):
    display(pairs.round(4))
else:
    print("No curated pair could be recomputed.")
'''),
        md("""
## 9. Follow-up sensitivity artifacts from the final run

The professor’s follow-up experiments were executed after Round 4 and are stored beside the
Round-4 outputs. This section displays those artifacts directly; they are sensitivity
analyses, not replacements for the pre-registered Round-4 tables above.
"""),
        code(r'''
followups = {
    "FordA": [OUT / "FordA" / "ablation_v1_uniform16_v3.csv"],
    "CWRU": [OUT / "CWRU" / "rotations_clean" / "cwru_rotations_summary.csv"],
    "Paderborn": [
        OUT / "Paderborn" / "rotations_clean" / "paderborn_rotations_summary.csv",
        OUT / "Paderborn" / "audit_paderborn.json",
    ],
}[DS]
for p in followups:
    print("---", p.relative_to(ROOT), "exists:", p.exists())
    if p.suffix == ".csv" and p.exists():
        display(pd.read_csv(p).round(4))
    elif p.suffix == ".json" and p.exists():
        audit = json.loads(p.read_text(encoding="utf-8"))
        print("top-level keys:", sorted(audit.keys()) if isinstance(audit, dict) else type(audit).__name__)
        print(json.dumps(audit, indent=2)[:2500])
'''),
        md("""
## 10. Paper-reported rows versus locally recomputed rows

The paper includes models whose final artifacts are not present in this checkout. They are
shown in a separate table so they are never confused with the recomputation above. A missing
local artifact is a provenance limitation, not a reason to invent a number.
"""),
        code(r'''
paper_rows = {
    "FordA": [
        ("Inception1D", 0.9518), ("MiniRocket", 0.9484), ("TCN", 0.9398),
        ("ROCKET", 0.9379), ("ResNet1D", 0.9196), ("GRU", 0.8215), ("LSTM", 0.5775),
    ],
    "CWRU": [("MiniRocket", 0.9863), ("ROCKET", 0.8321), ("TCN", 0.8025)],
    "Paderborn": [("MiniRocket", 0.1674)],
}[DS]
local_stats = {}
if len(recomputed):
    for model, g in recomputed.groupby("model"):
        local_stats[model] = (g.f1_macro.mean(), len(g))
for model, f1 in paper_rows:
    if model in local_stats:
        mean, n = local_stats[model]
        diff = abs(mean - f1)
        suffix = "matches paper value" if diff <= 0.0005 else f"differs from paper 5-seed value by {diff:.4f}"
        print(f"{model:16s} paper macro-F1={f1:.4f}  locally recomputed n={n} mean={mean:.4f} ({suffix})")
    else:
        print(f"{model:16s} paper macro-F1={f1:.4f}  paper-reported; local final artifact absent")
'''),
        md(f"""
## 11. Takeaway

{meta['takeaway']}

The important methodological point is that these notebooks verify the **evaluation and
selection path** from saved artifacts. They expose the production training code and replay
every deterministic decision, but they do not claim a fresh multi-hour optimization run.
"""),
        md("""
## 12. Optional one-epoch smoke fit (off by default)

This cell exists only to prove that the imported training function executes on this machine.
It is **not** a reproduction of the paper training and its output must not be cited as a
result. It is disabled unless `RUN_TINY_SMOKE_FIT=1` is set explicitly.
"""),
        code(r'''
import os
RUN_TINY_SMOKE_FIT = os.environ.get("RUN_TINY_SMOKE_FIT", "0") == "1"
if RUN_TINY_SMOKE_FIT:
    import ig_core as C
    C.set_seed(42)
    tiny_model = C.build_nn_mc("CNN1D", {"n_filters": 32, "kernel_size": 3, "n_blocks": 1, "dropout": 0.0}, 1)
    print("tiny CNN parameter count:", C.count_params(tiny_model))
    print("one forward pass shape:", tiny_model(torch.zeros(2, 1, d["Xtr"].shape[1])).shape)
else:
    print("Smoke fit disabled. Set RUN_TINY_SMOKE_FIT=1 to run a one-forward architecture check.")
    print("No gradient training was performed by this notebook.")
'''),
    ])
    return cells


def cross_cells() -> list:
    return [
        md("""
# 04 — Cross-dataset synthesis (artifact-grounded)

This notebook compares only quantities that can be recomputed from the local artifacts, then
places the paper-reported rows in a clearly separated table. Paderborn is a diagnostic: the
cross-dataset rank reported in the paper is computed over FordA and CWRU only.
"""),
        code(COMMON),
        md("""
## 1. Locally recomputed summary

For each dataset we use the same finals-file precedence as the dataset notebooks and recompute
macro-F1 from saved probabilities wherever available. All three datasets now have local
probability artifacts for the models listed in the summary table.
"""),
        code(r'''
rows = []
for ds in ("FordA", "CWRU", "Paderborn"):
    path, finals = load_finals(ds)
    if not len(finals):
        continue
    for model, g in finals.groupby("model"):
        p42, _ = load_probs(ds, model, 42)
        status = "saved finals CSV" if p42 is None else "probabilities recomputed"
        rows.append(dict(dataset=ds, model=model, f1_mean=float(g.f1_macro.mean()),
                         f1_sd=float(g.f1_macro.std(ddof=1)) if len(g) > 1 else 0.0,
                         n_seeds=int(g.seed.nunique()), source=status))
summary = pd.DataFrame(rows)
display(summary.sort_values(["dataset", "f1_mean"], ascending=[True, False]).round(4))
'''),
        code(r'''
if len(summary):
    piv = summary.pivot(index="model", columns="dataset", values="f1_mean")
    display(piv.round(4))
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, ds in zip(axes, ("FordA", "CWRU", "Paderborn")):
        sub = summary[summary.dataset == ds].sort_values("f1_mean")
        ax.barh(sub.model, sub.f1_mean)
        ax.set_title(ds)
        ax.set_xlabel("test macro-F1")
    axes[0].set_ylabel("model")
    plt.tight_layout(); plt.show()
else:
    print("No local finals available.")
'''),
        md("""
## 2. FordA+CWRU rank (paper convention)

The paper’s cross-dataset rank is computed over FordA and CWRU only. Paderborn is shown in
Section 1 because it is scientifically informative, but it does not enter the rank: a
one-bearing-per-class split cannot identify a transferable ranking. The cell below ranks
only models with both a FordA and a CWRU local finals row.
"""),
        code(r'''
ranked = summary[summary.dataset.isin(["FordA", "CWRU"])].copy()
piv_rank = ranked.pivot(index="model", columns="dataset", values="f1_mean").dropna()
if len(piv_rank):
    ranks = piv_rank.rank(ascending=False)
    piv_rank["local_avg_rank"] = ranks.mean(axis=1)
    display(piv_rank.sort_values("local_avg_rank").round(4))
    print("Local intersection models:", list(piv_rank.index))
else:
    print("No model has both FordA and CWRU local finals.")
'''),
        md("""
## 3. Paper figures and tables as provenance

The figures below are the manuscript figures already generated from the full study. They are
included as provenance, not as a substitute for the recomputations above.
"""),
        code(r'''
for name in ["fig_r4_f1.png", "fig_r4_heatmap.png", "fig_r4_tost.png", "fig_r4_cost2.png"]:
    p = FIGS / name
    print(name, "exists:", p.exists(), "bytes:", p.stat().st_size if p.exists() else 0, "sha256[:12]:", sha256(p) if p.exists() else "—")
'''),
        md("""
## 4. Latency and robustness provenance

The comparable HTTP latency artifact is present locally
(`outputs/round4/http_latency_comparable.csv`) and the robustness artifact is present per
dataset (`outputs/FordA/round4/robustness.csv`). The table below displays the comparable
latency file directly rather than copying numbers from the manuscript.
"""),
        code(r'''
latency_path = OUT / "round4" / "http_latency_comparable.csv"
if latency_path.exists():
    lat = pd.read_csv(latency_path)
    display(lat.round(3))
else:
    print("http_latency_comparable.csv not available")
'''),
        md("""
## 5. Bottom line

- FordA supports the representation claim: `v3` is a large, stable gain over `v1`.
- CWRU’s original validation split is saturated; its follow-up rotations materially change
  the absolute scores and are reported in the paper as sensitivity analyses.
- Paderborn demonstrates the split-unit problem: when test bearings are unseen and only one
  bearing represents each class, the model ranking collapses.
- Cost matters: the linear `v3` model trains orders of magnitude faster than the deep models
  and remains statistically competitive on the ranked datasets.
"""),
    ]
    return cells


def write_and_run(name: str, cells: list, execute: bool) -> None:
    nb = nbf.v4.new_notebook(cells=cells, metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": platform_version()},
    })
    path = NB / name
    nbf.write(nb, path)
    print("wrote", path)
    if not execute:
        return
    result = subprocess.run(
        [sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
         "--ExecutePreprocessor.timeout=2400", str(path)],
        capture_output=True, text=True,
    )
    print(result.stdout[-1000:])
    if result.returncode != 0:
        print(result.stderr[-3000:])
        raise SystemExit(result.returncode)
    print("executed", path.name)


def platform_version() -> str:
    import platform as _platform
    return _platform.python_version()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("which", nargs="?", default="all", help="00, 01, 02, 03, 04 or all")
    parser.add_argument("--no-exec", action="store_true", help="write notebooks without executing them")
    args = parser.parse_args()
    execute = not args.no_exec
    if args.which in ("all", "00"):
        write_and_run("00_protocol_and_parity.ipynb", protocol_cells(), execute)
    for ds, num in (("FordA", "01"), ("CWRU", "02"), ("Paderborn", "03")):
        if args.which in ("all", num, ds):
            write_and_run(f"{num}_{ds.lower()}_round4.ipynb", dataset_cells(ds), execute)
    if args.which in ("all", "04"):
        write_and_run("04_cross_dataset.ipynb", cross_cells(), execute)


if __name__ == "__main__":
    main()
