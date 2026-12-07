"""5-fold cross-validation with the SAME budget as the final training (spec #38).

FordA: stratified 5-fold on the official training file.
CWRU : grouped by load (loads 0,1,3 of the training pool), never random folds.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sklearn.model_selection import StratifiedKFold

import ig_core as C
import ig_data as D
from ig4 import design, deep, classical, runner

ROOT = Path(__file__).resolve().parent.parent


def cv_folds(name, d, y):
    if name == "FordA":
        skf = StratifiedKFold(5, shuffle=True, random_state=42)
        return list(skf.split(np.zeros(len(y)), y))
    # CWRU: grouped by load
    rec = np.concatenate([d["meta"]["rec_ids"]["train"], d["meta"]["rec_ids"]["val"]])
    meta = pd.read_csv(ROOT / "outputs" / "CWRU" / "files_meta.csv")
    load = meta.set_index("recording_id")["load"].to_dict()
    loads = np.array([load[str(r)] for r in rec])
    return [(np.where(loads != l)[0], np.where(loads == l)[0]) for l in (0, 1, 3)]


def run(name):
    d = runner.get_data(name)
    o = runner.out_dir(name)
    best = json.loads((o / "best_configs.json").read_text())
    n_classes = d["meta"]["n_classes"]
    F = runner.representations(d)
    F.pop("_spec")
    Xall = np.concatenate([d["Xtr"], d["Xva"]])
    yall = np.concatenate([d["ytr"], d["yva"]])
    Fv3 = design.features_v3(Xall, design.design_v3(Xall, yall))
    folds = cv_folds(name, d, yall)
    rows = []
    head = 1 if n_classes == 2 else n_classes
    cnt = np.bincount(yall, minlength=n_classes).astype(float)
    cw = cnt.sum() / (n_classes * np.maximum(cnt, 1)) if n_classes > 2 else None
    pw = float(cw[1] / cw[0]) if (n_classes == 2 and cw is not None) else None

    for k, (tr, va) in enumerate(folds):
        for mname in ("LogReg", "RF"):
            params, _ = best[f"{mname}|v3"]
            clf = classical.build_classical(mname, params, 42, n_classes)
            clf.fit(Fv3[tr], yall[tr])
            p = clf.predict_proba(Fv3[va])
            m = C.classification_metrics(yall[va], p, n_classes=n_classes)
            rows.append(dict(model=mname, fold=k, **m))
        for mname in ("CNN1D", "TCN"):
            params, _ = best[mname]
            model, _, _ = C.train_nn(mname, params, (Xall[tr], yall[tr], Xall[va], yall[va]),
                                     seed=42, max_epochs=runner.FINAL_EPOCHS,
                                     patience=runner.PATIENCE_FINAL, n_classes=head,
                                     class_weights=cw, pos_weight=pw)
            p = C.predict_proba_nn(model, Xall[va])
            m = C.classification_metrics(yall[va], p, n_classes=n_classes)
            rows.append(dict(model=mname, fold=k, **m))
        print(f"  fold {k} done", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(o / "cv5.csv", index=False)
    s = df.groupby("model")[["accuracy", "f1_macro", "roc_auc"]].agg(["mean", "std"])
    s.columns = [f"{a}_{b}" for a, b in s.columns]
    s.to_csv(o / "cv5_summary.csv")
    print(s.round(4).to_string())


if __name__ == "__main__":
    torch.set_num_threads(C.NTHREADS)
    deep.register(C)
    run(sys.argv[1])
