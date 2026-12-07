"""Rebuild finals.csv / final_table.csv from the saved probability files.

Needed when a run was interrupted after saving per-seed probabilities but before the
aggregate table was written.  Model names follow the runner's convention.
"""
from __future__ import annotations
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import ig_core as C
import ig_data as D
from ig4 import paderborn

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
CLASSICAL = ("LogReg", "RF", "XGBoost", "SVM", "MLP")


def labels(ds):
    if ds == "FordA":
        d = D.load_forda()
    elif ds == "CWRU":
        d = D.load_cwru("0.007")
    else:
        d = paderborn.load_paderborn()
    return d["yte"], d["meta"]["n_classes"]


def model_name(stem):
    m = re.match(r"^(LogReg|RF|XGBoost|SVM|MLP)_(v1|v3)$", stem)
    if m:
        return f"{m.group(1)}[{m.group(2)}]"
    return stem


def main(ds):
    o = OUT / ds / "round4"
    yte, n_classes = labels(ds)
    rows = []
    for f in sorted(o.glob("probs_*_seed*.npz")):
        m = re.match(r"^probs_(.+)_seed(\d+)\.npz$", f.name)
        if not m:
            continue
        stem, seed = m.group(1), int(m.group(2))
        z = np.load(f)
        p = z["prob"]
        met = C.classification_metrics(yte, p, n_classes=n_classes)
        rows.append(dict(model=model_name(stem), seed=seed, train_s=np.nan, **met))
    df = pd.DataFrame(rows).sort_values(["model", "seed"])
    df.to_csv(o / "finals.csv", index=False)
    tab = df.groupby("model").agg(
        f1_mean=("f1_macro", "mean"), f1_sd=("f1_macro", "std"),
        auc_mean=("roc_auc", "mean"), train_s=("train_s", "mean")).reset_index()
    tab.to_csv(o / "final_table.csv", index=False)
    print(tab.round(4).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
