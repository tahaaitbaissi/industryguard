"""Step 3 — Professor's Sections 1.2 & 2.2:
1) CWRU: all 3 fault-size rotations (0.007, 0.014, 0.021) with DISJOINT validation
   (train=1 fault size, val=1 fault size, test=1 fault size; disjoint Normal 97/98/100).
   Evaluates LogReg[v1], LogReg[v3], CNN1D (CUDA), MiniRocket, TCN (mean vs last diagnostic).
   Saves per-class scores, confusion matrices, and recording-tagged predictions for Step 4.
2) Paderborn: 4 balanced bearing-wise rotations (disjoint bearings in train/val/test)
   with LogReg[v3], CNN1D (CUDA), MiniRocket, TCN (mean), PLUS two separate preprocessing
   ablations: (a) anti-aliasing decimation, (b) pre-normalization log-RMS feature.
"""
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import scipy.signal as sig
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, accuracy_score, roc_auc_score, confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from aeon.classification.convolution_based import MiniRocketClassifier

from ig_data import _load_cwru_recordings, _cwru_windows, CWRU_CLASSES, CWRU_SIZES
from ig_core import CNN1D, TCN
from ig4.design import design_v3, features_v3, features_v1
from ig4.paderborn import RAW, CLASSES as PB_CLASSES, WIN as PB_WIN, CAP as PB_CAP, DOWNSAMPLE as PB_DS, COND_RE, _class_of, _read_vibration

ROOT = Path(__file__).resolve().parent
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
SEEDS = [42, 43, 44, 45, 46]


def set_seed(s):
    np.random.seed(s)
    torch.manual_seed(s)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(s)


# ===================================================================== NN Train/Eval (CUDA)
def train_nn_mc(make_model_fn, Xtr, ytr, Xva, yva, Xte, seed=42, lr=1e-3, max_epochs=40, patience=10, batch_size=64):
    set_seed(seed)
    model = make_model_fn().to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5, patience=3)
    crit = nn.CrossEntropyLoss()
    ds = TensorDataset(torch.from_numpy(Xtr[:, None, :]).float(), torch.from_numpy(ytr).long())
    dl = DataLoader(ds, batch_size=batch_size, shuffle=True)
    xva_t = torch.from_numpy(Xva[:, None, :]).float().to(DEVICE)
    yva_t = torch.from_numpy(yva).long().to(DEVICE)

    best_loss, best_state, wait = float("inf"), None, 0
    for ep in range(max_epochs):
        model.train()
        for xb, yb in dl:
            xb, yb = xb.to(DEVICE), yb.to(DEVICE)
            opt.zero_grad()
            loss = crit(model(xb), yb)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        model.eval()
        with torch.no_grad():
            va_loss = float(crit(model(xva_t), yva_t).item())
        sched.step(va_loss)
        if va_loss < best_loss - 1e-5:
            best_loss = va_loss
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            wait = 0
        else:
            wait += 1
            if wait >= patience:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()

    def predict_probs(X):
        probs = []
        with torch.no_grad():
            for i in range(0, len(X), 256):
                xb = torch.from_numpy(X[i:i+256, None, :]).float().to(DEVICE)
                probs.append(torch.softmax(model(xb), dim=1).cpu().numpy())
        return np.concatenate(probs, axis=0)

    return predict_probs(Xva), predict_probs(Xte)


def eval_mc(y_true, probs, class_names):
    pred = probs.argmax(axis=1)
    out = {
        "macro_f1": float(f1_score(y_true, pred, average="macro", zero_division=0)),
        "accuracy": float(accuracy_score(y_true, pred)),
    }
    try:
        out["roc_auc"] = float(roc_auc_score(y_true, probs, multi_class="ovr", average="macro"))
    except Exception:
        out["roc_auc"] = float("nan")
    per_cls = f1_score(y_true, pred, average=None, labels=list(range(len(class_names))), zero_division=0)
    for idx, cname in enumerate(class_names):
        out[f"f1_{cname}"] = float(per_cls[idx])
    out["cm"] = confusion_matrix(y_true, pred, labels=list(range(len(class_names)))).tolist()
    return out


# ===================================================================== PART A: CWRU
def load_cwru_disjoint_val(test_size: str):
    """Disjoint fault-size & disjoint Normal split:
    test = test_size (all loads) + Normal 100 (load 3)
    val  = next size (all loads) + Normal 98 (load 1)
    train= third size (all loads) + Normal 97 (load 0)
    """
    signals, meta = _load_cwru_recordings()
    i_te = CWRU_SIZES.index(test_size)
    val_size = CWRU_SIZES[(i_te + 1) % 3]
    tr_size = CWRU_SIZES[(i_te + 2) % 3]

    is_norm = lambda r: r["cls"] == "Normal" and r["recording_id"] != "99"
    is_flt = lambda r: r["cls"] != "Normal"

    Xtr, ytr, rtr = _cwru_windows(meta, signals, lambda r: (is_flt(r) and r["size"] == tr_size) or (is_norm(r) and r["load"] == 0))
    Xva, yva, rva = _cwru_windows(meta, signals, lambda r: (is_flt(r) and r["size"] == val_size) or (is_norm(r) and r["load"] == 1))
    Xte, yte, rte = _cwru_windows(meta, signals, lambda r: (is_flt(r) and r["size"] == test_size) or (is_norm(r) and r["load"] == 3))
    assert not (set(rtr) & set(rva)) and not (set(rtr) & set(rte)) and not (set(rva) & set(rte))
    return dict(Xtr=Xtr, ytr=ytr, rtr=rtr, Xva=Xva, yva=yva, rva=rva, Xte=Xte, yte=yte, rte=rte,
                tr_size=tr_size, val_size=val_size, test_size=test_size)


def run_cwru():
    out_dir = ROOT / "outputs" / "CWRU" / "rotations_clean"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for test_size in CWRU_SIZES:
        d = load_cwru_disjoint_val(test_size)
        Xtr, ytr, Xva, yva, Xte, yte = d["Xtr"], d["ytr"], d["Xva"], d["yva"], d["Xte"], d["yte"]
        print(f"\n=== CWRU Rotation test={test_size} (train={d['tr_size']}, val={d['val_size']}) | n={len(Xtr)}/{len(Xva)}/{len(Xte)} ===")

        # 1. LogReg[v1] & LogReg[v3]
        spec_v3 = design_v3(Xtr, ytr, n_bands=16)
        for tag, Ftr, Fva, Fte in [
            ("LogReg_v1", features_v1(Xtr), features_v1(Xva), features_v1(Xte)),
            ("LogReg_v3", features_v3(Xtr, spec_v3), features_v3(Xva, spec_v3), features_v3(Xte, spec_v3)),
        ]:
            best = None
            for C in [0.1, 1.0, 10.0]:
                pipe = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(C=C, max_iter=2000, random_state=42))])
                pipe.fit(Ftr, ytr)
                vf1 = f1_score(yva, pipe.predict(Fva), average="macro")
                if best is None or vf1 > best[0]:
                    best = (vf1, C, pipe)
            va_f1, best_C, pipe = best
            probs = pipe.predict_proba(Fte)
            m = eval_mc(yte, probs, CWRU_CLASSES)
            np.savez(out_dir / f"probs_{tag}_rot{test_size}.npz", probs_te=probs, yte=yte, rte=d["rte"], seeds=np.array([42]))
            rows.append({"dataset": "CWRU", "rotation": test_size, "val_size": d["val_size"], "model": tag,
                         "seed": 42, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
            print(f"  {tag:14s} (C={best_C}) | val={va_f1:.4f} | test={m['macro_f1']:.4f} | auc={m['roc_auc']:.4f} | OR@6={m['f1_OR@6']:.4f}")

        # 2. MiniRocket (5 seeds)
        mr_probs = []
        for s in SEEDS:
            t0 = time.perf_counter()
            clf = MiniRocketClassifier(n_kernels=10000, random_state=s)
            clf.fit(Xtr[:, None, :], ytr)
            pv = clf.predict_proba(Xva[:, None, :])
            va_f1 = f1_score(yva, pv.argmax(1), average="macro")
            pt = clf.predict_proba(Xte[:, None, :])
            mr_probs.append(pt)
            m = eval_mc(yte, pt, CWRU_CLASSES)
            rows.append({"dataset": "CWRU", "rotation": test_size, "val_size": d["val_size"], "model": "MiniRocket",
                         "seed": s, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
        np.savez(out_dir / f"probs_MiniRocket_rot{test_size}.npz", probs_te=np.stack(mr_probs), yte=yte, rte=d["rte"], seeds=np.array(SEEDS))
        mr_mean = np.mean([r["macro_f1"] for r in rows[-len(SEEDS):]])
        print(f"  {'MiniRocket':14s} (5 seeds)| test_mean={mr_mean:.4f}")

        # 3. CNN1D (tune kernel on seed 42, run 5 seeds)
        best_cnn_cfg = None
        for k in [7, 11]:
            for drop in [0.0, 0.3]:
                pv, _ = train_nn_mc(lambda k=k, drop=drop: CNN1D(64, k, 3, drop, n_classes=4),
                                    Xtr, ytr, Xva, yva, Xte, seed=42, lr=1e-3)
                vf1 = f1_score(yva, pv.argmax(1), average="macro")
                if best_cnn_cfg is None or vf1 > best_cnn_cfg[0]:
                    best_cnn_cfg = (vf1, k, drop)
        _, bk, bdrop = best_cnn_cfg
        cnn_probs = []
        for s in SEEDS:
            pv, pt = train_nn_mc(lambda: CNN1D(64, bk, 3, bdrop, n_classes=4),
                                 Xtr, ytr, Xva, yva, Xte, seed=s, lr=1e-3)
            va_f1 = f1_score(yva, pv.argmax(1), average="macro")
            cnn_probs.append(pt)
            m = eval_mc(yte, pt, CWRU_CLASSES)
            rows.append({"dataset": "CWRU", "rotation": test_size, "val_size": d["val_size"], "model": "CNN1D",
                         "seed": s, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
        np.savez(out_dir / f"probs_CNN1D_rot{test_size}.npz", probs_te=np.stack(cnn_probs), yte=yte, rte=d["rte"], seeds=np.array(SEEDS))
        cnn_mean = np.mean([r["macro_f1"] for r in rows[-len(SEEDS):]])
        print(f"  {'CNN1D':14s} (k={bk},d={bdrop}) | test_mean={cnn_mean:.4f}")

        # 4. TCN diagnostic: pooling=mean vs pooling=last (ch=32, L=8, k=7)
        for pool in ["mean", "last"]:
            tcn_probs = []
            for s in SEEDS:
                pv, pt = train_nn_mc(lambda pool=pool: TCN(n_levels=8, n_channels=32, kernel_size=7, dropout=0.2, pooling=pool, n_classes=4),
                                     Xtr, ytr, Xva, yva, Xte, seed=s, lr=1e-3)
                va_f1 = f1_score(yva, pv.argmax(1), average="macro")
                tcn_probs.append(pt)
                m = eval_mc(yte, pt, CWRU_CLASSES)
                rows.append({"dataset": "CWRU", "rotation": test_size, "val_size": d["val_size"], "model": f"TCN_{pool}",
                             "seed": s, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
            np.savez(out_dir / f"probs_TCN_{pool}_rot{test_size}.npz", probs_te=np.stack(tcn_probs), yte=yte, rte=d["rte"], seeds=np.array(SEEDS))
            t_mean = np.mean([r["macro_f1"] for r in rows[-len(SEEDS):]])
            t_std = np.std([r["macro_f1"] for r in rows[-len(SEEDS):]])
            t_auc = np.mean([r["roc_auc"] for r in rows[-len(SEEDS):]])
            t_or = np.mean([r["f1_OR@6"] for r in rows[-len(SEEDS):]])
            print(f"  TCN_{pool:10s} (5 seeds)| test={t_mean:.4f}±{t_std:.4f} | auc={t_auc:.4f} | OR@6={t_or:.4f}")

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "cwru_rotations_per_seed.csv", index=False)
    summary = df.groupby(["rotation", "model"]).agg(
        val_f1_mean=("val_macro_f1", "mean"),
        test_f1_mean=("macro_f1", "mean"),
        test_f1_std=("macro_f1", "std"),
        auc_mean=("roc_auc", "mean"),
        f1_Normal=("f1_Normal", "mean"),
        f1_IR=("f1_IR", "mean"),
        f1_B=("f1_B", "mean"),
        f1_OR=("f1_OR@6", "mean"),
    ).reset_index()
    summary.to_csv(out_dir / "cwru_rotations_summary.csv", index=False)
    return summary


# ===================================================================== PART B: PADERBORN
PB_ROTATIONS = {
    "Rot0": {"train": ["K001", "K002", "KI01", "KI03", "KA01", "KA03"], "val": ["K003", "KI04", "KA04"], "test": ["K004", "KI05", "KA05"]},
    "Rot1": {"train": ["K002", "K003", "KI03", "KI04", "KA03", "KA04"], "val": ["K004", "KI05", "KA05"], "test": ["K001", "KI01", "KA01"]},
    "Rot2": {"train": ["K003", "K004", "KI04", "KI05", "KA04", "KA05"], "val": ["K001", "KI01", "KA01"], "test": ["K002", "KI03", "KA03"]},
    "Rot3": {"train": ["K001", "K004", "KI01", "KI05", "KA01", "KA05"], "val": ["K002", "KI03", "KA03"], "test": ["K003", "KI04", "KA04"]},
}

_PB_CACHE = {}

def load_pb_bearing(code: str, anti_alias: bool = False):
    key = (code, anti_alias)
    if key in _PB_CACHE:
        return _PB_CACHE[key]
    Xs, ys, rms_list, recs = [], [], [], []
    for f in sorted((RAW / code).rglob("*.mat")):
        if not COND_RE.search(f.name):
            continue
        x = _read_vibration(f)
        n = len(x) // PB_WIN
        if n == 0:
            continue
        w = x[:n * PB_WIN].reshape(n, PB_WIN)
        if PB_CAP and len(w) > PB_CAP:
            idx = np.linspace(0, len(w) - 1, PB_CAP).round().astype(int)
            w = w[idx]
        pre_log_rms = np.log1p(np.sqrt((w.astype(np.float64) ** 2).mean(axis=1))).astype(np.float32)
        if anti_alias:
            w_ds = sig.decimate(w, PB_DS, ftype="iir", axis=1, zero_phase=True).astype(np.float32)
            mu = w_ds.mean(axis=1, keepdims=True)
            sd = w_ds.std(axis=1, keepdims=True) + 1e-8
            w_out = ((w_ds - mu) / sd).astype(np.float32)
        else:
            mu = w.mean(axis=1, keepdims=True)
            sd = w.std(axis=1, keepdims=True) + 1e-8
            w_out = ((w - mu) / sd)[:, ::PB_DS].astype(np.float32)
        Xs.append(w_out)
        ys.append(np.full(len(w_out), _class_of(code), dtype=int))
        rms_list.append(pre_log_rms)
        recs.extend([code] * len(w_out))
    res = (np.concatenate(Xs), np.concatenate(ys), np.concatenate(rms_list), np.array(recs, dtype=object))
    _PB_CACHE[key] = res
    return res


def load_pb_split(rot_name: str, anti_alias: bool = False):
    sp = PB_ROTATIONS[rot_name]
    out = {}
    for part in ("train", "val", "test"):
        Xs, ys, rms, bs = [], [], [], []
        for code in sp[part]:
            X_b, y_b, r_b, b_b = load_pb_bearing(code, anti_alias=anti_alias)
            Xs.append(X_b); ys.append(y_b); rms.append(r_b); bs.append(b_b)
        out[part] = (np.concatenate(Xs), np.concatenate(ys), np.concatenate(rms), np.concatenate(bs))
    return out


def run_paderborn():
    out_dir = ROOT / "outputs" / "Paderborn" / "rotations_clean"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for rot_name in PB_ROTATIONS:
        for preproc_mode, anti_alias, use_rms in [
            ("baseline", False, False),
            ("anti_alias", True, False),
            ("pre_norm_rms", False, True),
        ]:
            sp = load_pb_split(rot_name, anti_alias=anti_alias)
            Xtr, ytr, rms_tr, btr = sp["train"]
            Xva, yva, rms_va, bva = sp["val"]
            Xte, yte, rms_te, bte = sp["test"]
            print(f"\n=== Paderborn {rot_name} [{preproc_mode}] | train={len(Xtr)} val={len(Xva)} test={len(Xte)} ===")

            # 1. LogReg[v3] (and +pre_norm_rms if enabled)
            spec_v3 = design_v3(Xtr, ytr, n_bands=16)
            Ftr = features_v3(Xtr, spec_v3)
            Fva = features_v3(Xva, spec_v3)
            Fte = features_v3(Xte, spec_v3)
            if use_rms:
                Ftr = np.column_stack([Ftr, rms_tr])
                Fva = np.column_stack([Fva, rms_va])
                Fte = np.column_stack([Fte, rms_te])
            best = None
            for C in [0.1, 1.0, 10.0]:
                pipe = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(C=C, max_iter=2000, random_state=42))])
                pipe.fit(Ftr, ytr)
                vf1 = f1_score(yva, pipe.predict(Fva), average="macro")
                if best is None or vf1 > best[0]:
                    best = (vf1, C, pipe)
            va_f1, best_C, pipe = best
            probs = pipe.predict_proba(Fte)
            m = eval_mc(yte, probs, PB_CLASSES)
            if preproc_mode == "baseline":
                np.savez(out_dir / f"probs_LogReg_v3_{rot_name}.npz", probs_te=probs, yte=yte, bte=bte, seeds=np.array([42]))
            rows.append({"dataset": "Paderborn", "rotation": rot_name, "preproc": preproc_mode, "model": "LogReg_v3",
                         "seed": 42, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
            print(f"  LogReg_v3  | val={va_f1:.4f} | test={m['macro_f1']:.4f} | acc={m['accuracy']:.4f}")

            if use_rms:
                # CNN1D / MiniRocket / TCN don't consume tabular RMS feature; anti_alias tests raw-series models
                continue

            # 2. MiniRocket (5 seeds on baseline & anti_alias)
            mr_probs = []
            for s in SEEDS:
                clf = MiniRocketClassifier(n_kernels=10000, random_state=s)
                clf.fit(Xtr[:, None, :], ytr)
                pv = clf.predict_proba(Xva[:, None, :])
                va_f1 = f1_score(yva, pv.argmax(1), average="macro")
                pt = clf.predict_proba(Xte[:, None, :])
                mr_probs.append(pt)
                m = eval_mc(yte, pt, PB_CLASSES)
                rows.append({"dataset": "Paderborn", "rotation": rot_name, "preproc": preproc_mode, "model": "MiniRocket",
                             "seed": s, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
            if preproc_mode == "baseline":
                np.savez(out_dir / f"probs_MiniRocket_{rot_name}.npz", probs_te=np.stack(mr_probs), yte=yte, bte=bte, seeds=np.array(SEEDS))
            print(f"  MiniRocket | test_mean={np.mean([r['macro_f1'] for r in rows[-len(SEEDS):]]):.4f}")

            # 3. CNN1D (5 seeds on CUDA)
            cnn_probs = []
            for s in SEEDS:
                pv, pt = train_nn_mc(lambda: CNN1D(64, 7, 3, 0.2, n_classes=3),
                                     Xtr, ytr, Xva, yva, Xte, seed=s, lr=1e-3)
                va_f1 = f1_score(yva, pv.argmax(1), average="macro")
                cnn_probs.append(pt)
                m = eval_mc(yte, pt, PB_CLASSES)
                rows.append({"dataset": "Paderborn", "rotation": rot_name, "preproc": preproc_mode, "model": "CNN1D",
                             "seed": s, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
            if preproc_mode == "baseline":
                np.savez(out_dir / f"probs_CNN1D_{rot_name}.npz", probs_te=np.stack(cnn_probs), yte=yte, bte=bte, seeds=np.array(SEEDS))
            print(f"  CNN1D      | test_mean={np.mean([r['macro_f1'] for r in rows[-len(SEEDS):]]):.4f}")

            # 4. TCN (mean pooling, ch=32, L=8, k=7 on baseline only for diagnostic across rotations)
            if preproc_mode == "baseline":
                tcn_probs = []
                for s in SEEDS:
                    pv, pt = train_nn_mc(lambda: TCN(n_levels=8, n_channels=32, kernel_size=7, dropout=0.2, pooling="mean", n_classes=3),
                                         Xtr, ytr, Xva, yva, Xte, seed=s, lr=1e-3)
                    va_f1 = f1_score(yva, pv.argmax(1), average="macro")
                    tcn_probs.append(pt)
                    m = eval_mc(yte, pt, PB_CLASSES)
                    rows.append({"dataset": "Paderborn", "rotation": rot_name, "preproc": preproc_mode, "model": "TCN_mean",
                                 "seed": s, "val_macro_f1": va_f1, **{k: v for k, v in m.items() if k != "cm"}, "cm": json.dumps(m["cm"])})
                np.savez(out_dir / f"probs_TCN_mean_{rot_name}.npz", probs_te=np.stack(tcn_probs), yte=yte, bte=bte, seeds=np.array(SEEDS))
                print(f"  TCN_mean   | test_mean={np.mean([r['macro_f1'] for r in rows[-len(SEEDS):]]):.4f}")

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "paderborn_rotations_per_seed.csv", index=False)
    summary = df.groupby(["preproc", "rotation", "model"]).agg(
        val_f1_mean=("val_macro_f1", "mean"),
        test_f1_mean=("macro_f1", "mean"),
        test_f1_std=("macro_f1", "std"),
        acc_mean=("accuracy", "mean"),
        auc_mean=("roc_auc", "mean"),
    ).reset_index()
    summary.to_csv(out_dir / "paderborn_rotations_summary.csv", index=False)
    return summary


if __name__ == "__main__":
    print(f"Running Step 3 on device={DEVICE}")
    cwru_sum = run_cwru()
    pb_sum = run_paderborn()
    print("\n=== CWRU SUMMARY ===")
    print(cwru_sum.to_string(index=False))
    print("\n=== PADERBORN SUMMARY ===")
    print(pb_sum.to_string(index=False))

