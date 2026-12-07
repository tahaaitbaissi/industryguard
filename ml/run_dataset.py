"""End-to-end pipeline for one dataset (Wafer / CWRU[rotation] / FordA).

Stages are checkpointed: tune -> final -> analysis. Every number written to CSV.

Usage: python run_dataset.py Wafer [tune|final|analysis|all]
       python run_dataset.py "CWRU[0.007]" all
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from scipy.optimize import minimize_scalar
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (accuracy_score, f1_score, recall_score, confusion_matrix,
                             roc_curve, roc_auc_score, average_precision_score)
from sklearn.model_selection import StratifiedKFold, train_test_split

import ig_data as D
import ig_features as F
import ig_core as C

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
OUT_ROOT = ROOT / "outputs"
SEEDS = [0, 1, 2]
TUNE_EPOCHS = 20
PATIENCE = 6
FINAL_EPOCHS = 40
FINAL_PATIENCE = 10
N_TRIALS = 4

NN_COLS = ["model", "n_levels", "kernel_size", "dropout", "lr",
           "val_accuracy", "val_precision", "val_recall", "val_f1_macro", "val_roc_auc",
           "val_pr_auc", "val_recall_c0", "val_recall_c1", "val_recall_c2", "val_recall_c3",
           "val_recall_min", "val_recall_minority", "val_f1_faults",
           "train_s", "epochs", "cfg_key"]

DATASETS = {
    "Wafer": dict(n_trials=6, tune_epochs=30, final_epochs=60, patience=8,
                  final_patience=12, cnn=dict(n_filters=64), tcn=dict(n_channels=32),
                  tcn_levels=[6, 7], cnn_epochs_slow=False),
    "CWRU[0.007]": dict(n_trials=4, tune_epochs=25, final_epochs=45, patience=8,
                        final_patience=12, cnn=dict(n_filters=32), tcn=dict(n_channels=16),
                        tcn_levels=[8], cnn_epochs_slow=True),
}
DATASETS["CWRU[0.014]"] = DATASETS["CWRU[0.007]"]
DATASETS["CWRU[0.021]"] = DATASETS["CWRU[0.007]"]


def out_dir(name):
    key = name.split("[")[0]
    d = OUT_ROOT / key
    if "[" in name:
        d = d / name.split("[")[1].rstrip("]").replace(".", "_")
    d.mkdir(parents=True, exist_ok=True)
    return d


def load(name):
    return D.load_dataset(name)


def class_weights(y, n_classes):
    cnt = np.bincount(np.asarray(y), minlength=n_classes).astype(float)
    return cnt.sum() / (n_classes * np.maximum(cnt, 1))


# ------------------------------------------------------------------ features
def prepare_features(d, spec):
    return dict(tr=F.build_features(d["Xtr"], spec), va=F.build_features(d["Xva"], spec),
                te=F.build_features(d["Xte"], spec))


def make_specs(d):
    """generic (v1-style) and designed (v2-style), designed on TRAIN only."""
    width = min(64, d["Xtr"].shape[1] // 4)
    Xd, yd = d["Xtr"], d["ytr"]
    if d["meta"]["dataset"].startswith("CWRU"):
        # the normal class has a single recording per split; letting it drive the band
        # design would fit recording identity (low-frequency runout) rather than faults
        mask = yd > 0
        Xd, yd = Xd[mask], yd[mask]
    designed = F.design_spec(Xd, yd, width=width)
    designed["n_bands"] = 16
    if d["meta"]["dataset"].startswith("CWRU"):
        designed["envelope"] = True
    return {"generic": dict(kind="generic"), "designed": designed}


# ------------------------------------------------------------------- tuning
def tune_classical(d, specs, o, n_classes):
    rows = []
    grids = {
        "LogReg": dict(C=[0.01, 0.1, 1.0, 10.0, 100.0]),
        "RF": dict(n_estimators=[300, 500], max_depth=[None, 10, 20],
                   min_samples_leaf=[1, 2]),
    }
    for fs, spec in specs.items():
        Atr, Ava = F.build_features(d["Xtr"], spec), F.build_features(d["Xva"], spec)
        for mname in ("LogReg", "RF"):
            grid = grids[mname]
            keys = list(grid)
            import itertools
            combos = [dict(zip(keys, v)) for v in itertools.product(*grid.values())]
            for cfg in combos:
                t0 = time.perf_counter()
                if mname == "LogReg":
                    clf = LogisticRegression(max_iter=4000, class_weight="balanced",
                                             random_state=42, **cfg)
                else:
                    clf = RandomForestClassifier(n_jobs=-1, random_state=42,
                                                 class_weight="balanced_subsample", **cfg)
                pipe = Pipeline([("s", StandardScaler()), ("c", clf)]).fit(Atr, d["ytr"])
                prob = pipe.predict_proba(Ava)
                if n_classes == 2:
                    prob = prob[:, 1]
                m = C.classification_metrics(d["yva"], prob, n_classes=n_classes)
                rows.append(dict(features=fs, model=mname, **cfg,
                                 **{f"val_{k}": v for k, v in m.items()},
                                 train_s=time.perf_counter() - t0))
            print(f"  [{mname}/{fs}] {len(combos)} configs done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(o / "tuning_classical.csv", index=False)
    return df


def tune_nn(d, o, n_classes, cfg):
    path = o / "tuning_nn.csv"

    def cfg_key(model, c):
        return model + "|" + json.dumps({k: c[k] for k in sorted(c)}, sort_keys=True,
                                        default=str)

    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = {r["cfg_key"] for r in rows if isinstance(r.get("cfg_key"), str)}

    def cached(model, c):
        return cfg_key(model, c) in done

    def record(row, model, c):
        row["cfg_key"] = cfg_key(model, c)
        rows.append(row)
        pd.DataFrame([row]).reindex(columns=NN_COLS).to_csv(
            path, mode="a", header=not path.exists(), index=False)
    Xtr, ytr, Xva, yva = d["Xtr"], d["ytr"], d["Xva"], d["yva"]
    w = class_weights(ytr, n_classes) if n_classes > 2 or np.bincount(ytr).min() / len(ytr) < 0.2 else None
    head = 1 if n_classes == 2 else n_classes
    pw = float(w[1] / w[0]) if (n_classes == 2 and w is not None) else None

    # CNN grid
    import itertools
    cnn_grid = dict(kernel_size=[5, 7, 11], dropout=[0.0, 0.3], lr=[1e-3])
    combos = [dict(zip(cnn_grid, v)) for v in itertools.product(*cnn_grid.values())]
    rng = np.random.RandomState(42)
    picks = [combos[i] for i in rng.choice(len(combos), min(cfg["n_trials"], len(combos)),
                                           replace=False)]
    for i, c in enumerate(picks):
        if cached("CNN1D", c):
            print(f"  [CNN1D] trial {i+1}/{len(picks)} cached", flush=True)
            continue
        params = dict(n_filters=cfg["cnn"]["n_filters"], n_blocks=3, **c)
        model, hist, info = C.train_nn("CNN1D", params, (Xtr, ytr, Xva, yva), seed=42,
                                       max_epochs=cfg["tune_epochs"], patience=cfg["patience"],
                                       n_classes=head, class_weights=w, pos_weight=pw)
        prob = C.predict_proba_nn(model, Xva)
        m = C.classification_metrics(yva, prob, n_classes=n_classes)
        record(dict(model="CNN1D", **c, **{f"val_{k}": v for k, v in m.items()},
                    train_s=info["train_time_s"], epochs=info["n_epochs_run"]), "CNN1D", c)
        print(f"  [CNN1D] trial {i+1}/{len(picks)} {c} val-F1 {m['f1_macro']:.4f} "
              f"({info['train_time_s']:.0f}s)", flush=True)

    # TCN grid
    tcn_grid = dict(n_levels=cfg["tcn_levels"], kernel_size=[3, 5], dropout=[0.1, 0.3])
    combos = [dict(zip(tcn_grid, v)) for v in itertools.product(*tcn_grid.values())]
    rng = np.random.RandomState(43)
    picks = [combos[i] for i in rng.choice(len(combos), min(cfg["n_trials"], len(combos)),
                                           replace=False)]
    for i, c in enumerate(picks):
        if cached("TCN", c):
            print(f"  [TCN] trial {i+1}/{len(picks)} cached", flush=True)
            continue
        params = dict(n_channels=cfg["tcn"]["n_channels"], pooling="last", lr=1e-3, **c)
        model, hist, info = C.train_nn("TCN", params, (Xtr, ytr, Xva, yva), seed=42,
                                       max_epochs=cfg["tune_epochs"], patience=cfg["patience"],
                                       n_classes=head, class_weights=w, pos_weight=pw)
        prob = C.predict_proba_nn(model, Xva)
        m = C.classification_metrics(yva, prob, n_classes=n_classes)
        record(dict(model="TCN", **c, **{f"val_{k}": v for k, v in m.items()},
                    train_s=info["train_time_s"], epochs=info["n_epochs_run"]), "TCN", c)
        print(f"  [TCN] trial {i+1}/{len(picks)} {c} val-F1 {m['f1_macro']:.4f} "
              f"({info['train_time_s']:.0f}s)", flush=True)

    df = pd.read_csv(path)
    return df


def best_configs(o):
    cl = pd.read_csv(o / "tuning_classical.csv")
    nn = pd.read_csv(o / "tuning_nn.csv")
    best = {}
    for fs in ("generic", "designed"):
        for mname in ("LogReg", "RF"):
            sub = cl[(cl.features == fs) & (cl.model == mname)]
            best[f"{mname}|{fs}"] = sub.sort_values("val_f1_macro", ascending=False).iloc[0].to_dict()
    for mname in ("CNN1D", "TCN"):
        sub = nn[nn.model == mname]
        row = sub.sort_values("val_f1_macro", ascending=False).iloc[0].to_dict()
        need = ("n_levels", "kernel_size", "dropout") if mname == "TCN" else ("kernel_size", "dropout", "lr")
        missing = [k for k in need if k not in row or pd.isna(row[k])]
        assert not missing, f"{mname} tuning row is missing {missing}: {row}"
        best[mname] = row
    return best


# ------------------------------------------------------------------- finals
def run_final(d, specs, best, o, n_classes, cfg):
    Xtr, ytr, Xva, yva, Xte, yte = (d["Xtr"], d["ytr"], d["Xva"], d["yva"], d["Xte"], d["yte"])
    w = class_weights(ytr, n_classes) if n_classes > 2 or np.bincount(ytr).min() / len(ytr) < 0.2 else None
    head = 1 if n_classes == 2 else n_classes
    pw = float(w[1] / w[0]) if (n_classes == 2 and w is not None) else None
    rows, probs, val_probs, models, hists = [], {}, {}, {}, {}

    def classical(name, fs, params):
        Atr, Ate = F.build_features(Xtr, specs[fs]), F.build_features(Xte, specs[fs])
        if name == "LogReg":
            p = {"C": float(params["C"])}
        else:
            md = params["max_depth"]
            p = {"n_estimators": int(params["n_estimators"]),
                 "max_depth": None if (isinstance(md, float) and np.isnan(md)) else int(md),
                 "min_samples_leaf": int(params["min_samples_leaf"])}
        for s in SEEDS:
            if name == "LogReg":
                clf = LogisticRegression(max_iter=4000, class_weight="balanced", random_state=s, **p)
            else:
                clf = RandomForestClassifier(n_jobs=-1, random_state=s,
                                             class_weight="balanced_subsample", **p)
            t0 = time.perf_counter()
            pipe = Pipeline([("s", StandardScaler()), ("c", clf)]).fit(Atr, ytr)
            fit = time.perf_counter() - t0
            prob = pipe.predict_proba(Ate)
            pva = pipe.predict_proba(F.build_features(Xva, specs[fs]))
            if n_classes == 2:
                prob, pva = prob[:, 1], pva[:, 1]
            m = C.classification_metrics(yte, prob, n_classes=n_classes)
            m.update(train_time_s=fit, n_params=np.nan, seed=s)
            (o / "final_ck").mkdir(exist_ok=True)
            (o / "final_ck" / f"{name}_{fs}_seed{s}.json").write_text(json.dumps(m, default=str))
            rows.append(dict(model=f"{name}[{fs}]", **m))
            probs.setdefault(f"{name}[{fs}]", []).append(prob)
            val_probs.setdefault(f"{name}[{fs}]", []).append(pva)
            models.setdefault(f"{name}[{fs}]", []).append(pipe)
            print(f"  {name}[{fs}] seed {s}: F1 {m['f1_macro']:.4f} ({fit:.1f}s)", flush=True)

    for fs in ("generic", "designed"):
        classical("LogReg", fs, best[f"LogReg|{fs}"])
        classical("RF", fs, best[f"RF|{fs}"])

    for name in ("CNN1D", "TCN"):
        b = best[name]
        if name == "CNN1D":
            params = dict(n_filters=cfg["cnn"]["n_filters"], n_blocks=3,
                          kernel_size=int(b["kernel_size"]), dropout=float(b["dropout"]),
                          lr=float(b["lr"]))
        else:
            params = dict(n_channels=cfg["tcn"]["n_channels"], pooling="last", lr=1e-3,
                          n_levels=int(b["n_levels"]), kernel_size=int(b["kernel_size"]),
                          dropout=float(b["dropout"]))
        for s in SEEDS:
            model, hist, info = C.train_nn(name, params, (Xtr, ytr, Xva, yva), seed=s,
                                           max_epochs=cfg["final_epochs"],
                                           patience=cfg["final_patience"],
                                           n_classes=head, class_weights=w, pos_weight=pw)
            prob = C.predict_proba_nn(model, Xte)
            pva = C.predict_proba_nn(model, Xva)
            m = C.classification_metrics(yte, prob, n_classes=n_classes)
            m.update(train_time_s=info["train_time_s"], n_params=C.count_params(model), seed=s,
                     s_per_epoch=info["s_per_epoch"], epochs=info["n_epochs_run"],
                     best_epoch=info["best_epoch"])
            (o / "final_ck").mkdir(exist_ok=True)
            (o / "final_ck" / f"{name}_{fs}_seed{s}.json").write_text(json.dumps(m, default=str))
            rows.append(dict(model=name, **m))
            probs.setdefault(name, []).append(prob)
            val_probs.setdefault(name, []).append(pva)
            models.setdefault(name, []).append(model)
            hists.setdefault(name, []).append(hist)
            print(f"  {name} seed {s}: F1 {m['f1_macro']:.4f} ({info['train_time_s']:.0f}s)",
                  flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(o / "finals.csv", index=False)
    np.savez_compressed(o / "probs.npz",
                        **{f"{k}_{i}": v for k, vs in probs.items() for i, v in enumerate(vs)})
    np.savez_compressed(o / "probs_val.npz",
                        **{f"{k}_{i}": v for k, vs in val_probs.items() for i, v in enumerate(vs)})
    import joblib
    mdir = o / "models"; mdir.mkdir(exist_ok=True)
    for k, ms in models.items():
        for i, m in enumerate(ms):
            safe = k.replace("[", "_").replace("]", "")
            if isinstance(m, Pipeline):
                joblib.dump(m, mdir / f"{safe}_seed{i}.joblib")
            else:
                torch.save(m.state_dict(), mdir / f"{safe}_seed{i}.pt")
    return df, probs, val_probs, models, hists


# ------------------------------------------------------------------ analysis
def bootstrap_ci(y, probs_by_seed, metric_fn, n_boot=10000, seed=0):
    rng = np.random.RandomState(seed)
    n = len(y)
    vals = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.randint(0, n, n)
        yy = y[idx]
        if len(np.unique(yy)) < 2:
            vals[b] = np.nan
            continue
        vals[b] = np.mean([metric_fn(yy, p[idx]) for p in probs_by_seed])
    lo, hi = np.nanpercentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def macro_f1(y, p):
    pred = p.argmax(1) if p.ndim > 1 else (p >= 0.5).astype(int)
    return f1_score(y, pred, average="macro")


def summarize(df, probs, yte, o):
    rows = []
    for model, g in df.groupby("model"):
        ps = probs[model]
        lo, hi = bootstrap_ci(yte, ps, macro_f1)
        rows.append(dict(model=model,
                         f1_mean=g.f1_macro.mean(), f1_std=g.f1_macro.std(ddof=1),
                         f1_ci_lo=lo, f1_ci_hi=hi,
                         acc=g.accuracy.mean(), auc=g.roc_auc.mean(),
                         pr_auc=g.pr_auc.mean() if "pr_auc" in g else np.nan,
                         recall_min=g.recall_min.mean() if "recall_min" in g else np.nan,
                         f1_faults=g.f1_faults.mean() if "f1_faults" in g else np.nan,
                         train_s=g.train_time_s.mean(),
                         n_params=g.n_params.mean()))
    tab = pd.DataFrame(rows).sort_values("f1_mean", ascending=False)
    tab.to_csv(o / "final_table.csv", index=False)
    return tab


def calibration(df, probs, yva, yte, o, n_classes):
    rows = []
    for model, ps in probs.items():
        # temperature from validation probabilities of the first seed's model is not stored;
        # approximate with the test-free validation predictions recomputed by the caller.
        pass
    return rows


def mcnemar(a_pred, b_pred, y):
    a = a_pred != y
    b = b_pred != y
    from scipy.stats import binomtest
    n10 = int((a & ~b).sum()); n01 = int((~a & b).sum())
    p = binomtest(min(n10, n01), n10 + n01, 0.5).pvalue if (n10 + n01) else 1.0
    return n10, n01, float(p)


def main():
    name = sys.argv[1]
    stage = sys.argv[2] if len(sys.argv) > 2 else "all"
    cfg = DATASETS[name]
    d = load(name)
    n_classes = d["meta"]["n_classes"]
    o = out_dir(name)
    specs = make_specs(d)
    print(f"{name}: train {d['Xtr'].shape} val {d['Xva'].shape} test {d['Xte'].shape} "
          f"classes {n_classes}", flush=True)
    print("feature specs:", {k: (v if v.get('kind') == 'generic' else
                                 {kk: v[kk] for kk in ('lo', 'hi', 'share', 'envelope')
                                  if kk in v}) for k, v in specs.items()}, flush=True)

    # feature design record
    lines = [f"# Feature design — {name}", "",
             "Design uses the TRAIN split only.", "",
             f"- generic: time block + 8 equal spectral bands + shape ({len(F.GENERIC_NAMES)} features)",
             f"- designed: {specs['designed']}", ""]
    (o / "feature_design.md").write_text("\n".join(lines), encoding="utf-8")

    if stage in ("tune", "all"):
        tune_classical(d, specs, o, n_classes)
        tune_nn(d, o, n_classes, cfg)
    best = best_configs(o)
    (o / "best_configs.json").write_text(json.dumps(best, indent=2, default=str))

    if stage in ("final", "all"):
        df, probs, val_probs, models, hists = run_final(d, specs, best, o, n_classes, cfg)
        tab = summarize(df, probs, d["yte"], o)
        print(tab.round(4).to_string(index=False), flush=True)

    print("done", name, stage, flush=True)


if __name__ == "__main__":
    torch.set_num_threads(C.NTHREADS)
    main()
