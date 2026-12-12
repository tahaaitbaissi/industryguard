"""Round-4 runner: 5 seeds, 20-trial budget, v1/v2/v3, classical + deep + ROCKET.

Usage: python -m ig4.runner --dataset FordA --stage tune|final|all
Checkpointed: one row appended per tuning trial, one JSON per final seed.
"""
from __future__ import annotations
import argparse, json, subprocess, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import yaml

import ig_core as C
import ig_data as D
from ig4 import design, deep, classical, stats

ROOT = Path(__file__).resolve().parent.parent
PY312 = ROOT / ".venv312" / "Scripts" / "python.exe"
SEEDS = [42, 43, 44, 45, 46]
import os
N_TRIALS = int(os.environ.get("IG4_TRIALS", 20))
NN_TRIALS = int(os.environ.get("IG4_NN_TRIALS", 10))
DEEP_TRIALS = int(os.environ.get("IG4_DEEP_TRIALS", 20))
TUNE_EPOCHS = int(os.environ.get("IG4_TUNE_EPOCHS", 20))
FINAL_EPOCHS = int(os.environ.get("IG4_FINAL_EPOCHS", 40))
PATIENCE_TUNE = 6
PATIENCE_FINAL = 10

deep.register(C)

CLASS_COLS = ["model", "repr", "params", "val_f1", "val_auc", "train_s", "cfg_key"]
DEEP_COLS = ["model", "params", "val_f1", "val_auc", "train_s", "epochs", "cfg_key"]


def out_dir(ds):
    d = ROOT / "outputs" / ds / "round4"
    d.mkdir(parents=True, exist_ok=True)
    return d


def cfg_key(model, repr_name, params):
    return f"{model}|{repr_name}|" + json.dumps(params, sort_keys=True, default=str)


def load_cfg(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def get_data(name):
    if name == "FordA":
        d = D.load_forda()
    elif name == "CWRU":
        d = D.load_cwru("0.007")
    elif name == "Paderborn":
        from ig4 import paderborn
        d = paderborn.load_paderborn()
    else:
        raise ValueError(name)
    return d


def representations(d):
    """v1, v2 (FordA hand-made, via ig_core) and v3 (automatic, train only)."""
    Xtr, ytr, Xva, Xte = d["Xtr"], d["ytr"], d["Xva"], d["Xte"]
    out = {}
    out["v1"] = (design.features_v1(Xtr), design.features_v1(Xva), design.features_v1(Xte))
    v3 = design.design_v3(Xtr, ytr, n_bands=16)
    env = d["meta"]["dataset"].startswith("CWRU")
    out["v3"] = (design.features_v3(Xtr, v3, envelope=env),
                 design.features_v3(Xva, v3, envelope=env),
                 design.features_v3(Xte, v3, envelope=env))
    if d["meta"]["dataset"] == "FordA":
        out["v2"] = (C.extract_features_v2(Xtr), C.extract_features_v2(Xva),
                     C.extract_features_v2(Xte))
    out["_spec"] = v3
    return out


def append(path, row, cols):
    pd.DataFrame([row]).reindex(columns=cols).to_csv(
        path, mode="a", header=not path.exists(), index=False)


def read_done(path, col="cfg_key"):
    if not path.exists():
        return set(), []
    df = pd.read_csv(path)
    return set(df[col].dropna().astype(str)), df.to_dict("records")


def sample_grid(grid, n, seed):
    import itertools
    keys = list(grid)
    combos = [dict(zip(keys, v)) for v in itertools.product(*grid.values())]
    if n >= len(combos):
        return combos
    rng = np.random.RandomState(seed)
    return [combos[i] for i in rng.choice(len(combos), n, replace=False)]


def tune_classical(name, repr_name, F, d, o, n_classes, seed=42):
    path = o / f"tuning_{name}_{repr_name}.csv"
    done, rows = read_done(path)
    grid = classical.GRIDS[name]
    combos = sample_grid(grid, N_TRIALS, seed)
    Ftr, Fva, _ = F
    for i, params in enumerate(combos):
        key = cfg_key(name, repr_name, params)
        if key in done:
            continue
        t0 = time.perf_counter()
        clf = classical.build_classical(name, params, seed, n_classes)
        clf.fit(Ftr, d["ytr"])
        pv = clf.predict_proba(Fva)
        m = C.classification_metrics(d["yva"], pv, n_classes=n_classes)
        row = dict(model=name, repr=repr_name, params=json.dumps(params, default=str),
                   val_f1=m["f1_macro"], val_auc=m["roc_auc"],
                   train_s=time.perf_counter() - t0, cfg_key=key)
        append(path, row, CLASS_COLS)
        print(f"  [{name}/{repr_name}] {i+1}/{len(combos)} {params} F1 {m['f1_macro']:.4f}",
              flush=True)
    df = pd.read_csv(path)
    best = df.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]
    return json.loads(best["params"]), float(best["val_f1"])


DEEP_GRIDS = {
    "CNN1D": dict(kernel_size=[3, 5, 7, 9, 11, 15], dropout=[0.0, 0.3], lr=[1e-3, 3e-4]),
    "TCN": dict(n_levels=[5, 6, 7, 8, 9], kernel_size=[3, 5, 7], dropout=[0.1, 0.3]),
    "LSTM": dict(hidden=[32, 64, 128], layers=[1, 2], dropout=[0.0, 0.3],
                 lr=[1e-2, 3e-2]),
    "GRU": dict(hidden=[32, 64, 128], layers=[1, 2], dropout=[0.0, 0.3],
                lr=[1e-2, 3e-2]),
    "ResNet1D": dict(n_filters=[32, 64], n_blocks=[2, 3, 4], kernel_size=[3, 8],
                     dropout=[0.0, 0.3]),
    "Inception1D": dict(n_filters=[16, 32], n_modules=[2, 3], dropout=[0.0, 0.3]),
}
DOWNSAMPLE = {"LSTM": 5, "GRU": 5}
DEEP_FIXED = {
    "CNN1D": dict(n_filters=64, n_blocks=3),
    "TCN": dict(n_channels=16, pooling="last"),
    "LSTM": dict(hidden=32, layers=1), "GRU": dict(hidden=32, layers=1),
    "ResNet1D": {}, "Inception1D": {},
}


def tune_deep(name, d, o, n_classes, seed=42):
    path = o / f"tuning_{name}.csv"
    done, _ = read_done(path)
    combos = sample_grid(DEEP_GRIDS[name], NN_TRIALS if name in DOWNSAMPLE else DEEP_TRIALS, seed)
    head = 1 if n_classes == 2 else n_classes
    ytr = d["ytr"]
    cnt = np.bincount(ytr, minlength=n_classes).astype(float)
    cw = cnt.sum() / (n_classes * np.maximum(cnt, 1)) if n_classes > 2 else None
    pw = float(cw[1] / cw[0]) if (n_classes == 2 and cw is not None) else None
    for i, params in enumerate(combos):
        key = cfg_key(name, "raw", params)
        if key in done:
            continue
        full = {**DEEP_FIXED[name], **params}
        t0 = time.perf_counter()
        f = DOWNSAMPLE.get(name, 1)
        model, hist, info = C.train_nn(name, full, (d["Xtr"][:, ::f], ytr, d["Xva"][:, ::f], d["yva"]),
                                       seed=seed, max_epochs=TUNE_EPOCHS,
                                       patience=PATIENCE_TUNE, n_classes=head,
                                       class_weights=cw, pos_weight=pw)
        pv = C.predict_proba_nn(model, d["Xva"][:, ::f])
        m = C.classification_metrics(d["yva"], pv, n_classes=n_classes)
        row = dict(model=name, params=json.dumps(full, default=str),
                   val_f1=m["f1_macro"], val_auc=m["roc_auc"],
                   train_s=time.perf_counter() - t0, epochs=info["n_epochs_run"],
                   cfg_key=key)
        append(path, row, DEEP_COLS)
        print(f"  [{name}] {i+1}/{len(combos)} {params} F1 {m['f1_macro']:.4f} "
              f"({info['train_time_s']:.0f}s)", flush=True)
    df = pd.read_csv(path)
    best = df.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]
    return json.loads(best["params"]), float(best["val_f1"])


def run_rocket_tune(model, d, o):
    """Validation only: the test arrays are not even written to disk here."""
    if not PY312.exists():
        print("  .venv312 missing -> ROCKET skipped", flush=True)
        return None, None
    splits = o / "splits_tune.npz"
    np.savez_compressed(splits, Xtr=d["Xtr"], ytr=d["ytr"], Xva=d["Xva"], yva=d["yva"])
    configs = [dict(n_kernels=k) for k in (200, 500, 1000, 2000, 4000)]
    cj = o / f"rocket_cfg_{model}.json"
    cj.write_text(json.dumps(dict(model=model, configs=configs)))
    outp = o / f"rocket_tune_{model}.npz"
    r = subprocess.run([str(PY312), str(ROOT / "ig4" / "rocket_bridge.py"), "tune",
                        str(splits), str(cj), str(outp)],
                       capture_output=True, text=True)
    print(r.stdout[-600:], flush=True)
    if r.returncode != 0:
        print(r.stderr[-800:], flush=True)
        return None, None
    z = np.load(outp)
    best = int(np.argmax(z["val_f1"]))
    return dict(n_kernels=int(z["n_kernels"][best])), float(z["val_f1"][best])


def final_rocket(model, params, d, o, n_classes):
    """Test probabilities once per seed, after the configuration is frozen."""
    splits = o / "splits_final.npz"
    np.savez_compressed(splits, Xtr=d["Xtr"], ytr=d["ytr"], Xte=d["Xte"], yte=d["yte"])
    cj = o / f"rocket_final_{model}.json"
    cj.write_text(json.dumps(dict(model=model, n_kernels=params["n_kernels"], seeds=SEEDS)))
    outp = o / f"rocket_final_{model}.npz"
    r = subprocess.run([str(PY312), str(ROOT / "ig4" / "rocket_bridge.py"), "final",
                        str(splits), str(cj), str(outp)],
                       capture_output=True, text=True)
    print(r.stdout[-600:], flush=True)
    if r.returncode != 0:
        print(r.stderr[-800:], flush=True)
        return []
    z = np.load(outp)
    rows = []
    for i, s in enumerate(SEEDS):
        pte = z["test_probs"][i]
        m = C.classification_metrics(d["yte"], pte, n_classes=n_classes)
        rows.append(dict(model=model, seed=s, **m, train_s=np.nan))
        np.savez_compressed(o / f"probs_{model}_seed{s}.npz", prob=pte)
    return rows


def final_classical(name, repr_name, params, F, d, o, n_classes):
    rows = []
    Ftr, Fva, Fte = F
    for s in SEEDS:
        pfile = o / f"probs_{name}_{repr_name}_seed{s}.npz"
        if pfile.exists():
            z = np.load(pfile)
            pte = z["prob"]
            fit = float(z["train_s"]) if "train_s" in z.files else np.nan
            m = C.classification_metrics(d["yte"], pte, n_classes=n_classes)
            rows.append(dict(model=f"{name}[{repr_name}]", seed=s, **m, train_s=fit))
            continue
        clf = classical.build_classical(name, params, s, n_classes)
        t0 = time.perf_counter()
        clf.fit(Ftr, d["ytr"])
        fit = time.perf_counter() - t0
        pte = clf.predict_proba(Fte)
        pva = clf.predict_proba(Fva)
        m = C.classification_metrics(d["yte"], pte, n_classes=n_classes)
        rows.append(dict(model=f"{name}[{repr_name}]", seed=s, **m, train_s=fit))
        np.savez_compressed(pfile, prob=pte, val=pva, train_s=fit)
    return rows


def final_deep(name, params, d, o, n_classes):
    rows = []
    head = 1 if n_classes == 2 else n_classes
    cnt = np.bincount(d["ytr"], minlength=n_classes).astype(float)
    cw = cnt.sum() / (n_classes * np.maximum(cnt, 1)) if n_classes > 2 else None
    pw = float(cw[1] / cw[0]) if (n_classes == 2 and cw is not None) else None
    for s in SEEDS:
        pfile = o / f"probs_{name}_seed{s}.npz"
        if pfile.exists():
            z = np.load(pfile)
            pte = z["prob"]
            fit = float(z["train_s"]) if "train_s" in z.files else np.nan
            m = C.classification_metrics(d["yte"], pte, n_classes=n_classes)
            rows.append(dict(model=name, seed=s, **m, train_s=fit))
            print(f"  [{name}] seed {s} (cached): F1 {m['f1_macro']:.4f}", flush=True)
            continue
        f = DOWNSAMPLE.get(name, 1)
        model, hist, info = C.train_nn(name, params,
                                       (d["Xtr"][:, ::f], d["ytr"], d["Xva"][:, ::f], d["yva"]),
                                       seed=s, max_epochs=FINAL_EPOCHS,
                                       patience=PATIENCE_FINAL, n_classes=head,
                                       class_weights=cw, pos_weight=pw)
        pte = C.predict_proba_nn(model, d["Xte"][:, ::f])
        pva = C.predict_proba_nn(model, d["Xva"][:, ::f])
        m = C.classification_metrics(d["yte"], pte, n_classes=n_classes)
        rows.append(dict(model=name, seed=s, **m, train_s=info["train_time_s"],
                         epochs=info["n_epochs_run"], n_params=C.count_params(model)))
        np.savez_compressed(pfile, prob=pte, val=pva, train_s=info["train_time_s"])
        print(f"  [{name}] seed {s}: F1 {m['f1_macro']:.4f} ({info['train_time_s']:.1f}s)", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--stage", default="all", choices=["tune", "final", "all"])
    ap.add_argument("--models", default="", help="comma-separated subset")
    ap.add_argument("--reprs", default="v1,v3", help="feature sets for classical models")
    args = ap.parse_args()
    torch.set_num_threads(C.NTHREADS)
    d = get_data(args.dataset)
    o = out_dir(args.dataset)
    n_classes = d["meta"]["n_classes"]
    F = representations(d)
    spec = F.pop("_spec")
    (o / "feature_design.json").write_text(json.dumps(spec, indent=2))
    print(f"{args.dataset}: train {d['Xtr'].shape} val {d['Xva'].shape} "
          f"test {d['Xte'].shape} classes {n_classes}", flush=True)
    print("v3 spec:", spec, flush=True)

    want = set(x.strip() for x in args.models.split(",") if x.strip())
    reprs = [x.strip() for x in args.reprs.split(",") if x.strip()]
    cls_names = [n for n in classical.GRIDS if not want or n in want]
    deep_names = [n for n in DEEP_GRIDS if not want or n in want]
    rocket_names = [n for n in ("ROCKET", "MiniRocket") if not want or n in want]

    best = {}
    if (o / "best_configs.json").exists():
        try:
            best = json.loads((o / "best_configs.json").read_text(encoding="utf-8"))
        except Exception:
            best = {}
    if args.stage in ("tune", "all"):
        for name in cls_names:
            for r in reprs:
                best[f"{name}|{r}"] = tune_classical(name, r, F[r], d, o, n_classes)
        for name in deep_names:
            best[name] = tune_deep(name, d, o, n_classes)
        for m in rocket_names:
            p, f1 = run_rocket_tune(m, d, o)
            if p is not None:
                best[m] = (p, f1)
        (o / "best_configs.json").write_text(json.dumps(best, indent=2, default=str))

    if args.stage in ("final", "all"):
        for name in cls_names:
            for r in reprs:
                k = f"{name}|{r}"
                p = o / f"tuning_{name}_{r}.csv"
                if k not in best and p.exists():
                    df = pd.read_csv(p)
                    if len(df):
                        b = df.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]
                        best[k] = (json.loads(b["params"]), float(b["val_f1"]))
        for name in deep_names:
            p = o / f"tuning_{name}.csv"
            if name not in best and p.exists():
                df = pd.read_csv(p)
                if len(df):
                    b = df.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]
                    best[name] = (json.loads(b["params"]), float(b["val_f1"]))
        for m in rocket_names:
            p = o / f"rocket_tune_{m}.npz"
            if m not in best and p.exists():
                z = np.load(p)
                b = int(np.argmax(z["val_f1"]))
                best[m] = (dict(n_kernels=int(z["n_kernels"][b])), float(z["val_f1"][b]))
        (o / "best_configs.json").write_text(json.dumps(best, indent=2, default=str))
        rows = []
        for name in cls_names:
            for r in reprs:
                if f"{name}|{r}" in best:
                    params, _ = best[f"{name}|{r}"]
                    rows += final_classical(name, r, params, F[r], d, o, n_classes)
        for name in deep_names:
            if name in best:
                params, _ = best[name]
                rows += final_deep(name, params, d, o, n_classes)
        for m in rocket_names:
            if m in best:
                rows += final_rocket(m, best[m][0], d, o, n_classes)
        df = pd.DataFrame(rows)
        df.to_csv(o / "finals.csv", index=False)
        tab = df.groupby("model").agg(
            f1_mean=("f1_macro", "mean"), f1_sd=("f1_macro", "std"),
            auc_mean=("roc_auc", "mean"), train_s=("train_s", "mean")).reset_index()
        tab.to_csv(o / "final_table.csv", index=False)
        print(tab.round(4).to_string(index=False), flush=True)
    print("done", args.dataset, args.stage, flush=True)


if __name__ == "__main__":
    main()
