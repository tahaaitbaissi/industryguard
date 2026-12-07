"""Round-4 feature design: v3 is automatic and uses TRAIN data only.

v1  : time statistics + 8 equal spectral bands (generic, fixed)
v2  : the FordA hand-made 92-feature descriptor (contaminated: designed after the
      Round-1 test results were seen)
v3  : automatic, train-only band design. The FFT bins are grouped into `n_bands`
      bands of equal cumulative class-effect mass, so no human choice and no test
      data enters the design. Used for every dataset in Round 4.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from scipy.stats import skew, kurtosis

TIME_NAMES = ["max", "min", "ptp", "rms", "skew", "kurtosis",
              "zero_crossings", "mean_abs_diff", "std_diff", "autocorr_lag1"]


def time_block(X: np.ndarray) -> list:
    X = X.astype(np.float64)
    d = np.diff(X, axis=1)
    xc = X - X.mean(axis=1, keepdims=True)
    ac1 = (xc[:, :-1] * xc[:, 1:]).sum(axis=1) / ((xc ** 2).sum(axis=1) + 1e-12)
    zc = (np.diff(np.signbit(X).astype(np.int8), axis=1) != 0).sum(axis=1)
    return [X.max(axis=1), X.min(axis=1), X.max(axis=1) - X.min(axis=1),
            np.sqrt((X ** 2).mean(axis=1)), skew(X, axis=1), kurtosis(X, axis=1),
            zc, np.abs(d).mean(axis=1), d.std(axis=1), ac1]


def effect_profile(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Correlation ratio eta^2 per FFT bin (between-class / total variance)."""
    spec = np.abs(np.fft.rfft(X.astype(np.float64), axis=1))
    y = np.asarray(y)
    total = spec.var(axis=0) + 1e-12
    between = np.zeros(spec.shape[1])
    mean = spec.mean(axis=0)
    for c in np.unique(y):
        m = y == c
        between += m.sum() * (spec[m].mean(axis=0) - mean) ** 2
    return between / len(y) / total


def design_v3(Xtr: np.ndarray, ytr: np.ndarray, n_bands: int = 16,
              min_bins_per_band: int = 2) -> dict:
    """Equal-effect-mass band edges, computed on TRAIN only."""
    prof = effect_profile(Xtr, ytr)[1:]          # drop DC
    prof = np.maximum(prof, 0)
    if prof.sum() <= 0:
        prof = np.ones_like(prof)
    cum = np.concatenate([[0.0], np.cumsum(prof / prof.sum())])
    n_bins = len(prof)
    edges = []
    for q in np.linspace(0, 1, n_bands + 1):
        b = int(np.searchsorted(cum, q, side="left"))
        edges.append(min(max(b, 0), n_bins))
    edges = sorted(set(edges))
    # enforce a minimum width so that no band is degenerate
    cleaned = [edges[0]]
    for e in edges[1:]:
        if e - cleaned[-1] >= min_bins_per_band or e == n_bins:
            cleaned.append(e)
    if cleaned[-1] != n_bins:
        cleaned.append(n_bins)
    bands = list(zip(cleaned[:-1], cleaned[1:]))
    return dict(kind="v3", n_bands=len(bands), bands=[[a + 1, b + 1] for a, b in bands],
                length=int(Xtr.shape[1]),
                share_top4=float(np.sort(prof)[-4:].sum() / prof.sum()))


def features_v3(X: np.ndarray, spec: dict, envelope: bool = False,
                env_bands: int = 8) -> np.ndarray:
    X = X.astype(np.float64)
    spec_amp = np.abs(np.fft.rfft(X, axis=1))
    total = (spec_amp ** 2).sum(axis=1, keepdims=True) + 1e-12
    bands = []
    for lo, hi in spec["bands"]:
        e = (spec_amp[:, lo:hi] ** 2).sum(axis=1, keepdims=True)
        bands.append(np.log1p(16 * e / total))
    band_feats = np.concatenate(bands, axis=1)
    freqs = np.arange(spec_amp.shape[1])
    tot = spec_amp.sum(axis=1) + 1e-12
    centroid = (spec_amp * freqs).sum(axis=1) / tot
    spread = np.sqrt((spec_amp * (freqs[None, :] - centroid[:, None]) ** 2).sum(axis=1) / tot)
    F = np.column_stack(time_block(X) + [band_feats, centroid, spread])
    if envelope:
        from scipy.signal import hilbert
        env = np.abs(hilbert(X, axis=1))
        es = np.abs(np.fft.rfft(env, axis=1))
        et = (es ** 2).sum(axis=1, keepdims=True) + 1e-12
        chunks = np.array_split(np.arange(1, es.shape[1]), env_bands)
        ef = [np.log1p(16 * (es[:, c] ** 2).sum(axis=1, keepdims=True) / et) for c in chunks]
        F = np.column_stack([F, np.concatenate(ef, axis=1)])
    return F.astype(np.float32)


def names_v3(spec: dict, envelope: bool = False, env_bands: int = 8) -> list:
    names = list(TIME_NAMES) + [f"v3band_{i}" for i in range(spec["n_bands"])] + \
            ["spectral_centroid", "spectral_spread"]
    if envelope:
        names += [f"envband_{i}" for i in range(env_bands)]
    return names


# ------------------------------------------------------------------ v1 (generic)
def features_v1(X: np.ndarray) -> np.ndarray:
    X = X.astype(np.float64)
    s = np.abs(np.fft.rfft(X, axis=1))
    bands = np.array_split(s[:, 1:], 8, axis=1)
    be = np.stack([(b ** 2).sum(axis=1) for b in bands], axis=1)
    be = be / (be.sum(axis=1, keepdims=True) + 1e-12)
    freqs = np.arange(s.shape[1])
    tot = s.sum(axis=1) + 1e-12
    centroid = (s * freqs).sum(axis=1) / tot
    spread = np.sqrt((s * (freqs[None, :] - centroid[:, None]) ** 2).sum(axis=1) / tot)
    return np.column_stack(time_block(X) + [centroid, spread, be]).astype(np.float32)


NAMES_V1 = list(TIME_NAMES) + ["spectral_centroid", "spectral_spread"] + \
           [f"band_{i}" for i in range(8)]
