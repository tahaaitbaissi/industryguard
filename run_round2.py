"""Round-2 experiments: corrected features (v2) + extended grids + finals + ablation.

Stages (checkpointed, resumable):
  python run_round2.py classical   # tune v1/v2 classical on extended grid, finals 3 seeds
  python run_round2.py nets        # extended CNN/TCN search, finals only if config changes
  python run_round2.py ablation    # sequence-length ablation (validation only)
"""
import sys, json, time, itertools
from pathlib import Path
import numpy as np
import pandas as pd
import torch

import ig_core as C

OUT2 = C.OUT2
TUNE_EPOCHS, PATIENCE = 40, 12
FINAL_EPOCHS = 100
SEEDS = [0, 1, 2]
# Pre-declared replacement rule: a new config replaces the round-1 one only if it
# improves validation macro-F1 by >= 0.003 (about 2 series out of 721).
REPLACE_MARGIN = 0.003

# 6 trials per network = same budget as round 1, but covering the extended boundary.
CNN_TRIALS = [
    dict(kernel_size=7,  dropout=0.0, lr=1e-3),   # round-1 best
    dict(kernel_size=9,  dropout=0.0, lr=1e-3),   # new kernel
    dict(kernel_size=11, dropout=0.0, lr=1e-3),   # new kernel
    dict(kernel_size=9,  dropout=0.3, lr=1e-3),
    dict(kernel_size=11, dropout=0.3, lr=3e-4),
    dict(kernel_size=3,  dropout=0.3, lr=1e-3),
]
TCN_TRIALS = [
    dict(n_levels=7, kernel_size=3, dropout=0.3),  # round-1 best
    dict(n_levels=8, kernel_size=3, dropout=0.3),  # new depth (R=1021)
    dict(n_levels=8, kernel_size=5, dropout=0.3),  # new depth
    dict(n_levels=8, kernel_size=3, dropout=0.5),  # new depth + new dropout
    dict(n_levels=7, kernel_size=3, dropout=0.5),  # new dropout
    dict(n_levels=6, kernel_size=3, dropout=0.3),
]

(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()
F = {fs: (C.FEATURE_FN[fs](Xtr), C.FEATURE_FN[fs](Xva), C.FEATURE_FN[fs](Xte))
     for fs in ("v1", "v2")}
print("features:", {k: v[0].shape for k, v in F.items()}, flush=True)


def append_row(path: Path, row: dict):
    df = pd.DataFrame([row])
    df.to_csv(path, mode="a", header=not path.exists(), index=False)


def read_rows(path: Path) -> pd.DataFrame:
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def cfg_from_row(name: str, row: pd.Series) -> dict:
    cfg = {}
    for k in C.GRIDS_V2[name]:
        v = row[k]
        if pd.isna(v):
            cfg[k] = None
        elif k in ("n_estimators", "n_levels", "kernel_size", "min_samples_leaf"):
            cfg[k] = int(v)
        elif k in ("C", "dropout", "lr"):
            cfg[k] = float(v)
        elif k == "max_depth":
            cfg[k] = int(v)
        else:
            cfg[k] = v
    return {**C.FIXED[name], **cfg}


# --------------------------------------------------------------- classical tune
def tune_classical():
    for name in ("LogReg", "RandomForest"):
        for fs in ("v1", "v2"):
            path = OUT2 / f"tuning_{name}_{fs}.csv"
            done = read_rows(path)
            done_keys = set()
            if len(done):
                for _, r in done.iterrows():
                    done_keys.add(tuple(str(r[k]) for k in C.GRIDS_V2[name]))
            combos = [dict(zip(C.GRIDS_V2[name], v))
                      for v in itertools.product(*C.GRIDS_V2[name].values())]
            print(f"\n[{name}/{fs}] {len(combos)} combos, {len(done)} cached", flush=True)
            for i, cfg in enumerate(combos):
                key = tuple(str(cfg[k]) for k in C.GRIDS_V2[name])
                if key in done_keys:
                    continue
                t0 = time.perf_counter()
                pipe = C.make_sklearn(name, cfg, C.SEED).fit(F[fs][0], ytr)
                fit_s = time.perf_counter() - t0
                m = C.classification_metrics(yva, pipe.predict_proba(F[fs][1])[:, 1])
                row = {**cfg, **{f"val_{k}": v for k, v in m.items()},
                       "train_time_s": fit_s}
                append_row(path, row)
                print(f"  [{name}/{fs}] {i+1}/{len(combos)} {cfg} -> "
                      f"F1 {m['f1_macro']:.4f} ({fit_s:.2f}s)", flush=True)
            df = read_rows(path).sort_values(["val_f1_macro", "val_roc_auc"],
                                             ascending=False).reset_index(drop=True)
            best = cfg_from_row(name, df.loc[0])
            print(f"[{name}/{fs}] BEST {best} val-F1 {df.loc[0,'val_f1_macro']:.4f}", flush=True)
            (OUT2 / f"best_{name}_{fs}.json").write_text(json.dumps(best, indent=2))


# ------------------------------------------------------------------- classical finals
def final_classical():
    meta = json.loads((OUT2 / "meta_classical.json").read_text()) \
        if (OUT2 / "meta_classical.json").exists() else {}
    for name in ("LogReg", "RandomForest"):
        for fs in ("v1", "v2"):
            best = json.loads((OUT2 / f"best_{name}_{fs}.json").read_text())
            meta[f"{name}_{fs}"] = dict(features=fs, params=best)
            Ftr, Fva, Fte = F[fs]
            for s in SEEDS:
                ck = OUT2 / f"final_{name}_{fs}_seed{s}.json"
                if ck.exists():
                    print(f"[{name}/{fs}] seed {s} cached", flush=True)
                    continue
                pipe = C.make_sklearn(name, best, seed=s)
                t0 = time.perf_counter()
                pipe.fit(Ftr, ytr)
                train_time = time.perf_counter() - t0
                pva = pipe.predict_proba(Fva)[:, 1]
                pte = pipe.predict_proba(Fte)[:, 1]
                m = C.classification_metrics(yte, pte)
                predict = lambda X, p=pipe, f=fs: p.predict_proba(C.FEATURE_FN[f](X))[:, 1]
                m.update(C.measure_inference(predict, Xte[:512]))
                m.update(train_time_s=train_time, n_params=None, seed=s,
                         s_per_epoch=None, n_epochs_run=None, best_epoch=None)
                ck.write_text(json.dumps(m, indent=2))
                np.save(OUT2 / f"probs_test_{name}_{fs}_seed{s}.npy", pte)
                np.save(OUT2 / f"probs_val_{name}_{fs}_seed{s}.npy", pva)
                import joblib
                joblib.dump(pipe, OUT2 / f"model_{name}_{fs}_seed{s}.joblib")
                print(f"[{name}/{fs}] seed {s}: F1 {m['f1_macro']:.4f} AUC {m['roc_auc']:.4f} "
                      f"({train_time:.2f}s)", flush=True)
    (OUT2 / "meta_classical.json").write_text(json.dumps(meta, indent=2))


# ------------------------------------------------------------------------- nets
def tune_nets():
    trials = {"CNN1D": CNN_TRIALS, "TCN": TCN_TRIALS}
    for name, tlist in trials.items():
        path = OUT2 / f"tuning_{name}_ext.csv"
        done = read_rows(path)
        done_keys = set()
        if len(done):
            for _, r in done.iterrows():
                done_keys.add((int(r["n_levels"]) if "n_levels" in r else -1,
                               int(r["kernel_size"]), float(r["dropout"])))
        print(f"\n[{name}] {len(tlist)} trials, {len(done)} cached", flush=True)
        for i, cfg in enumerate(tlist):
            key = (int(cfg.get("n_levels", -1)), int(cfg["kernel_size"]), float(cfg["dropout"]))
            if key in done_keys:
                print(f"  [{name}] trial {i+1} cached", flush=True)
                continue
            params = {**C.FIXED[name], **cfg}
            model, hist, info = C.train_nn(name, params, (Xtr, ytr, Xva, yva),
                                           seed=C.SEED, max_epochs=TUNE_EPOCHS,
                                           patience=PATIENCE)
            m = C.classification_metrics(yva, C.predict_proba_nn(model, Xva))
            row = {**cfg, **{f"val_{k}": v for k, v in m.items()},
                   "val_loss": min(hist["val_loss"]), **info}
            append_row(path, row)
            print(f"  [{name}] trial {i+1}/{len(tlist)} {cfg} -> F1 {m['f1_macro']:.4f} "
                  f"({info['train_time_s']:.0f}s, {info['n_epochs_run']} ep)", flush=True)
        df = read_rows(path).sort_values(["val_f1_macro", "val_roc_auc"],
                                         ascending=False).reset_index(drop=True)
        best = cfg_from_row(name, df.loc[0])
        v1_f1 = float(pd.read_csv(C.OUT / f"tuning_{name}.csv")["val_f1_macro"].max())
        new_f1 = float(df.loc[0, "val_f1_macro"])
        keep = (new_f1 - v1_f1) < REPLACE_MARGIN
        decision = dict(model=name, v1_best=C.BEST_V1[name], v1_val_f1=v1_f1,
                        ext_best=best, ext_val_f1=new_f1,
                        delta=new_f1 - v1_f1, keep_round1_config=bool(keep),
                        margin=REPLACE_MARGIN)
        (OUT2 / f"grid_decision_{name}.json").write_text(json.dumps(decision, indent=2))
        print(f"[{name}] decision: {json.dumps(decision, indent=2)}", flush=True)


def final_nets():
    for name in ("CNN1D", "TCN"):
        dec = json.loads((OUT2 / f"grid_decision_{name}.json").read_text())
        params = C.BEST_V1[name] if dec["keep_round1_config"] else dec["ext_best"]
        (OUT2 / f"best_{name}_ext.json").write_text(json.dumps(params, indent=2))
        if dec["keep_round1_config"] and all(
                (OUT / f"final_{name}_seed{s}.json").exists() for s in SEEDS):
            print(f"[{name}] extended search kept the round-1 configuration -> reusing the "
                  f"round-1 3-seed finals (same config, same seeds, same split)", flush=True)
            for s in SEEDS:
                src = json.loads((OUT / f"final_{name}_seed{s}.json").read_text())
                (OUT2 / f"final_{name}_ext_seed{s}.json").write_text(json.dumps(src, indent=2))
                for tag in ("probs_test", "probs_val"):
                    s_path = OUT / f"{tag.replace('probs_test', 'probs')}_{name}_seed{s}.npy"
                    d_path = OUT2 / f"{tag}_{name}_ext_seed{s}.npy"
                    if s_path.exists() and not d_path.exists():
                        np.save(d_path, np.load(s_path))
                ms = OUT / f"model_{name}_seed{s}.pt"
                md = OUT2 / f"model_{name}_ext_seed{s}.pt"
                if ms.exists() and not md.exists():
                    import shutil
                    shutil.copy(ms, md)
            continue
        print(f"[{name}] finals with {params}", flush=True)
        for s in SEEDS:
            ck = OUT2 / f"final_{name}_ext_seed{s}.json"
            if ck.exists():
                print(f"[{name}] seed {s} cached", flush=True)
                continue
            model, hist, info = C.train_nn(name, params, (Xtr, ytr, Xva, yva), seed=s,
                                           max_epochs=FINAL_EPOCHS, patience=PATIENCE)
            pva = C.predict_proba_nn(model, Xva)
            pte = C.predict_proba_nn(model, Xte)
            m = C.classification_metrics(yte, pte)
            predict = lambda X, mo=model: C.predict_proba_nn(mo, X)
            m.update(C.measure_inference(predict, Xte[:512]))
            m.update(train_time_s=info["train_time_s"], n_params=C.count_params(model),
                     seed=s, s_per_epoch=info["s_per_epoch"],
                     n_epochs_run=info["n_epochs_run"], best_epoch=info["best_epoch"])
            ck.write_text(json.dumps(m, indent=2))
            np.save(OUT2 / f"probs_test_{name}_ext_seed{s}.npy", pte)
            np.save(OUT2 / f"probs_val_{name}_ext_seed{s}.npy", pva)
            torch.save(model.state_dict(), OUT2 / f"model_{name}_ext_seed{s}.pt")
            print(f"[{name}] seed {s}: F1 {m['f1_macro']:.4f} AUC {m['roc_auc']:.4f} "
                  f"({info['train_time_s']:.0f}s, {info['n_epochs_run']} ep)", flush=True)


# ---------------------------------------------------------------------- ablation
def ablation():
    """Sequence length: full 500, down-sampled x2 (250), truncated first 250.
    Validation only, 1 seed, selected configs, tuning budget."""
    path = OUT2 / "ablation_seqlen.csv"
    for name in ("CNN1D", "TCN"):
        bp = OUT2 / f"best_{name}_ext.json"
        params = json.loads(bp.read_text()) if bp.exists() else C.BEST_V1[name]
        for cond, fn in (("full500", lambda X: X),
                         ("downsample250", lambda X: X[:, ::2]),
                         ("truncate250", lambda X: X[:, :250])):
            key = f"{name}|{cond}"
            done = read_rows(path)
            if len(done) and ((done["model"] == name) & (done["condition"] == cond)).any():
                print(f"[ablation] {key} cached", flush=True)
                continue
            Xa, Xb = fn(Xtr), fn(Xva)
            model, hist, info = C.train_nn(name, params, (Xa, ytr, Xb, yva), seed=C.SEED,
                                           max_epochs=TUNE_EPOCHS, patience=PATIENCE)
            m = C.classification_metrics(yva, C.predict_proba_nn(model, Xb))
            row = dict(model=name, condition=cond, seq_len=Xa.shape[1],
                       receptive_field=C.tcn_receptive_field(params["kernel_size"],
                                                             params["n_levels"])
                       if name == "TCN" else None,
                       **{f"val_{k}": v for k, v in m.items()},
                       train_time_s=info["train_time_s"], n_epochs_run=info["n_epochs_run"],
                       best_epoch=info["best_epoch"])
            append_row(path, row)
            print(f"[ablation] {key}: val F1 {m['f1_macro']:.4f} "
                  f"({info['train_time_s']:.0f}s, {info['n_epochs_run']} ep)", flush=True)


if __name__ == "__main__":
    torch.set_num_threads(C.NTHREADS)
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.perf_counter()
    if stage in ("classical", "all"):
        tune_classical(); final_classical()
    if stage in ("nets", "all"):
        tune_nets(); final_nets()
    if stage in ("ablation", "all"):
        ablation()
    print(f"\nstage {stage} done in {(time.perf_counter()-t0)/60:.1f} min", flush=True)
