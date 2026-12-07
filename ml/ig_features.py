"""Feature extraction with per-dataset band design (TRAIN data only).

Two families:
  generic  : time statistics + 8 equal spectral bands (the "v1" idea, length-agnostic)
  designed : time statistics + log-PSD over the bins where the class effect lives
             + 16 relative bands inside that window + shape (the "v2" idea)
Optional envelope features (Hilbert envelope -> FFT) for bearing vibration.
"""
from __future__ import annotations
import numpy as np
from scipy.stats import skew, kurtosis
from scipy.signal import hilbert

TIME_NAMES = ["max", "min", "ptp", "rms", "skew", "kurtosis",
              "zero_crossings", "mean_abs_diff", "std_diff", "autocorr_lag1"]


def time_block(X: np.ndarray) -> list:
    X = X.astype(np.float64)
    d = np.diff(X, axis=1)
    xc = X - X.mean(axis=1, keepdims=True)
    ac1 = (xc[:, :-1] * xc[:, 1:]).sum(axis=1) / ((xc ** 2).sum(axis=1) + 1e-12)
    zero_cross = (np.diff(np.signbit(X).astype(np.int8), axis=1) != 0).sum(axis=1)
    return [X.max(axis=1), X.min(axis=1), X.max(axis=1) - X.min(axis=1),
            np.sqrt((X ** 2).mean(axis=1)), skew(X, axis=1), kurtosis(X, axis=1),
            zero_cross, np.abs(d).mean(axis=1), d.std(axis=1), ac1]


def _shape(spec: np.ndarray):
    freqs = np.arange(spec.shape[1])
    tot = spec.sum(axis=1) + 1e-12
    centroid = (spec * freqs).sum(axis=1) / tot
    spread = np.sqrt((spec * (freqs[None, :] - centroid[:, None]) ** 2).sum(axis=1) / tot)
    return centroid, spread


# --------------------------------------------------------------- generic
def generic_features(X: np.ndarray) -> np.ndarray:
    X = X.astype(np.float64)
    spec = np.abs(np.fft.rfft(X, axis=1))
    bands = np.array_split(spec[:, 1:], 8, axis=1)
    be = np.stack([(b ** 2).sum(axis=1) for b in bands], axis=1)
    be = be / (be.sum(axis=1, keepdims=True) + 1e-12)
    centroid, spread = _shape(spec)
    F = np.column_stack(time_block(X) + [centroid, spread, be])
    return F.astype(np.float32)


GENERIC_NAMES = TIME_NAMES + ["spectral_centroid", "spectral_spread"] + \
                [f"band_{i}" for i in range(8)]


# ------------------------------------------------------------- design
def effect_profile(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Correlation ratio (eta^2) per FFT bin: between-class / total variance."""
    X = X.astype(np.float64)
    spec = np.abs(np.fft.rfft(X, axis=1))
    y = np.asarray(y)
    classes = np.unique(y)
    total_var = spec.var(axis=0) + 1e-12
    between = np.zeros(spec.shape[1])
    for c in classes:
        m = y == c
        between += m.sum() * (spec[m].mean(axis=0) - spec.mean(axis=0)) ** 2
    between /= len(y)
    return between / total_var


def design_spec(Xtr: np.ndarray, ytr: np.ndarray, width: int = 64) -> dict:
    """Pick the contiguous `width`-bin window with the largest effect mass (train only)."""
    prof = effect_profile(Xtr, ytr)
    prof = prof[1:]                      # skip DC
    width = min(width, len(prof))
    csum = np.concatenate([[0.0], np.cumsum(prof)])
    masses = csum[width:] - csum[:-width]
    start = int(np.argmax(masses)) + 1   # +1 because DC was dropped
    end = start + width
    return dict(kind="designed", lo=start, hi=end, width=width,
                share=float(prof[start - 1:end - 1].sum() / (prof.sum() + 1e-12)))


def designed_features(X: np.ndarray, spec: dict, n_bands: int = 16) -> np.ndarray:
    X = X.astype(np.float64)
    f = np.abs(np.fft.rfft(X, axis=1))
    lo, hi = spec["lo"], spec["hi"]
    core = f[:, lo:hi]
    logpsd = np.log1p(core)
    bands = np.array_split(np.arange(core.shape[1]), n_bands)
    be = np.stack([(core[:, b] ** 2).sum(axis=1) for b in bands], axis=1)
    be = be / (be.sum(axis=1, keepdims=True) + 1e-12)
    centroid, spread = _shape(f)
    F = np.column_stack(time_block(X) + [logpsd, be, centroid, spread])
    return F.astype(np.float32)


def designed_names(spec: dict, n_bands: int = 16) -> list:
    return (TIME_NAMES + [f"logpsd_{b}" for b in range(spec["lo"], spec["hi"])]
            + [f"relband_{i}" for i in range(n_bands)] + ["spectral_centroid", "spectral_spread"])


# ------------------------------------------------------------- envelope
def envelope_features(X: np.ndarray, n_bands: int = 16) -> np.ndarray:
    """Hilbert envelope -> FFT -> relative band energies (bearing-fault representation)."""
    X = X.astype(np.float64)
    env = np.abs(hilbert(X, axis=1))
    spec = np.abs(np.fft.rfft(env, axis=1))
    bands = np.array_split(spec[:, 1:], n_bands, axis=1)
    be = np.stack([(b ** 2).sum(axis=1) for b in bands], axis=1)
    be = be / (be.sum(axis=1, keepdims=True) + 1e-12)
    centroid, spread = _shape(spec)
    return np.column_stack([be, centroid, spread]).astype(np.float32)


def envelope_names(n_bands: int = 16) -> list:
    return [f"env_band_{i}" for i in range(n_bands)] + ["env_centroid", "env_spread"]


# ------------------------------------------------------------- factory
def build_features(X: np.ndarray, spec: dict) -> np.ndarray:
    if spec["kind"] == "generic":
        return generic_features(X)
    F = designed_features(X, spec, spec.get("n_bands", 16))
    if spec.get("envelope"):
        F = np.column_stack([F, envelope_features(X, spec.get("env_bands", 16))])
    return F.astype(np.float32)


def feature_names(spec: dict) -> list:
    if spec["kind"] == "generic":
        return list(GENERIC_NAMES)
    names = designed_names(spec, spec.get("n_bands", 16))
    if spec.get("envelope"):
        names += envelope_names(spec.get("env_bands", 16))
    return names
