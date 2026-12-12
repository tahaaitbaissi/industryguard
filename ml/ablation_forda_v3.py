"""Step 2 — Professor's Sections 1.3 & 2.1:
Isolate the effect of supervised v3 bands on FordA using the exact same LogReg,
partitions, and validation selection rule:
  1. v1 (initial: 10 time stats + centroid + spread + 8 uniform bands)
  2. uniform_16 (10 time stats + centroid + spread + 16 uniform FFT bands, log1p(16*e/total))
  3. v3 (10 time stats + centroid + spread + 16 supervised equal-effect-mass FFT bands)
Also verifies 5-fold stratified CV on FordA_TRAIN where v3 bands are re-learned inside each fold.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ig_data import load_forda, read_ucr_tsv, DATA
from ig4.design import time_block, design_v3, features_v3, features_v1

OUT_DIR = Path(__file__).resolve().parent / "outputs" / "FordA"
C_GRID = [0.01, 0.1, 1.0, 10.0, 100.0]


def design_uniform_16(length: int, n_bands: int = 16) -> dict:
    n_freq = length // 2 + 1
    chunks = np.array_split(np.arange(1, n_freq), n_bands)
    bands = [[int(c[0]), int(c[-1]) + 1] for c in chunks]
    return dict(kind="uniform_16", n_bands=len(bands), bands=bands, length=int(length))


def tune_and_eval_logreg(Ftr, ytr, Fva, yva, Fte, yte, seed=42):
    best = None
    trials = []
    for C in C_GRID:
        pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(C=C, max_iter=2000, random_state=seed)),
        ])
        pipe.fit(Ftr, ytr)
        p_va = pipe.predict_proba(Fva)[:, 1]
        pred_va = (p_va >= 0.5).astype(int)
        va_f1 = float(f1_score(yva, pred_va, average="macro"))
        va_auc = float(roc_auc_score(yva, p_va))
        trials.append({"C": C, "val_macro_f1": va_f1, "val_auc": va_auc})
        key = (va_f1, va_auc)
        if best is None or key > best[0]:
            best = (key, C, pipe)
    _, best_C, best_pipe = best
    p_te = best_pipe.predict_proba(Fte)[:, 1]
    pred_te = (p_te >= 0.5).astype(int)
    return {
        "best_C": best_C,
        "val_macro_f1": best[0][0],
        "val_auc": best[0][1],
        "test_macro_f1": float(f1_score(yte, pred_te, average="macro")),
        "test_accuracy": float(accuracy_score(yte, pred_te)),
        "test_auc": float(roc_auc_score(yte, p_te)),
        "trials": trials,
    }


def main():
    d = load_forda()
    Xtr, ytr, Xva, yva, Xte, yte = d["Xtr"], d["ytr"], d["Xva"], d["yva"], d["Xte"], d["yte"]

    # 1. v1
    r_v1 = tune_and_eval_logreg(
        features_v1(Xtr), ytr, features_v1(Xva), yva, features_v1(Xte), yte
    )
    # 2. uniform_16 (same log1p(16 * e / total) scaling as v3)
    spec_u16 = design_uniform_16(Xtr.shape[1], n_bands=16)
    r_u16 = tune_and_eval_logreg(
        features_v3(Xtr, spec_u16), ytr,
        features_v3(Xva, spec_u16), yva,
        features_v3(Xte, spec_u16), yte,
    )
    # 3. v3 supervised (learned strictly on Xtr, ytr)
    spec_v3 = design_v3(Xtr, ytr, n_bands=16)
    r_v3 = tune_and_eval_logreg(
        features_v3(Xtr, spec_v3), ytr,
        features_v3(Xva, spec_v3), yva,
        features_v3(Xte, spec_v3), yte,
    )

    # 4. 5-fold stratified CV on FordA_TRAIN (3601 series), re-learning v3 inside each fold
    X_full, y_full = read_ucr_tsv(DATA / "FordA" / "FordA_TRAIN.tsv")
    y_full = (y_full == 1).astype(int)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_rows = []
    for fold, (tr_idx, va_idx) in enumerate(skf.split(X_full, y_full)):
        Xf_tr, yf_tr = X_full[tr_idx], y_full[tr_idx]
        Xf_va, yf_va = X_full[va_idx], y_full[va_idx]
        # v1
        p1 = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(C=r_v1["best_C"], max_iter=2000))])
        p1.fit(features_v1(Xf_tr), yf_tr)
        f1_v1 = float(f1_score(yf_va, p1.predict(features_v1(Xf_va)), average="macro"))
        # uniform_16
        p2 = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(C=r_u16["best_C"], max_iter=2000))])
        p2.fit(features_v3(Xf_tr, spec_u16), yf_tr)
        f1_u16 = float(f1_score(yf_va, p2.predict(features_v3(Xf_va, spec_u16)), average="macro"))
        # v3 re-learned strictly on Xf_tr, yf_tr
        sp_fold = design_v3(Xf_tr, yf_tr, n_bands=16)
        p3 = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(C=r_v3["best_C"], max_iter=2000))])
        p3.fit(features_v3(Xf_tr, sp_fold), yf_tr)
        f1_v3 = float(f1_score(yf_va, p3.predict(features_v3(Xf_va, sp_fold)), average="macro"))
        cv_rows.append({"fold": fold, "v1": f1_v1, "uniform_16": f1_u16, "v3": f1_v3})

    cv_df = pd.DataFrame(cv_rows)
    rows = [
        {"descriptor": "v1 (8 uniform bands + time)", "n_features": 20, **r_v1,
         "cv5_mean": float(cv_df["v1"].mean()), "cv5_std": float(cv_df["v1"].std())},
        {"descriptor": "uniform_16 (16 uniform FFT bands + time)", "n_features": 28, **r_u16,
         "cv5_mean": float(cv_df["uniform_16"].mean()), "cv5_std": float(cv_df["uniform_16"].std())},
        {"descriptor": "v3 (16 supervised eta^2 FFT bands + time)", "n_features": 12 + spec_v3["n_bands"], **r_v3,
         "cv5_mean": float(cv_df["v3"].mean()), "cv5_std": float(cv_df["v3"].std())},
    ]
    df_out = pd.DataFrame([{k: v for k, v in r.items() if k != "trials"} for r in rows])
    df_out.to_csv(OUT_DIR / "ablation_v1_uniform16_v3.csv", index=False)
    (OUT_DIR / "ablation_v1_uniform16_v3.json").write_text(
        json.dumps({"summary": rows, "cv_folds": cv_rows, "spec_v3": spec_v3, "spec_u16": spec_u16}, indent=2),
        encoding="utf-8",
    )

    print("=== FORDA ABLATION: v1 vs uniform_16 vs v3 ===")
    print(df_out[["descriptor", "n_features", "best_C", "val_macro_f1", "test_macro_f1", "test_auc", "cv5_mean", "cv5_std"]].to_string(index=False))
    print("\nv3 learned bands:", spec_v3["bands"])


if __name__ == "__main__":
    main()

