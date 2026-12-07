"""IndustryGuard SAI-5 — canonical core (single source of truth for round 2).

Used by run_round2.py, parity_check.py, calibrate_bootstrap.py, latency.py, make_paper_figs.py.
Contains: data, split, features v1/v2, models (CNN1D, TCN), training, metrics, statistics.
"""
from __future__ import annotations
import os, time, json, random, itertools
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, confusion_matrix, average_precision_score)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUT = ROOT / "outputs"
OUT2 = OUT / "round2"
FIG2 = OUT2 / "figs"
for d in (OUT, OUT2, FIG2):
    d.mkdir(parents=True, exist_ok=True)

SEED = 42
VAL_SIZE = 0.20
BATCH = 64
NTHREADS = int(os.environ.get("IG4_THREADS", min(8, os.cpu_count() or 4)))
DEVICE = torch.device("cpu")

MODELS = ["LogReg", "RandomForest", "CNN1D", "TCN"]


# --------------------------------------------------------------------------- data
def read_ucr(path: Path):
    arr = pd.read_csv(path, sep="\t", header=None).to_numpy(dtype=np.float32)
    return arr[:, 1:], arr[:, 0].astype(int)


def _forda_path(name: str) -> Path:
    """FordA lives in data/FordA/ after the multi-dataset reorganisation."""
    for cand in (DATA_DIR / "FordA" / name, DATA_DIR / name):
        if cand.exists():
            return cand
    raise FileNotFoundError(name)


def load_data():
    Xtr_full, yr_tr = read_ucr(_forda_path("FordA_TRAIN.tsv"))
    Xte, yr_te = read_ucr(_forda_path("FordA_TEST.tsv"))
    assert Xtr_full.shape == (3601, 500) and Xte.shape == (1320, 500), (Xtr_full.shape, Xte.shape)
    assert set(np.unique(yr_tr)) == {-1, 1} and set(np.unique(yr_te)) == {-1, 1}
    return Xtr_full, (yr_tr == 1).astype(int), Xte, (yr_te == 1).astype(int)


def load_split(n=3601):
    p = OUT / "split_indices.npz"
    if p.exists():
        z = np.load(p)
        tr, va = z["train"], z["val"]
        assert set(tr).isdisjoint(set(va)) and len(tr) + len(va) == n
        return tr, va
    from sklearn.model_selection import train_test_split
    raise RuntimeError("split_indices.npz missing — run the notebook section 3 first")


def get_splits():
    X, y, Xte, yte = load_data()
    tr, va = load_split(len(X))
    return (X[tr], y[tr]), (X[va], y[va]), (Xte, yte)


# ----------------------------------------------------------------------- features
TIME_NAMES = ["max", "min", "ptp", "rms", "skew", "kurtosis",
              "zero_crossings", "mean_abs_diff", "std_diff", "autocorr_lag1"]
FEATURE_NAMES_V1 = (TIME_NAMES + ["spectral_centroid"]
                    + [f"q{p}" for p in (5, 25, 50, 75, 95)]
                    + [f"band_energy_{i}" for i in range(8)])
# v2: fine resolution where the class information lives (FFT bins 1..64 = 97.4% of
# the squared effect size measured on TRAIN), plus the same time-domain block.
V2_BINS = 64
V2_BANDS = 16
FEATURE_NAMES_V2 = (TIME_NAMES
                    + [f"logpsd_{b}" for b in range(1, V2_BINS + 1)]
                    + [f"relband_{i}" for i in range(V2_BANDS)]
                    + ["spectral_centroid", "spectral_spread"])


def _time_block(X: np.ndarray) -> list:
    from scipy.stats import skew, kurtosis
    d = np.diff(X, axis=1)
    xc = X - X.mean(axis=1, keepdims=True)
    ac1 = (xc[:, :-1] * xc[:, 1:]).sum(axis=1) / ((xc ** 2).sum(axis=1) + 1e-12)
    zero_cross = (np.diff(np.signbit(X).astype(np.int8), axis=1) != 0).sum(axis=1)
    return [X.max(axis=1), X.min(axis=1), X.max(axis=1) - X.min(axis=1),
            np.sqrt((X ** 2).mean(axis=1)), skew(X, axis=1), kurtosis(X, axis=1),
            zero_cross, np.abs(d).mean(axis=1), d.std(axis=1), ac1]


def extract_features_v1(X: np.ndarray) -> np.ndarray:
    """Pre-registered 24-feature set (8 coarse bands over bins 1..250)."""
    X = X.astype(np.float64)
    spec = np.abs(np.fft.rfft(X, axis=1))
    bands = np.array_split(spec[:, 1:], 8, axis=1)
    band_energy = np.stack([(b ** 2).sum(axis=1) for b in bands], axis=1)
    band_energy = band_energy / (band_energy.sum(axis=1, keepdims=True) + 1e-12)
    centroid = (spec * np.arange(spec.shape[1])).sum(axis=1) / (spec.sum(axis=1) + 1e-12)
    q = np.percentile(X, [5, 25, 50, 75, 95], axis=1).T
    F = np.column_stack(_time_block(X) + [centroid, q, band_energy])
    assert F.shape[1] == len(FEATURE_NAMES_V1), (F.shape, len(FEATURE_NAMES_V1))
    return F.astype(np.float32)


def extract_features_v2(X: np.ndarray) -> np.ndarray:
    """92-feature set: time block + log-PSD bins 1..64 + 16 relative bands + shape."""
    X = X.astype(np.float64)
    spec = np.abs(np.fft.rfft(X, axis=1))
    logpsd = np.log1p(spec[:, 1:V2_BINS + 1])                       # 64 bins
    core = spec[:, 1:V2_BINS + 1]
    bands = np.array_split(np.arange(V2_BINS), V2_BANDS)             # 16 bands x 4 bins
    relband = np.stack([(core[:, b] ** 2).sum(axis=1) for b in bands], axis=1)
    relband = relband / (relband.sum(axis=1, keepdims=True) + 1e-12)
    freqs = np.arange(spec.shape[1])
    tot = spec.sum(axis=1) + 1e-12
    centroid = (spec * freqs).sum(axis=1) / tot
    spread = np.sqrt((spec * (freqs[None, :] - centroid[:, None]) ** 2).sum(axis=1) / tot)
    F = np.column_stack(_time_block(X) + [logpsd, relband, centroid, spread])
    assert F.shape[1] == len(FEATURE_NAMES_V2), (F.shape, len(FEATURE_NAMES_V2))
    return F.astype(np.float32)


FEATURE_FN = {"v1": extract_features_v1, "v2": extract_features_v2}
FEATURE_NAMES = {"v1": FEATURE_NAMES_V1, "v2": FEATURE_NAMES_V2}


# ------------------------------------------------------------------------ metrics
def classification_metrics(y_true, y_prob, thr=0.5, n_classes=None) -> dict:
    """Binary (y_prob 1-D) or multi-class (y_prob [n, C]) metrics.

    Multi-class adds one-vs-rest macro AUC, average precision (PR-AUC) and per-class recall.
    """
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob)
    if y_prob.ndim == 2 and y_prob.shape[1] == 2:
        y_prob = y_prob[:, 1]                  # two-column binary -> positive-class score
    if y_prob.ndim == 1:                       # binary: identical to the original path
        y_pred = (y_prob >= thr).astype(int)
        out = dict(accuracy=accuracy_score(y_true, y_pred),
                   precision=precision_score(y_true, y_pred, average="macro", zero_division=0),
                   recall=recall_score(y_true, y_pred, average="macro", zero_division=0),
                   f1_macro=f1_score(y_true, y_pred, average="macro", zero_division=0),
                   roc_auc=roc_auc_score(y_true, y_prob))
        try:
            out["pr_auc"] = average_precision_score(y_true, y_prob)
        except Exception:
            out["pr_auc"] = float("nan")
        out["recall_minority"] = recall_score(y_true, y_pred, pos_label=1, zero_division=0)
        return out

    n_classes = n_classes or y_prob.shape[1]
    y_pred = y_prob.argmax(axis=1)
    out = dict(accuracy=accuracy_score(y_true, y_pred),
               precision=precision_score(y_true, y_pred, average="macro", zero_division=0),
               recall=recall_score(y_true, y_pred, average="macro", zero_division=0),
               f1_macro=f1_score(y_true, y_pred, average="macro", zero_division=0))
    try:
        out["roc_auc"] = roc_auc_score(y_true, y_prob, multi_class="ovr", average="macro")
    except Exception:
        out["roc_auc"] = float("nan")
    try:
        out["pr_auc"] = average_precision_score(
            np.eye(n_classes)[y_true].ravel(), y_prob.ravel())
    except Exception:
        out["pr_auc"] = float("nan")
    rec = recall_score(y_true, y_pred, average=None, labels=list(range(n_classes)),
                       zero_division=0)
    for c, r in enumerate(rec):
        out[f"recall_c{c}"] = float(r)
    out["recall_min"] = float(np.min(rec))
    # faults-only macro-F1 (all classes except 0), used for CWRU
    if n_classes > 2:
        labels = list(range(1, n_classes))
        out["f1_faults"] = f1_score(y_true, y_pred, average="macro", labels=labels,
                                    zero_division=0)
    return out


def measure_inference(predict_fn, X, n_rep=5, n_single=30) -> dict:
    predict_fn(X[:8])
    times = []
    for _ in range(n_rep):
        t0 = time.perf_counter(); predict_fn(X); times.append(time.perf_counter() - t0)
    singles = []
    for i in range(n_single):
        t0 = time.perf_counter(); predict_fn(X[i:i + 1]); singles.append(time.perf_counter() - t0)
    return dict(infer_ms_per_sample_batch=1000 * float(np.median(times)) / len(X),
                infer_ms_single_p50=1000 * float(np.median(singles)),
                infer_ms_single_p95=1000 * float(np.percentile(singles, 95)))


def count_params(model) -> int:
    return int(sum(p.numel() for p in model.parameters() if p.requires_grad))


# ------------------------------------------------------------------------- models
SKLEARN_GE_18 = tuple(int(x) for x in __import__("sklearn").__version__.split(".")[:2]) >= (1, 8)


def _logreg_kwargs(params: dict) -> dict:
    p = dict(params)
    pen = p.pop("penalty", "l2")
    if SKLEARN_GE_18:
        p["l1_ratio"] = 1.0 if pen == "l1" else 0.0
    else:
        p["penalty"] = pen
    return p


def make_sklearn(name: str, params: dict, seed: int) -> Pipeline:
    if name == "LogReg":
        clf = LogisticRegression(solver="liblinear", max_iter=4000, random_state=seed,
                                 **_logreg_kwargs(params))
    elif name == "RandomForest":
        clf = RandomForestClassifier(random_state=seed, n_jobs=-1, **params)
    else:
        raise ValueError(name)
    return Pipeline([("scaler", StandardScaler()), ("clf", clf)])


class CNN1D(nn.Module):
    def __init__(self, n_filters=64, kernel_size=3, n_blocks=3, dropout=0.0, n_classes=1):
        super().__init__()
        layers, in_ch = [], 1
        for _ in range(n_blocks):
            layers += [nn.Conv1d(in_ch, n_filters, kernel_size, padding=kernel_size // 2),
                       nn.BatchNorm1d(n_filters), nn.ReLU()]
            in_ch = n_filters
        self.features = nn.Sequential(*layers)
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(n_filters, n_classes)
        self.n_classes = n_classes

    def forward(self, x):
        h = self.features(x).mean(dim=-1)
        out = self.head(self.drop(h))
        return out.squeeze(-1) if self.n_classes == 1 else out


def tcn_receptive_field(kernel_size: int, n_levels: int) -> int:
    return 1 + 2 * (kernel_size - 1) * (2 ** n_levels - 1)


class Chomp1d(nn.Module):
    def __init__(self, chomp: int):
        super().__init__()
        self.chomp = chomp

    def forward(self, x):
        return x[:, :, :-self.chomp].contiguous() if self.chomp > 0 else x


class TemporalBlock(nn.Module):
    """Canonical residual dilated causal block (notebook naming)."""
    def __init__(self, in_ch, out_ch, kernel_size, dilation, dropout):
        super().__init__()
        pad = (kernel_size - 1) * dilation
        wn = nn.utils.parametrizations.weight_norm
        self.conv1 = wn(nn.Conv1d(in_ch, out_ch, kernel_size, padding=pad, dilation=dilation))
        self.chomp1, self.act1, self.drop1 = Chomp1d(pad), nn.ReLU(), nn.Dropout(dropout)
        self.conv2 = wn(nn.Conv1d(out_ch, out_ch, kernel_size, padding=pad, dilation=dilation))
        self.chomp2, self.act2, self.drop2 = Chomp1d(pad), nn.ReLU(), nn.Dropout(dropout)
        self.down = nn.Conv1d(in_ch, out_ch, 1) if in_ch != out_ch else nn.Identity()
        self.act = nn.ReLU()

    def forward(self, x):
        out = self.drop1(self.act1(self.chomp1(self.conv1(x))))
        out = self.drop2(self.act2(self.chomp2(self.conv2(out))))
        return self.act(out + self.down(x))


class TCN(nn.Module):
    def __init__(self, n_levels=7, n_channels=32, kernel_size=3, dropout=0.1, pooling="last",
                 n_classes=1):
        super().__init__()
        blocks, in_ch = [], 1
        for i in range(n_levels):
            blocks.append(TemporalBlock(in_ch, n_channels, kernel_size, dilation=2 ** i,
                                        dropout=dropout))
            in_ch = n_channels
        self.network = nn.Sequential(*blocks)
        self.pooling = pooling
        self.head = nn.Linear(n_channels, n_classes)
        self.n_classes = n_classes

    def forward(self, x):
        h = self.network(x)
        h = h[:, :, -1] if self.pooling == "last" else h.mean(dim=-1)
        out = self.head(h)
        return out.squeeze(-1) if self.n_classes == 1 else out


NN_REGISTRY = {
    "CNN1D": dict(cls=CNN1D, arch_keys=["n_filters", "kernel_size", "n_blocks", "dropout"]),
    "TCN": dict(cls=TCN, arch_keys=["n_levels", "n_channels", "kernel_size", "dropout", "pooling"]),
}


def build_nn_mc(name: str, params: dict, n_classes: int) -> nn.Module:
    """Build a network with n_classes outputs (n_classes=1 keeps the binary head)."""
    reg = NN_REGISTRY[name]
    kw = {k: params[k] for k in reg["arch_keys"] if k in params}
    kw["n_classes"] = n_classes
    return reg["cls"](**kw)


def build_nn(name: str, params: dict) -> nn.Module:
    reg = NN_REGISTRY[name]
    return reg["cls"](**{k: params[k] for k in reg["arch_keys"] if k in params})


# ---------------------------------------------------------------------- training
def set_seed(seed: int):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)


def make_loader(X, y, batch_size, shuffle, seed=None, n_classes=1):
    y_t = (torch.from_numpy(np.asarray(y)).float() if n_classes == 1
           else torch.from_numpy(np.asarray(y)).long())
    ds = TensorDataset(torch.from_numpy(np.ascontiguousarray(X[:, None, :])).float(), y_t)
    g = None
    if shuffle:
        g = torch.Generator(); g.manual_seed(0 if seed is None else int(seed))
    return DataLoader(ds, batch_size=batch_size, shuffle=shuffle, generator=g)


@torch.no_grad()
def eval_loss(model, loader, crit):
    model.eval()
    tot, correct, n = 0.0, 0, 0
    for xb, yb in loader:
        xb, yb = xb.to(DEVICE), yb.to(DEVICE)
        logits = model(xb)
        tot += crit(logits, yb).item() * len(yb)
        if logits.dim() == 1:
            correct += ((logits > 0).float() == yb).sum().item()
        else:
            correct += (logits.argmax(1) == yb).sum().item()
        n += len(yb)
    return tot / n, correct / n


@torch.no_grad()
def predict_proba_nn(model, X, batch_size=256) -> np.ndarray:
    """Binary: probability of class 1, shape [n]. Multi-class: softmax, shape [n, C]."""
    model.eval()
    out = []
    for i in range(0, len(X), batch_size):
        xb = torch.from_numpy(np.ascontiguousarray(X[i:i + batch_size, None, :])).float().to(DEVICE)
        logits = model(xb)
        out.append((torch.sigmoid(logits) if logits.dim() == 1
                    else torch.softmax(logits, dim=1)).cpu().numpy())
    return np.concatenate(out)


def train_nn(name, params, data, seed, max_epochs, patience, batch_size=None, verbose=False,
             n_classes=1, class_weights=None, pos_weight=None):
    set_seed(seed)
    batch_size = batch_size or BATCH
    Xa, ya, Xb, yb = data
    model = build_nn_mc(name, params, n_classes).to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=params.get("lr", 1e-3),
                           weight_decay=params.get("weight_decay", 0.0))
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5,
                                                       patience=max(2, patience // 3))
    if n_classes == 1:
        pw = None if pos_weight is None else torch.tensor([pos_weight], dtype=torch.float)
        crit = nn.BCEWithLogitsLoss(pos_weight=pw)
    else:
        w = None if class_weights is None else torch.tensor(class_weights, dtype=torch.float)
        crit = nn.CrossEntropyLoss(weight=w)
    tl = make_loader(Xa, ya, batch_size, True, seed=seed, n_classes=n_classes)
    vl = make_loader(Xb, yb, 256, False, n_classes=n_classes)
    hist = dict(train_loss=[], val_loss=[], train_acc=[], val_acc=[], lr=[])
    best_loss, best_state, best_epoch, bad = float("inf"), None, 0, 0
    t0 = time.perf_counter()
    for ep in range(max_epochs):
        model.train()
        tot, correct, n = 0.0, 0, 0
        for xb_, yb_ in tl:
            xb_, yb_ = xb_.to(DEVICE), yb_.to(DEVICE)
            opt.zero_grad()
            logits = model(xb_)
            loss = crit(logits, yb_)
            loss.backward()
            opt.step()
            tot += loss.item() * len(yb_)
            if logits.dim() == 1:
                correct += ((logits > 0).float() == yb_).sum().item()
            else:
                correct += (logits.argmax(1) == yb_).sum().item()
            n += len(yb_)
        va_loss, va_acc = eval_loss(model, vl, crit)
        hist["train_loss"].append(tot / n); hist["train_acc"].append(correct / n)
        hist["val_loss"].append(va_loss); hist["val_acc"].append(va_acc)
        hist["lr"].append(opt.param_groups[0]["lr"])
        sched.step(va_loss)
        if verbose:
            print(f"  ep {ep+1:3d} tr {tot/n:.4f}/{correct/n:.3f} va {va_loss:.4f}/{va_acc:.3f}",
                  flush=True)
        if va_loss < best_loss - 1e-4:
            best_loss, best_epoch, bad = va_loss, ep, 0
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    train_time = time.perf_counter() - t0
    model.load_state_dict(best_state)
    n_ep = ep + 1
    info = dict(train_time_s=train_time, best_epoch=best_epoch + 1, n_epochs_run=n_ep,
                s_per_epoch=train_time / n_ep, best_val_loss=best_loss)
    return model, hist, info


# --------------------------------------------------------------- statistics
def bootstrap_ci(y, probs_by_seed, metric_fn, n_boot=10000, seed=0, alpha=0.05):
    """Percentile bootstrap over test samples, averaging the metric over seeds.

    y: [n] labels; probs_by_seed: list of [n] arrays.
    """
    rng = np.random.RandomState(seed)
    n = len(y)
    vals = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.randint(0, n, n)
        yy = y[idx]
        if yy.min() == yy.max():          # degenerate resample
            vals[b] = np.nan
            continue
        ms = [metric_fn(yy, p[idx]) for p in probs_by_seed]
        vals[b] = float(np.mean(ms))
    lo, hi = np.nanpercentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi), vals


def paired_bootstrap_delta(y, probs_a, probs_b, metric_fn, n_boot=10000, seed=0, alpha=0.05):
    """Paired bootstrap of metric(a) - metric(b) over the same resampled indices."""
    rng = np.random.RandomState(seed)
    n = len(y)
    d = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.randint(0, n, n)
        yy = y[idx]
        if yy.min() == yy.max():
            d[i] = np.nan
            continue
        d[i] = metric_fn(yy, probs_a[idx]) - metric_fn(yy, probs_b[idx])
    lo, hi = np.nanpercentile(d, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    # two-sided bootstrap p-value: 2 * min(P(d<=0), P(d>=0))
    dd = d[~np.isnan(d)]
    p = 2 * min((dd <= 0).mean(), (dd >= 0).mean())
    return float(lo), float(hi), float(min(p, 1.0)), float(np.mean(dd))


def nll_binary(y, p, eps=1e-12):
    p = np.clip(p, eps, 1 - eps)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def brier_binary(y, p):
    return float(np.mean((p - y) ** 2))


def ece_binary(y, p, n_bins=15):
    """Expected calibration error with equal-width bins; returns (ECE, bin table)."""
    y = np.asarray(y); p = np.asarray(p)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    rows, ece = [], 0.0
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        m = (p >= lo) & (p < hi) if i < n_bins - 1 else (p >= lo) & (p <= hi)
        if m.sum() == 0:
            rows.append(dict(bin=i, lo=lo, hi=hi, n=0, conf=np.nan, acc=np.nan))
            continue
        conf, acc, n = float(p[m].mean()), float(y[m].mean()), int(m.sum())
        ece += n / len(p) * abs(acc - conf)
        rows.append(dict(bin=i, lo=lo, hi=hi, n=n, conf=conf, acc=acc))
    return float(ece), pd.DataFrame(rows)


def logit(p, eps=1e-6):
    p = np.clip(p, eps, 1 - eps)
    return np.log(p / (1 - p))


def fit_temperature(val_y, val_p):
    """Fit T>0 minimising validation NLL (temperature scaling on logits)."""
    from scipy.optimize import minimize_scalar
    z = logit(val_p)

    def obj(logT):
        T = np.exp(logT)
        return nll_binary(val_y, 1 / (1 + np.exp(-z / T)))

    r = minimize_scalar(obj, bounds=(-3, 3), method="bounded")
    return float(np.exp(r.x)), float(r.fun)


def apply_temperature(p, T):
    return 1 / (1 + np.exp(-logit(p) / T))


def mcnemar_exact(wrong_a, wrong_b):
    from scipy.stats import binomtest
    n10 = int((wrong_a & ~wrong_b).sum())
    n01 = int((~wrong_a & wrong_b).sum())
    p = binomtest(min(n10, n01), n10 + n01, 0.5).pvalue if (n10 + n01) > 0 else 1.0
    return n10, n01, float(p)


# ------------------------------------------------------------------- configs
GRIDS_V1 = {
    "LogReg": dict(C=[0.01, 0.1, 1.0, 10.0, 100.0], penalty=["l2", "l1"]),
    "RandomForest": dict(n_estimators=[100, 300], max_depth=[None, 10, 20],
                         min_samples_leaf=[1, 3]),
    "CNN1D": dict(kernel_size=[3, 5, 7], dropout=[0.0, 0.3], lr=[1e-3, 3e-4]),
    "TCN": dict(n_levels=[5, 6, 7], kernel_size=[3, 5], dropout=[0.1, 0.3]),
}
# Extended grids: push every boundary that the round-1 optimum sat on.
GRIDS_V2 = {
    "LogReg": dict(C=[0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0], penalty=["l2", "l1"]),
    "RandomForest": dict(n_estimators=[300, 500, 800], max_depth=[None, 10, 20, 30],
                         min_samples_leaf=[1, 2, 3]),
    "CNN1D": dict(kernel_size=[3, 5, 7, 9, 11], dropout=[0.0, 0.3], lr=[1e-3, 3e-4]),
    "TCN": dict(n_levels=[6, 7, 8], kernel_size=[3, 5], dropout=[0.3, 0.5]),
}
FIXED = {
    "LogReg": {}, "RandomForest": {},
    "CNN1D": dict(n_filters=64, n_blocks=3),
    "TCN": dict(n_channels=32, lr=1e-3, pooling="last"),
}
BEST_V1 = {
    "LogReg": dict(C=100.0, penalty="l1"),
    "RandomForest": dict(n_estimators=300, max_depth=10, min_samples_leaf=1),
    "CNN1D": dict(n_filters=64, n_blocks=3, kernel_size=7, dropout=0.0, lr=1e-3),
    "TCN": dict(n_channels=32, lr=1e-3, pooling="last", n_levels=7, kernel_size=3, dropout=0.3),
}
