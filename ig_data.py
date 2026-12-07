"""Dataset layer for the three-dataset study.

load_dataset(name) -> dict(Xtr, ytr, Xva, yva, Xte, yte, meta)

FordA / Wafer : official UCR split, stratified 20% validation from TRAIN.
CWRU          : windows of 1024 samples built AFTER splitting recordings;
                primary protocol = leave-one-fault-size-out (3 rotations).
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"

WIN = 1024          # CWRU window length (samples), hop = WIN (no overlap)
SEED = 42
VAL_SIZE = 0.20
CWRU_CLASSES = ["Normal", "IR", "B", "OR@6"]
CWRU_SIZES = ["0.007", "0.014", "0.021"]


# ------------------------------------------------------------------ helpers
def read_ucr_tsv(path: Path):
    arr = pd.read_csv(path, sep="\t", header=None).to_numpy(dtype=np.float32)
    return arr[:, 1:], arr[:, 0].astype(int)


def _stratified_val(X, y, seed=SEED, val_size=VAL_SIZE):
    idx = np.arange(len(X))
    tr, va = train_test_split(idx, test_size=val_size, stratify=y,
                              random_state=seed, shuffle=True)
    return X[tr], y[tr], X[va], y[va]


# ------------------------------------------------------------------- FordA
def load_forda():
    Xtr_full, ytr_full = read_ucr_tsv(DATA / "FordA" / "FordA_TRAIN.tsv")
    Xte, yte = read_ucr_tsv(DATA / "FordA" / "FordA_TEST.tsv")
    assert Xtr_full.shape == (3601, 500) and Xte.shape == (1320, 500)
    ytr_full = (ytr_full == 1).astype(int)
    yte = (yte == 1).astype(int)
    Xtr, ytr, Xva, yva = _stratified_val(Xtr_full, ytr_full)
    return dict(Xtr=Xtr, ytr=ytr, Xva=Xva, yva=yva, Xte=Xte, yte=yte,
                meta=dict(dataset="FordA", n_classes=2, length=500,
                          classes=["class 0 (label -1)", "class 1 (label +1)"],
                          split="official UCR; validation = stratified 20% of train"))


# ------------------------------------------------------------------- Wafer
def load_wafer():
    Xtr_full, ytr_full = read_ucr_tsv(DATA / "Wafer" / "Wafer_TRAIN.tsv")
    Xte, yte = read_ucr_tsv(DATA / "Wafer" / "Wafer_TEST.tsv")
    assert Xtr_full.shape == (1000, 152) and Xte.shape == (6164, 152)
    # UCR Wafer labels are -1 / +1; map +1 -> 0 (majority, normal) and -1 -> 1 (minority)
    ytr_full = (ytr_full == -1).astype(int)
    yte = (yte == -1).astype(int)
    Xtr, ytr, Xva, yva = _stratified_val(Xtr_full, ytr_full)
    return dict(Xtr=Xtr, ytr=ytr, Xva=Xva, yva=yva, Xte=Xte, yte=yte,
                meta=dict(dataset="Wafer", n_classes=2, length=152,
                          classes=["majority (label +1)", "minority (label -1)"],
                          split="official UCR; validation = stratified 20% of train",
                          train_minority_share=float(ytr.mean()),
                          test_minority_share=float(yte.mean())))


# -------------------------------------------------------------------- CWRU
_CACHE = ROOT / "data" / "CWRU" / "recordings.npz"


def _cwru_files():
    rows = []
    for line in (DATA / "CWRU" / "README_cwru.txt").read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if len(p) == 5 and p[0].endswith(".mat"):
            rows.append(dict(file=p[0], cls=p[1], size=p[2], load=int(p[3])))
    return rows


def _load_cwru_recordings():
    """Parse the 40 .mat files once and cache the DE signals."""
    if _CACHE.exists():
        z = np.load(_CACHE, allow_pickle=True)
        return z["signals"], z["meta"]
    import scipy.io as sio
    rows = _cwru_files()
    signals, meta = [], []
    for r in rows:
        m = sio.loadmat(DATA / "CWRU" / "raw" / r["file"])
        key = next(k for k in m if k.endswith("_DE_time"))
        x = np.asarray(m[key]).ravel().astype(np.float32)
        rpm_key = next((k for k in m if k.upper().endswith("RPM")), None)
        rpm = int(np.asarray(m[rpm_key]).ravel()[0]) if rpm_key else -1
        signals.append(x)
        meta.append(dict(recording_id=Path(r["file"]).stem, cls=r["cls"], size=r["size"],
                         load=r["load"], rpm=rpm, n=len(x)))
    meta = pd.DataFrame(meta)
    np.savez_compressed(_CACHE, signals=np.array(signals, dtype=object),
                        meta=meta.to_dict("records"))
    return np.array(signals, dtype=object), meta.to_dict("records")


def _windows(x, win=WIN):
    n = len(x) // win
    if n == 0:
        return np.empty((0, win), dtype=np.float32)
    w = x[:n * win].reshape(n, win)
    mu = w.mean(axis=1, keepdims=True)
    sd = w.std(axis=1, keepdims=True) + 1e-8
    return ((w - mu) / sd).astype(np.float32)


def _cwru_windows(meta, signals, predicate):
    X, y, recs = [], [], []
    for i, r in enumerate(meta):
        if not predicate(r):
            continue
        w = _windows(signals[i])
        if len(w) == 0:
            continue
        X.append(w)
        y.append(np.full(len(w), CWRU_CLASSES.index(r["cls"]), dtype=int))
        recs.append(np.full(len(w), r["recording_id"], dtype=object))
    if not X:
        return (np.empty((0, WIN), np.float32), np.empty(0, int), np.empty(0, object))
    return np.concatenate(X), np.concatenate(y), np.concatenate(recs)


def load_cwru(rotation="0.007"):
    """Leave-one-fault-size-out rotation. rotation = the size held out for test."""
    assert rotation in CWRU_SIZES, rotation
    signals, meta = _load_cwru_recordings()
    other = [s for s in CWRU_SIZES if s != rotation]

    def is_normal(r):
        # 99.mat contains the same DE signal as 98.mat (identical SHA-256), so it is
        # dropped to avoid the same recording appearing in two splits.
        return r["cls"] == "Normal" and r["recording_id"] != "99"

    def is_fault(r):
        return r["cls"] != "Normal"

    # test: faults of the held-out size (all loads) + normal recording 100 (load 3)
    Xte, yte, rte = _cwru_windows(
        meta, signals,
        lambda r: (is_fault(r) and r["size"] == rotation) or (is_normal(r) and r["load"] == 3))
    # validation: faults of the other sizes at load 2 + normal recording 98 (load 1)
    Xva, yva, rva = _cwru_windows(
        meta, signals,
        lambda r: (is_fault(r) and r["size"] in other and r["load"] == 2)
                  or (is_normal(r) and r["load"] == 1))
    # train: faults of the other sizes at loads 0,1,3 + normal recording 97 (load 0)
    Xtr, ytr, rtr = _cwru_windows(
        meta, signals,
        lambda r: (is_fault(r) and r["size"] in other and r["load"] in (0, 1, 3))
                  or (is_normal(r) and r["load"] == 0))

    # audit: no recording may appear in two splits
    s_tr, s_va, s_te = set(rtr), set(rva), set(rte)
    assert not (s_tr & s_va), f"train/val recording overlap: {s_tr & s_va}"
    assert not (s_tr & s_te), f"train/test recording overlap: {s_tr & s_te}"
    assert not (s_va & s_te), f"val/test recording overlap: {s_va & s_te}"

    return dict(Xtr=Xtr, ytr=ytr, Xva=Xva, yva=yva, Xte=Xte, yte=yte,
                meta=dict(dataset=f"CWRU[{rotation}]", n_classes=4, length=WIN,
                          classes=CWRU_CLASSES,
                          rotation=rotation,
                          split="leave-one-fault-size-out; recordings split before windowing",
                          recordings=dict(train=sorted(s_tr), val=sorted(s_va), test=sorted(s_te)),
                          rec_ids=dict(train=rtr, val=rva, test=rte),
                          counts=dict(train=dict(zip(*np.unique(ytr, return_counts=True))),
                                      val=dict(zip(*np.unique(yva, return_counts=True))),
                                      test=dict(zip(*np.unique(yte, return_counts=True))))))


def load_cwru_leaky(seed=SEED):
    """LEAKY demonstration: pool every window and split randomly 70/15/15."""
    signals, meta = _load_cwru_recordings()
    X, y, recs = _cwru_windows(meta, signals, lambda r: True)
    idx = np.arange(len(X))
    tr, rest = train_test_split(idx, test_size=0.30, random_state=seed, stratify=y)
    va, te = train_test_split(rest, test_size=0.50, random_state=seed, stratify=y[rest])
    return dict(Xtr=X[tr], ytr=y[tr], Xva=X[va], yva=y[va], Xte=X[te], yte=y[te],
                meta=dict(dataset="CWRU[leaky]", n_classes=4, length=WIN,
                          classes=CWRU_CLASSES, leaky=True,
                          split="LEAKY random window split (demonstration only)"))


# ------------------------------------------------------------------ factory
def load_dataset(name, **kw):
    if name == "FordA":
        return load_forda()
    if name == "Wafer":
        return load_wafer()
    if name.startswith("CWRU"):
        if "leaky" in name:
            return load_cwru_leaky()
        rot = name.split("[")[1].rstrip("]") if "[" in name else "0.007"
        return load_cwru(rot, **kw)
    raise ValueError(name)


if __name__ == "__main__":
    for name in ("FordA", "Wafer", "CWRU[0.007]", "CWRU[0.014]", "CWRU[0.021]", "CWRU[leaky]"):
        d = load_dataset(name)
        m = d["meta"]
        print(f"{name:14s} train {d['Xtr'].shape} val {d['Xva'].shape} test {d['Xte'].shape} "
              f"| classes {m['n_classes']} | len {m['length']}")
        if m["n_classes"] > 2:
            print("               counts:", m.get("counts"))
