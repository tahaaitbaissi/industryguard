"""Paderborn (KAt) loader with a bearing-wise split, decided before any result.

Subset: 4 bearings per class (12 total).
  healthy : K001 K002 K003 K004
  inner   : KI01 KI03 KI04 KI05      (artificial IR damage)
  outer   : KA01 KA03 KA04 KA05      (artificial OR damage)

Split by bearing code (never by window):
  train : K001 K002 | KI01 KI03 | KA01 KA03
  val   : K003      | KI04      | KA04
  test  : K004      | KI05      | KA05

Windows of 4096 samples at 64 kHz (64 ms), stride 4096, capped at `cap` windows per
recording, z-normalised per window, then optionally decimated by `downsample`.
"""
from __future__ import annotations
import re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "Paderborn" / "raw"

CLASSES = ["healthy", "IR", "OR"]
SPLIT = {
    "train": ["K001", "K002", "KI01", "KI03", "KA01", "KA03"],
    "val": ["K003", "KI04", "KA04"],
    "test": ["K004", "KI05", "KA05"],
}
WIN = 4096
CAP = 5
DOWNSAMPLE = 4
COND_RE = re.compile(r"(N\d+)_(M\d+)_(F\d+)_([A-Z]{1,2}\d{2,3})_(\d+)\.mat$")


def _class_of(code):
    if code.startswith("KI"):
        return 1
    if code.startswith("KA"):
        return 2
    if code.startswith("K"):
        return 0
    return None


def _read_vibration(path):
    import scipy.io as sio
    m = sio.loadmat(path)
    key = [k for k in m if not k.startswith("__")][0]
    s = m[key][0, 0]
    y = s["Y"]
    for i in range(y.shape[1]):
        if str(y[0, i]["Name"][0]) == "vibration_1":
            return np.asarray(y[0, i]["Data"]).ravel().astype(np.float32)
    raise KeyError("vibration_1 not found")


def _windows(x, win=WIN, cap=CAP, ds=DOWNSAMPLE):
    n = len(x) // win
    w = x[:n * win].reshape(n, win)
    if cap and len(w) > cap:
        # deterministic, evenly spaced selection (no randomness)
        idx = np.linspace(0, len(w) - 1, cap).round().astype(int)
        w = w[idx]
    mu = w.mean(axis=1, keepdims=True)
    sd = w.std(axis=1, keepdims=True) + 1e-8
    w = (w - mu) / sd
    if ds > 1:
        w = w[:, ::ds]
    return w.astype(np.float32)


def load_paderborn(condition_holdout=None):
    """Return the same dict as ig_data.load_dataset.

    condition_holdout: if set (e.g. "N15_M07_F10"), training uses the other three
    conditions and the test set is restricted to that condition (regime shift, #27).
    """
    rows = {"train": [], "val": [], "test": []}
    meta = []
    for split, codes in SPLIT.items():
        for code in codes:
            for f in sorted((RAW / code).rglob("*.mat")):
                m = COND_RE.search(f.name)
                if not m:
                    continue
                cond = f"{m.group(1)}_{m.group(2)}_{m.group(3)}"
                if condition_holdout and split in ("train", "val") and cond == condition_holdout:
                    continue
                if condition_holdout and split == "test" and cond != condition_holdout:
                    continue
                x = _read_vibration(f)
                w = _windows(x)
                if len(w) == 0:
                    continue
                rows[split].append(w)
                meta.append(dict(split=split, bearing=code, cond=cond,
                                 cls=_class_of(code), file=f.name, n=len(w)))

    # labels are stored per part: rebuild explicitly to avoid ambiguity
    out = {}
    for split in ("train", "val", "test"):
        if rows[split]:
            X = np.concatenate(rows[split])
            y = np.array([r["cls"] for r in meta if r["split"] == split for _ in range(r["n"])])
        else:
            X, y = np.empty((0, WIN // DOWNSAMPLE), np.float32), np.empty(0, int)
        out[split] = (X, y)

    md = dict(dataset="Paderborn", n_classes=3, length=WIN // DOWNSAMPLE,
              classes=CLASSES, split="bearing-wise; windows cut after the split",
              cap_per_recording=CAP, downsample=DOWNSAMPLE,
              condition_holdout=condition_holdout,
              recordings={k: sorted({r["bearing"] for r in meta if r["split"] == k})
                          for k in ("train", "val", "test")})
    return dict(Xtr=out["train"][0], ytr=out["train"][1],
                Xva=out["val"][0], yva=out["val"][1],
                Xte=out["test"][0], yte=out["test"][1], meta=md)


if __name__ == "__main__":
    d = load_paderborn()
    print("train", d["Xtr"].shape, "val", d["Xva"].shape, "test", d["Xte"].shape)
    print("classes", d["meta"]["classes"])
    print("recordings", d["meta"]["recordings"])
    for k in ("ytr", "yva", "yte"):
        print(k, np.bincount(d[k]))
