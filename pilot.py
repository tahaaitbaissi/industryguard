"""Pilot on TRAIN/VALIDATION only (no test), to check feasibility and set budgets."""
import json, time
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, accuracy_score
import torch

import ig_data as D
import ig_features as F
import ig_core as C

OUT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL\outputs\cross_dataset")
OUT.mkdir(parents=True, exist_ok=True)
rows = []
torch.set_num_threads(C.NTHREADS)


def class_weights(y, n_classes):
    cnt = np.bincount(y, minlength=n_classes).astype(float)
    w = cnt.sum() / (n_classes * np.maximum(cnt, 1))
    return w


for name in ("Wafer", "CWRU[0.007]"):
    d = D.load_dataset(name)
    n_classes = d["meta"]["n_classes"]
    Xtr, ytr, Xva, yva = d["Xtr"], d["ytr"], d["Xva"], d["yva"]
    width = min(64, Xtr.shape[1] // 4)
    spec = F.design_spec(Xtr, ytr, width=width)
    Fg_tr, Fg_va = F.generic_features(Xtr), F.generic_features(Xva)
    Fd_tr, Fd_va = F.build_features(Xtr, spec), F.build_features(Xva, spec)

    for fname, A, B in (("generic", Fg_tr, Fg_va), ("designed", Fd_tr, Fd_va)):
        for mname, mdl in (("LogReg", LogisticRegression(max_iter=3000, class_weight="balanced")),
                           ("RF", RandomForestClassifier(n_estimators=300, n_jobs=-1,
                                                         class_weight="balanced_subsample",
                                                         random_state=42))):
            t0 = time.perf_counter()
            pipe = Pipeline([("s", StandardScaler()), ("c", mdl)]).fit(A, ytr)
            fit = time.perf_counter() - t0
            pred = pipe.predict(B)
            rows.append(dict(dataset=name, features=fname, model=mname,
                             val_f1=f1_score(yva, pred, average="macro"),
                             val_acc=accuracy_score(yva, pred), train_s=fit))
            print(f"{name:12s} {fname:9s} {mname:7s} val-F1 {rows[-1]['val_f1']:.4f} ({fit:.1f}s)")

    # tiny nets: 3 epochs, timing per epoch
    w = class_weights(ytr, n_classes) if name == "Wafer" else None
    for mname, params in (("CNN1D", dict(n_filters=64, n_blocks=3, kernel_size=11,
                                         dropout=0.0, lr=1e-3)),
                          ("TCN", dict(n_levels=6 if name == "Wafer" else 8, n_channels=32,
                                       kernel_size=3, dropout=0.1, pooling="last", lr=1e-3))):
        t0 = time.perf_counter()
        model, hist, info = C.train_nn(mname, params, (Xtr, ytr, Xva, yva), seed=42,
                                       max_epochs=3, patience=3, n_classes=n_classes,
                                       class_weights=w)
        dt = time.perf_counter() - t0
        prob = C.predict_proba_nn(model, Xva)
        pred = prob.argmax(1) if prob.ndim > 1 else (prob >= 0.5).astype(int)
        f1 = f1_score(yva, pred, average="macro")
        rows.append(dict(dataset=name, features="raw", model=mname, val_f1=f1,
                         val_acc=accuracy_score(yva, pred), train_s=dt,
                         s_per_epoch=dt / 3, params=C.count_params(model)))
        print(f"{name:12s} raw       {mname:7s} val-F1 {f1:.4f} "
              f"({dt/3:.1f}s/epoch, {C.count_params(model)} params)")

df = pd.DataFrame(rows)
df.to_csv(OUT / "pilot.csv", index=False)

lines = ["# Pilot (train/validation only, seed 42)", "",
         "Purpose: check that the task is feasible on CPU and not trivially saturated on",
         "validation. **The test sets were not opened.**", "",
         df.round(4).to_string(index=False), ""]
(OUT / "pilot.md").write_text("\n".join(lines), encoding="utf-8")
print("\n" + df.round(4).to_string(index=False))
