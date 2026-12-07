"""5-fold cross-validation on the training file only (never touches the test set).

For each fold: 4/5 train, 1/5 held-out. Neural nets use an inner 10% split of the
training part for early stopping, so the held-out fold is never used for any choice.
Budget matches the tuning budget (40 epochs, patience 12), not the 100-epoch finals;
this is a consistency check, not a replacement for the test evaluation.
"""
import json, time
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split
import torch

import ig_core as C

OUT2 = C.OUT2
N_FOLDS = 5
TUNE_EPOCHS, PATIENCE = 40, 12

X, y, Xte, yte = C.load_data()          # test arrays are loaded but never used below
F = {fs: (C.FEATURE_FN[fs](X),) for fs in ("v1", "v2")}

MODELS = [("LogReg-v1", "classical", "LogReg", "v1"),
          ("RF-v1", "classical", "RandomForest", "v1"),
          ("LogReg-v2", "classical", "LogReg", "v2"),
          ("RF-v2", "classical", "RandomForest", "v2"),
          ("CNN1D", "deep", "CNN1D", None),
          ("TCN", "deep", "TCN", None)]

path = OUT2 / "cv5.csv"
skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=C.SEED)

for label, kind, name, fs in MODELS:
    params = (json.loads((OUT2 / f"best_{name}_v2.json").read_text()) if fs == "v2"
              else json.loads((OUT2 / f"best_{name}_v1.json").read_text()) if fs == "v1"
              else json.loads((OUT2 / f"best_{name}_ext.json").read_text()))
    for fold, (tr, va) in enumerate(skf.split(X, y)):
        done = pd.read_csv(path) if path.exists() else pd.DataFrame()
        if len(done) and ((done.model == label) & (done.fold == fold)).any():
            print(f"[{label}] fold {fold} cached", flush=True)
            continue
        t0 = time.perf_counter()
        if kind == "classical":
            pipe = C.make_sklearn(name, params, C.SEED).fit(F[fs][0][tr], y[tr])
            prob = pipe.predict_proba(F[fs][0][va])[:, 1]
            info = dict(train_time_s=time.perf_counter() - t0, n_epochs_run=None)
        else:
            fit, inner = train_test_split(np.arange(len(tr)), test_size=0.10,
                                          stratify=y[tr], random_state=C.SEED)
            model, hist, info = C.train_nn(name, params,
                                           (X[tr][fit], y[tr][fit], X[tr][inner], y[tr][inner]),
                                           seed=C.SEED, max_epochs=TUNE_EPOCHS,
                                           patience=PATIENCE)
            prob = C.predict_proba_nn(model, X[va])
        m = C.classification_metrics(y[va], prob)
        row = dict(model=label, fold=fold, n_train=len(tr), n_eval=len(va),
                   **{f"val_{k}": v for k, v in m.items()},
                   train_time_s=info["train_time_s"], n_epochs_run=info["n_epochs_run"])
        pd.DataFrame([row]).to_csv(path, mode="a", header=not path.exists(), index=False)
        print(f"[{label}] fold {fold}: F1 {m['f1_macro']:.4f} AUC {m['roc_auc']:.4f} "
              f"({info['train_time_s']:.0f}s)", flush=True)

df = pd.read_csv(path)
summary = df.groupby("model")[["val_accuracy", "val_f1_macro", "val_roc_auc"]].agg(["mean", "std"])
summary.columns = [f"{a}_{b}" for a, b in summary.columns]
summary = summary.round(4)
summary.to_csv(OUT2 / "cv5_summary.csv")
print("\n" + summary.to_string())
