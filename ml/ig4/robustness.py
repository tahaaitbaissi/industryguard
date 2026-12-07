"""Robustness: train clean, evaluate on perturbed test inputs only.

The models are retrained once (seed 42) at the final budget from the best tuned
configuration, because the final runs do not persist weights.  Every model sees the
same perturbed arrays.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

import ig_core as C
import ig_data as D
from ig4 import classical, design, paderborn
from ig4 import runner as R

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def get_data(ds):
    if ds == "FordA":
        return D.load_forda()
    if ds == "CWRU":
        return D.load_cwru("0.007")
    return paderborn.load_paderborn()


def perturb(X, kind, severity, seed=0):
    rng = np.random.default_rng(seed)
    X = X.astype(np.float32).copy()
    if kind == "noise":
        # X is per-window z-normalised, so signal power is 1
        sigma = 10 ** (-severity / 20.0)
        return X + rng.normal(0, sigma, X.shape).astype(np.float32)
    if kind == "impulse":
        n = max(1, int(severity * X.shape[1]))
        idx = rng.integers(0, X.shape[1], size=(len(X), n))
        amp = 5.0 * rng.choice([-1.0, 1.0], size=(len(X), n))
        for i in range(len(X)):
            X[i, idx[i]] += amp[i]
        return X
    if kind == "missing":
        mask = rng.random(X.shape) < severity
        X[mask] = 0.0
        return X
    if kind == "scale":
        return X * severity
    if kind == "offset":
        return X + severity
    raise ValueError(kind)


def best_params(ds, model, repr_name=None):
    o = OUT / ds / "round4"
    f = o / (f"tuning_{model}_{repr_name}.csv" if repr_name else f"tuning_{model}.csv")
    if not f.exists():
        return None
    t = pd.read_csv(f)
    if not len(t):
        return None
    return json.loads(t.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]["params"])


def build_and_fit(ds, model, d, F, n_classes):
    repr_name = "v3" if model in classical.GRIDS else None
    params = best_params(ds, model, repr_name)
    if params is None:
        return None
    if model in classical.GRIDS:
        Ftr, Fva, Fte = F[repr_name]
        clf = classical.build_classical(model, params, 42, n_classes)
        clf.fit(Ftr, d["ytr"])
        return ("classical", clf, Fte)
    head = 1 if n_classes == 2 else n_classes
    cnt = np.bincount(d["ytr"], minlength=n_classes).astype(float)
    cw = cnt.sum() / (n_classes * np.maximum(cnt, 1)) if n_classes > 2 else None
    pw = float(cw[1] / cw[0]) if (n_classes == 2 and cw is not None) else None
    f = R.DOWNSAMPLE.get(model, 1)
    full = {**R.DEEP_FIXED[model], **params}
    net, _, _ = C.train_nn(model, full,
                           (d["Xtr"][:, ::f], d["ytr"], d["Xva"][:, ::f], d["yva"]),
                           seed=42, max_epochs=R.FINAL_EPOCHS,
                           patience=R.PATIENCE_FINAL, n_classes=head,
                           class_weights=cw, pos_weight=pw)
    return ("deep", net, d["Xte"][:, ::f], f)


def predict(kind, obj, X, f=1, n_classes=2):
    if kind == "classical":
        P = obj.predict_proba(X)
    else:
        P = C.predict_proba_nn(obj, X[:, ::f])
    return P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--models", default="LogReg,RF,CNN1D,TCN")
    args = ap.parse_args()
    ds = args.dataset
    torch.set_num_threads(C.NTHREADS)
    d = get_data(ds)
    n_classes = d["meta"]["n_classes"]
    F = R.representations(d)
    F.pop("_spec", None)
    y = d["yte"]

    grid = []
    for snr in (30, 20, 10, 5, 0):
        grid.append(("noise", snr))
    for frac in (0.01, 0.05, 0.10, 0.20):
        grid.append(("impulse", frac))
        grid.append(("missing", frac))
    for s in (0.5, 0.8, 1.2, 2.0):
        grid.append(("scale", s))
    for off in (0.1, 0.5):
        grid.append(("offset", off))

    rows = []
    for model in [m.strip() for m in args.models.split(",") if m.strip()]:
        built = build_and_fit(ds, model, d, F, n_classes)
        if built is None:
            print(f"  {model}: no tuning file, skipped", flush=True)
            continue
        kind, obj, Xte = built[0], built[1], built[2]
        f = built[3] if len(built) > 3 else 1
        for pert, sev in grid:
            Xp = perturb(Xte, pert, sev, seed=1234)
            P = predict(kind, obj, Xp, f, n_classes)
            f1 = C.classification_metrics(y, P, n_classes=n_classes)["f1_macro"]
            rows.append(dict(dataset=ds, model=model, perturbation=pert,
                             severity=sev, f1=f1))
        clean = C.classification_metrics(
            y, predict(kind, obj, Xte, f, n_classes), n_classes=n_classes)["f1_macro"]
        rows.append(dict(dataset=ds, model=model, perturbation="clean", severity=0,
                         f1=clean))
        print(f"  {model}: clean {clean:.4f}", flush=True)

    o = OUT / ds / "round4"
    o.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(o / "robustness.csv", index=False)
    print("wrote", o / "robustness.csv")


if __name__ == "__main__":
    main()
