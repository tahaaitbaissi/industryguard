"""Resumable full-run for IndustryGuard Etape 1 — mirrors IndustryGuard_Etape1.ipynb exactly.
Protocol: same split (seed 42), same grids, same budgets, test used once in run_final.
Checkpoints: tuning_TCN.csv appended per trial; final per-seed JSONs allow resume.
Run with: .\.venv\Scripts\python.exe run_resume.py
"""
import os, sys, time, json, random, itertools, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import sklearn, scipy
from scipy.stats import skew, kurtosis, binomtest
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.model_selection import train_test_split, learning_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, roc_curve, confusion_matrix, ConfusionMatrixDisplay)

warnings.filterwarnings("ignore", category=UserWarning)
sns.set_theme(context="notebook", style="whitegrid")

RUN_MODE = "full"
PROFILES = {
    "fast": dict(max_epochs_tune=3,  max_epochs_final=5,   patience=3,  n_trials_nn=2, n_trials_rf=2,    final_seeds=[0]),
    "full": dict(max_epochs_tune=40, max_epochs_final=100, patience=12, n_trials_nn=6, n_trials_rf=None, final_seeds=[0, 1, 2]),
}
P = PROFILES[RUN_MODE]
CFG = dict(seed=42, val_size=0.20, batch_size=64,
           num_threads=min(8, os.cpu_count() or 4),
           data_dir=Path("data"), out_dir=Path("outputs"))
CFG["fig_dir"] = CFG["out_dir"] / "figs"
for d in (CFG["data_dir"], CFG["out_dir"], CFG["fig_dir"]):
    d.mkdir(parents=True, exist_ok=True)
DEVICE = torch.device("cpu")
torch.set_num_threads(CFG["num_threads"])

def set_seed(seed: int) -> None:
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
set_seed(CFG["seed"])
ENV = dict(python="3.15", run_mode=RUN_MODE, profile={k:(list(v) if isinstance(v,list) else v) for k,v in P.items()},
           seed=CFG["seed"], num_threads=CFG["num_threads"],
           numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__,
           sklearn=sklearn.__version__, torch=torch.__version__)
with open(CFG["out_dir"] / "env.json", "w") as f:
    json.dump(ENV, f, indent=2, default=str)
print(json.dumps(ENV, indent=2), flush=True)

# ---- data ----
def read_ucr_tsv(path: Path):
    arr = pd.read_csv(path, sep="\t", header=None).to_numpy(dtype=np.float32)
    return arr[:, 1:], arr[:, 0].astype(int)
X_train_full, y_raw_train = read_ucr_tsv(CFG["data_dir"] / "FordA_TRAIN.tsv")
X_test, y_raw_test = read_ucr_tsv(CFG["data_dir"] / "FordA_TEST.tsv")
assert X_train_full.shape == (3601, 500) and X_test.shape == (1320, 500)
assert set(np.unique(y_raw_train)) == {-1, 1} and set(np.unique(y_raw_test)) == {-1, 1}
y_train_full = (y_raw_train == 1).astype(int)
y_test = (y_raw_test == 1).astype(int)
SEQ_LEN = 500
print(f"train: {X_train_full.shape} test: {X_test.shape}", flush=True)

# ---- EDA quick numbers (for logs) ----
print(pd.Series(y_train_full).value_counts().sort_index().to_dict(), pd.Series(y_test).value_counts().sort_index().to_dict(), flush=True)
pm, ps = X_train_full.mean(axis=1), X_train_full.std(axis=1)
print(f"per-series mean [{pm.min():.3f},{pm.max():.3f}] std [{ps.min():.3f},{ps.max():.3f}] NaN {int(np.isnan(X_train_full).sum())}", flush=True)

# ---- split (reuse saved if present) ----
sp = CFG["out_dir"] / "split_indices.npz"
if sp.exists():
    z = np.load(sp); tr_idx, va_idx = z["train"], z["val"]
    print(f"loaded split_indices.npz: train {len(tr_idx)} val {len(va_idx)}", flush=True)
else:
    idx_all = np.arange(len(X_train_full))
    tr_idx, va_idx = train_test_split(idx_all, test_size=CFG["val_size"], stratify=y_train_full, random_state=CFG["seed"], shuffle=True)
    tr_idx, va_idx = np.sort(tr_idx), np.sort(va_idx)
    np.savez(sp, train=tr_idx, val=va_idx)
X_tr, y_tr = X_train_full[tr_idx], y_train_full[tr_idx]
X_va, y_va = X_train_full[va_idx], y_train_full[va_idx]
X_te, y_te = X_test, y_test
assert set(tr_idx).isdisjoint(set(va_idx))

# ---- features ----
FEATURE_NAMES = (["max","min","ptp","rms","skew","kurtosis","zero_crossings","mean_abs_diff",
                  "std_diff","autocorr_lag1","spectral_centroid"]
                 + [f"q{p}" for p in (5,25,50,75,95)] + [f"band_energy_{i}" for i in range(8)])
def extract_features(X: np.ndarray) -> np.ndarray:
    X = X.astype(np.float64)
    spec = np.abs(np.fft.rfft(X, axis=1))
    bands = np.array_split(spec[:, 1:], 8, axis=1)
    band_energy = np.stack([(b**2).sum(axis=1) for b in bands], axis=1)
    band_energy = band_energy / (band_energy.sum(axis=1, keepdims=True) + 1e-12)
    centroid = (spec * np.arange(spec.shape[1])).sum(axis=1) / (spec.sum(axis=1) + 1e-12)
    zero_cross = (np.diff(np.signbit(X).astype(np.int8), axis=1) != 0).sum(axis=1)
    d = np.diff(X, axis=1)
    xc = X - X.mean(axis=1, keepdims=True)
    ac1 = (xc[:, :-1] * xc[:, 1:]).sum(axis=1) / ((xc**2).sum(axis=1) + 1e-12)
    q = np.percentile(X, [5,25,50,75,95], axis=1).T
    cols = [X.max(axis=1), X.min(axis=1), X.max(axis=1)-X.min(axis=1), np.sqrt((X**2).mean(axis=1)),
            skew(X, axis=1), kurtosis(X, axis=1), zero_cross, np.abs(d).mean(axis=1), d.std(axis=1), ac1, centroid]
    return np.column_stack(cols + [q, band_energy]).astype(np.float32)
F_tr, F_va = extract_features(X_tr), extract_features(X_va)
F_te = extract_features(X_te)
print("features:", F_tr.shape, flush=True)

# ---- metrics helpers ----
def classification_metrics(y_true, y_prob, thr=0.5) -> dict:
    y_pred = (np.asarray(y_prob) >= thr).astype(int)
    return dict(accuracy=accuracy_score(y_true, y_pred),
                precision=precision_score(y_true, y_pred, average="macro", zero_division=0),
                recall=recall_score(y_true, y_pred, average="macro", zero_division=0),
                f1_macro=f1_score(y_true, y_pred, average="macro", zero_division=0),
                roc_auc=roc_auc_score(y_true, y_prob))
def measure_inference(predict_fn, X, n_rep=5, n_single=30) -> dict:
    predict_fn(X[:8])
    times = []
    for _ in range(n_rep):
        t0 = time.perf_counter(); predict_fn(X); times.append(time.perf_counter()-t0)
    singles = []
    for i in range(n_single):
        t0 = time.perf_counter(); predict_fn(X[i:i+1]); singles.append(time.perf_counter()-t0)
    return dict(infer_ms_per_sample_batch=1000*float(np.median(times))/len(X),
                infer_ms_single_p50=1000*float(np.median(singles)),
                infer_ms_single_p95=1000*float(np.percentile(singles, 95)))
def count_params(model) -> int:
    return int(sum(p.numel() for p in model.parameters() if p.requires_grad))

# ---- classical ----
SKLEARN_GE_18 = tuple(int(x) for x in sklearn.__version__.split(".")[:2]) >= (1, 8)
def _logreg_kwargs(params: dict) -> dict:
    p = dict(params); pen = p.pop("penalty", "l2")
    if SKLEARN_GE_18: p["l1_ratio"] = 1.0 if pen == "l1" else 0.0
    else: p["penalty"] = pen
    return p
def make_sklearn(name: str, params: dict, seed: int) -> Pipeline:
    if name == "LogReg":
        clf = LogisticRegression(solver="liblinear", max_iter=2000, random_state=seed, **_logreg_kwargs(params))
    elif name == "RandomForest":
        clf = RandomForestClassifier(random_state=seed, n_jobs=-1, **params)
    else: raise ValueError(name)
    return Pipeline([("scaler", StandardScaler()), ("clf", clf)])

# ---- NN ----
class CNN1D(nn.Module):
    def __init__(self, n_filters=64, kernel_size=3, n_blocks=3, dropout=0.0):
        super().__init__()
        layers, in_ch = [], 1
        for _ in range(n_blocks):
            layers += [nn.Conv1d(in_ch, n_filters, kernel_size, padding=kernel_size//2),
                       nn.BatchNorm1d(n_filters), nn.ReLU()]
            in_ch = n_filters
        self.features = nn.Sequential(*layers); self.drop = nn.Dropout(dropout); self.head = nn.Linear(n_filters, 1)
    def forward(self, x):
        return self.head(self.drop(self.features(x).mean(dim=-1))).squeeze(-1)
def tcn_receptive_field(kernel_size: int, n_levels: int) -> int:
    return 1 + 2*(kernel_size-1)*(2**n_levels - 1)
class Chomp1d(nn.Module):
    def __init__(self, chomp: int): super().__init__(); self.chomp = chomp
    def forward(self, x): return x[:, :, :-self.chomp].contiguous() if self.chomp > 0 else x
class TemporalBlock(nn.Module):
    def __init__(self, in_ch, out_ch, kernel_size, dilation, dropout):
        super().__init__()
        pad = (kernel_size-1)*dilation
        try: wn = nn.utils.parametrizations.weight_norm
        except Exception: wn = nn.utils.weight_norm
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
    def __init__(self, n_levels=7, n_channels=32, kernel_size=3, dropout=0.1, pooling="last"):
        super().__init__()
        blocks, in_ch = [], 1
        for i in range(n_levels):
            blocks.append(TemporalBlock(in_ch, n_channels, kernel_size, dilation=2**i, dropout=dropout)); in_ch = n_channels
        self.network = nn.Sequential(*blocks); self.pooling = pooling; self.head = nn.Linear(n_channels, 1)
    def forward(self, x):
        h = self.network(x)
        h = h[:, :, -1] if self.pooling == "last" else h.mean(dim=-1)
        return self.head(h).squeeze(-1)
NN_REGISTRY = {"CNN1D": dict(cls=CNN1D, arch_keys=["n_filters","kernel_size","n_blocks","dropout"]),
               "TCN": dict(cls=TCN, arch_keys=["n_levels","n_channels","kernel_size","dropout","pooling"])}
def build_nn(name: str, params: dict) -> nn.Module:
    reg = NN_REGISTRY[name]
    return reg["cls"](**{k: params[k] for k in reg["arch_keys"] if k in params})

def make_loader(X, y, batch_size, shuffle, seed=None):
    ds = TensorDataset(torch.from_numpy(np.ascontiguousarray(X[:, None, :])).float(), torch.from_numpy(np.asarray(y)).float())
    g = None
    if shuffle:
        g = torch.Generator(); g.manual_seed(0 if seed is None else int(seed))
    return DataLoader(ds, batch_size=batch_size, shuffle=shuffle, generator=g)
@torch.no_grad()
def eval_loss(model, loader, crit):
    model.eval(); tot, correct, n = 0.0, 0, 0
    for xb, yb in loader:
        xb, yb = xb.to(DEVICE), yb.to(DEVICE)
        logits = model(xb); tot += crit(logits, yb).item()*len(yb)
        correct += ((logits > 0).float() == yb).sum().item(); n += len(yb)
    return tot/n, correct/n
@torch.no_grad()
def predict_proba_nn(model, X, batch_size=256) -> np.ndarray:
    model.eval(); out = []
    for i in range(0, len(X), batch_size):
        xb = torch.from_numpy(np.ascontiguousarray(X[i:i+batch_size, None, :])).float().to(DEVICE)
        out.append(torch.sigmoid(model(xb)).cpu().numpy())
    return np.concatenate(out)
def train_nn(name, params, data, seed, max_epochs, patience, batch_size=None, verbose=False):
    set_seed(seed); batch_size = batch_size or CFG["batch_size"]
    Xa, ya, Xb, yb = data
    model = build_nn(name, params).to(DEVICE)
    opt = torch.optim.Adam(model.parameters(), lr=params.get("lr", 1e-3), weight_decay=params.get("weight_decay", 0.0))
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5, patience=max(2, patience//3))
    crit = nn.BCEWithLogitsLoss()
    tl = make_loader(Xa, ya, batch_size, True, seed); vl = make_loader(Xb, yb, 256, False)
    hist = dict(train_loss=[], val_loss=[], train_acc=[], val_acc=[], lr=[])
    best_loss, best_state, best_epoch, bad = float("inf"), None, 0, 0
    t0 = time.perf_counter()
    for ep in range(max_epochs):
        model.train(); tot, correct, n = 0.0, 0, 0
        for xb_, yb_ in tl:
            xb_, yb_ = xb_.to(DEVICE), yb_.to(DEVICE)
            opt.zero_grad(); logits = model(xb_); loss = crit(logits, yb_); loss.backward(); opt.step()
            tot += loss.item()*len(yb_); correct += ((logits > 0).float() == yb_).sum().item(); n += len(yb_)
        va_loss, va_acc = eval_loss(model, vl, crit)
        hist["train_loss"].append(tot/n); hist["train_acc"].append(correct/n)
        hist["val_loss"].append(va_loss); hist["val_acc"].append(va_acc); hist["lr"].append(opt.param_groups[0]["lr"])
        sched.step(va_loss)
        if va_loss < best_loss - 1e-4:
            best_loss, best_epoch, bad = va_loss, ep, 0
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience: break
    train_time = time.perf_counter()-t0
    model.load_state_dict(best_state)
    return model, hist, dict(train_time_s=train_time, best_epoch=best_epoch+1, n_epochs_run=ep+1)

GRIDS = {"LogReg": dict(C=[0.01,0.1,1.0,10.0,100.0], penalty=["l2","l1"]),
         "RandomForest": dict(n_estimators=[100,300], max_depth=[None,10,20], min_samples_leaf=[1,3]),
         "CNN1D": dict(kernel_size=[3,5,7], dropout=[0.0,0.3], lr=[1e-3,3e-4]),
         "TCN": dict(n_levels=[5,6,7], kernel_size=[3,5], dropout=[0.1,0.3])}
FIXED = {"LogReg": {}, "RandomForest": {},
         "CNN1D": dict(n_filters=64, n_blocks=3),
         "TCN": dict(n_channels=32, lr=1e-3, pooling="last")}
def sample_configs(grid: dict, n_trials, seed: int):
    keys = list(grid); combos = [dict(zip(keys, v)) for v in itertools.product(*grid.values())]
    if n_trials is None or n_trials >= len(combos): return combos
    rng = np.random.RandomState(seed)
    return [combos[i] for i in rng.choice(len(combos), n_trials, replace=False)]

def best_from_csv(name):
    df = pd.read_csv(CFG["out_dir"] / f"tuning_{name}.csv")
    df = df.sort_values(["val_f1_macro","val_roc_auc"], ascending=False).reset_index(drop=True)
    row = df.loc[0]
    cfg = {}
    for k in GRIDS[name]:
        v = row[k]
        if name=="RandomForest" and k=="max_depth" and pd.isna(v): cfg[k]=None
        elif k=="max_depth" and name=="RandomForest": cfg[k]=int(v)
        elif k in ("n_estimators","n_levels","kernel_size"): cfg[k]=int(v)
        elif k in ("dropout","lr","C"): cfg[k]=float(v)
        elif k=="penalty" or k=="min_samples_leaf":
            cfg[k]= str(v) if k=="penalty" else int(v)
        else: cfg[k]=v
    return {**FIXED[name], **cfg}, df

# ---- BEST from existing tuning files (no retune) ----
BEST = {}
for _n in ("LogReg","RandomForest","CNN1D"):
    p = CFG["out_dir"] / f"tuning_{_n}.csv"
    assert p.exists(), f"missing {p}, run notebook tuning first"
    b, _df = best_from_csv(_n)
    BEST[_n] = b
    print(f"BEST[{_n}] = {b}", flush=True)

# ---- TCN tuning with per-trial checkpoint ----
tcn_path = CFG["out_dir"] / "tuning_TCN.csv"
cfgs = sample_configs(GRIDS["TCN"], P["n_trials_nn"], CFG["seed"])
done = set()
if tcn_path.exists():
    try:
        exist = pd.read_csv(tcn_path)
        for _, r in exist.iterrows():
            done.add((int(r["n_levels"]), int(r["kernel_size"]), float(r["dropout"])))
        print(f"resuming TCN: {len(done)} trials already done", flush=True)
    except Exception as e:
        print("could not read tuning_TCN.csv, starting over:", e, flush=True)
        tcn_path.unlink(missing_ok=True)
for i, cfg in enumerate(cfgs):
    key = (int(cfg["n_levels"]), int(cfg["kernel_size"]), float(cfg["dropout"]))
    if key in done:
        print(f"[TCN] trial {i+1} {cfg} already done, skipping", flush=True); continue
    params = {**FIXED["TCN"], **cfg}
    model, hist, info = train_nn("TCN", params, (X_tr, y_tr, X_va, y_va), seed=CFG["seed"],
                                 max_epochs=P["max_epochs_tune"], patience=P["patience"])
    m = classification_metrics(y_va, predict_proba_nn(model, X_va))
    row = {**cfg, **{f"val_{k}": v for k, v in m.items()}, "val_loss": min(hist["val_loss"]),
           "train_time_s": info["train_time_s"], "best_epoch": info["best_epoch"]}
    print(f"[TCN] trial {i+1}: {cfg} -> val F1 {m['f1_macro']:.4f} ({info['train_time_s']:.0f}s)", flush=True)
    hdr = not tcn_path.exists()
    pd.DataFrame([row]).to_csv(tcn_path, mode="a", header=hdr, index=False)
b, _df = best_from_csv("TCN")
BEST["TCN"] = b
print(f"BEST[TCN] = {b}", flush=True)
print(pd.read_csv(tcn_path).sort_values(["val_f1_macro"], ascending=False).head().to_string(), flush=True)

# ---- final with per-seed checkpoint ----
def run_final(name):
    params = BEST[name]
    rows, keep = [], {}
    for s in P["final_seeds"]:
        ck = CFG["out_dir"] / f"final_{name}_seed{s}.json"
        if ck.exists():
            print(f"[{name}] seed {s} already done, loading {ck.name}", flush=True)
            m = json.loads(ck.read_text())
            rows.append(m)
            if not keep:
                # reload probs from npy if present
                npz = CFG["out_dir"] / f"probs_{name}_seed{s}.npy"
                probs = np.load(npz) if npz.exists() else None
                hist = None
                mp = CFG["out_dir"] / f"model_{name}_seed{s}.pt"
                model = None
                if name in NN_REGISTRY and mp.exists():
                    model = build_nn(name, params); model.load_state_dict(torch.load(mp, map_location="cpu", weights_only=True))
                elif name not in NN_REGISTRY:
                    import joblib
                    jp = CFG["out_dir"] / f"model_{name}_seed{s}.joblib"
                    if jp.exists(): model = joblib.load(jp)
                if probs is not None:
                    keep = dict(probs_test=probs, hist=hist, model=model)
            continue
        if name in NN_REGISTRY:
            model, hist, info = train_nn(name, params, (X_tr, y_tr, X_va, y_va), seed=s,
                                         max_epochs=P["max_epochs_final"], patience=P["patience"])
            predict = lambda X, m=model: predict_proba_nn(m, X)
            train_time, n_params = info["train_time_s"], count_params(model)
            extra = dict(best_epoch=info["best_epoch"])
            torch.save(model.state_dict(), CFG["out_dir"] / f"model_{name}_seed{s}.pt")
        else:
            pipe = make_sklearn(name, params, seed=s)
            t0 = time.perf_counter(); pipe.fit(F_tr, y_tr)
            train_time, n_params, hist, model, extra = time.perf_counter()-t0, float("nan"), None, pipe, {}
            import joblib as _jl
            _jl.dump(pipe, CFG["out_dir"] / f"model_{name}_seed{s}.joblib")
            predict = lambda X, p=pipe: p.predict_proba(extract_features(X))[:, 1]
        probs_te = predict(X_te)
        m = classification_metrics(y_te, probs_te)
        m.update(measure_inference(predict, X_te[:512]))
        m.update(train_time_s=train_time, n_params=(None if (isinstance(n_params,float) and np.isnan(n_params)) else int(n_params)), seed=s, **extra)
        # handle NaN for json
        for k,v in list(m.items()):
            if isinstance(v,float) and np.isnan(v): m[k]=None
        ck.write_text(json.dumps(m, indent=2))
        np.save(CFG["out_dir"] / f"probs_{name}_seed{s}.npy", probs_te)
        rows.append({**m, "n_params": (float("nan") if m["n_params"] is None else m["n_params"])})
        if not keep: keep = dict(probs_test=probs_te, hist=hist, model=model)
        print(f"[{name}] seed {s}: F1 {m['f1_macro']:.4f} | AUC {m['roc_auc']:.4f} | train {train_time:.0f}s", flush=True)
    return rows, keep

FINAL_ROWS, FINAL_KEEP = {}, {}
for _name in ("LogReg","RandomForest","CNN1D","TCN"):
    rows, keep = run_final(_name)
    FINAL_ROWS[_name] = pd.DataFrame(rows)
    FINAL_KEEP[_name] = keep

# ---- comparison table ----
METRIC_COLS = ["accuracy","precision","recall","f1_macro","roc_auc"]
COST_COLS = ["train_time_s","infer_ms_per_sample_batch","infer_ms_single_p50","infer_ms_single_p95","n_params"]
def _sd(s):
    s = pd.to_numeric(s, errors="coerce")
    return float(s.std(ddof=1)) if len(s.dropna()) > 1 else 0.0
rows_txt, rows_num = [], []
for name in ("LogReg","RandomForest","CNN1D","TCN"):
    df = FINAL_ROWS[name]
    txt, num = {"model": name}, {"model": name}
    for c in METRIC_COLS:
        v = pd.to_numeric(df[c], errors="coerce")
        txt[c] = f"{v.mean():.4f} ± {_sd(v):.4f}"; num[c] = float(v.mean())
    for c in COST_COLS:
        v = pd.to_numeric(df[c], errors="coerce")
        if v.isna().all(): txt[c]="-"; num[c]=float("nan")
        else: txt[c]=f"{v.mean():.3f} ± {_sd(v):.3f}"; num[c]=float(v.mean())
    rows_txt.append(txt); rows_num.append(num)
TABLE = pd.DataFrame(rows_txt).set_index("model")
NUM = pd.DataFrame(rows_num).set_index("model")
TABLE.to_csv(CFG["out_dir"] / "comparison_table.csv")
def df_to_md(df):
    cols=[df.index.name or "model"]+list(df.columns)
    lines=["| "+" | ".join(cols)+" |","|"+"|".join(["---"]*len(cols))+"|"]
    for idx,row in df.iterrows(): lines.append("| "+" | ".join([str(idx)]+[str(v) for v in row.values])+" |")
    return "\n".join(lines)
(CFG["out_dir"] / "comparison_table.md").write_text(df_to_md(TABLE), encoding="utf-8")
print(TABLE.to_string(), flush=True)

# ---- plots + error analysis (first seed) ----
MODELS = ["LogReg","RandomForest","CNN1D","TCN"]
probs_test = {n: np.load(CFG["out_dir"]/f"probs_{n}_seed{P['final_seeds'][0]}.npy") for n in MODELS}
PALETTE = dict(zip(MODELS, sns.color_palette("tab10", len(MODELS))))
fig, axes = plt.subplots(1, len(MODELS), figsize=(4.2*len(MODELS), 4))
for ax, name in zip(np.atleast_1d(axes), MODELS):
    pred = (probs_test[name] >= 0.5).astype(int)
    ConfusionMatrixDisplay.from_predictions(y_te, pred, ax=ax, colorbar=False, cmap="Blues", display_labels=["class 0\n(-1)","class 1\n(+1)"])
    ax.set_title(f"{name}\nF1={f1_score(y_te, pred, average='macro'):.3f}")
fig.tight_layout(); fig.savefig(CFG["fig_dir"]/"confusion_matrices.png", dpi=150, bbox_inches="tight"); plt.close(fig)
fig, ax = plt.subplots(figsize=(6,5))
for name in MODELS:
    fpr, tpr, _ = roc_curve(y_te, probs_test[name])
    ax.plot(fpr, tpr, color=PALETTE[name], label=f"{name} (AUC={roc_auc_score(y_te, probs_test[name]):.3f})")
ax.plot([0,1],[0,1],"k--",lw=1); ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate"); ax.set_title("ROC curves (test set)")
ax.legend(loc="lower right"); fig.savefig(CFG["fig_dir"]/"roc_curves.png", dpi=150, bbox_inches="tight"); plt.close(fig)
# learning curves NN need hist — rebuild quickly? use saved? skip detailed hist, plot from final training would need hist; we regenerate short hist note:
# For simplicity, plot classical learning curves + quality vs cost; NN learning curves require hist — load from last run if available else skip.
# quality vs cost
f1m=[pd.to_numeric(FINAL_ROWS[n]["f1_macro"],errors="coerce").mean() for n in MODELS]
def _sdd(n): return _sd(FINAL_ROWS[n]["f1_macro"])
f1s=[_sdd(n) for n in MODELS]
lat=[pd.to_numeric(FINAL_ROWS[n]["infer_ms_per_sample_batch"],errors="coerce").mean() for n in MODELS]
fig, axes = plt.subplots(1,3, figsize=(17,4.2))
axes[0].bar(MODELS, f1m, yerr=f1s, color=[PALETTE[n] for n in MODELS], capsize=4)
axes[0].set_ylim(max(0.0,min(f1m)-0.1),1.0); axes[0].set_title("Macro-F1 (test)")
axes[1].bar(MODELS, lat, color=[PALETTE[n] for n in MODELS]); axes[1].set_yscale("log"); axes[1].set_title("Inference time (ms / sample, batch, log scale)")
for n,x,y in zip(MODELS, lat, f1m): axes[2].scatter(x,y,color=PALETTE[n],s=90); axes[2].annotate(n,(x,y),textcoords="offset points",xytext=(6,6))
axes[2].set_xscale("log"); axes[2].set_xlabel("ms / sample (log)"); axes[2].set_ylabel("macro-F1"); axes[2].set_title("Quality vs latency trade-off")
for a in axes[:2]: a.tick_params(axis="x", rotation=20)
fig.tight_layout(); fig.savefig(CFG["fig_dir"]/"quality_vs_cost.png", dpi=150, bbox_inches="tight"); plt.close(fig)
# classical learning curves
fig, axes = plt.subplots(1,2, figsize=(11,4))
for ax, name in zip(axes, ("LogReg","RandomForest")):
    pipe = make_sklearn(name, BEST[name], CFG["seed"])
    sizes, tr_sc, va_sc = learning_curve(pipe, F_tr, y_tr, cv=3, train_sizes=np.linspace(0.1,1.0,6), scoring="f1_macro", n_jobs=1, shuffle=True, random_state=CFG["seed"])
    ax.plot(sizes, tr_sc.mean(1), "o-", label="train"); ax.plot(sizes, va_sc.mean(1), "o-", label="cross-validation")
    ax.set_title(f"{name} — macro-F1 vs training size"); ax.set_xlabel("training samples"); ax.legend()
fig.tight_layout(); fig.savefig(CFG["fig_dir"]/"learning_curves_classical.png", dpi=150, bbox_inches="tight"); plt.close(fig)

PRED = {n: (probs_test[n] >= 0.5).astype(int) for n in MODELS}
WRONG = {n: PRED[n] != y_te for n in MODELS}
rows=[]
for n in MODELS:
    from sklearn.metrics import confusion_matrix as _cm
    cm=_cm(y_te, PRED[n])
    rows.append(dict(model=n, errors=int(WRONG[n].sum()), error_rate=round(float(WRONG[n].mean()),4),
                     recall_class0=round(cm[0,0]/cm[0].sum(),4), recall_class1=round(cm[1,1]/cm[1].sum(),4),
                     class0_predicted_as_1=int(cm[0,1]), class1_predicted_as_0=int(cm[1,0])))
ERR=pd.DataFrame(rows).set_index("model"); ERR.to_csv(CFG["out_dir"]/"error_summary.csv"); print(ERR.to_string(), flush=True)
hard=np.where(np.all([WRONG[n] for n in MODELS], axis=0))[0]
print(f"samples misclassified by ALL {len(MODELS)} models: {len(hard)} ({len(hard)/len(y_te):.1%})", flush=True)
for n in MODELS:
    only=np.where(WRONG[n] & ~np.any([WRONG[m] for m in MODELS if m!=n], axis=0))[0]
    print(f"  errors made ONLY by {n}: {len(only)}", flush=True)
a,b=WRONG["CNN1D"],WRONG["TCN"]; n10,n01=int((a&~b).sum()),int((~a&b).sum())
p_mc=binomtest(min(n10,n01), n10+n01, 0.5).pvalue if (n10+n01)>0 else 1.0
print(f"McNemar CNN1D vs TCN: CNN-only={n10}, TCN-only={n01}, p={p_mc:.4f}", flush=True)
# error confidence + hard samples figs
fig, axes = plt.subplots(1, len(MODELS), figsize=(4.2*len(MODELS), 3.4))
for ax, n in zip(np.atleast_1d(axes), MODELS):
    p=probs_test[n]; conf=np.maximum(p,1-p)
    ax.hist(conf[WRONG[n]], bins=15, range=(0.5,1.0), color=PALETTE[n]); ax.set_title(f"{n}: confidence of errors"); ax.set_xlabel("max(p, 1-p)")
fig.tight_layout(); fig.savefig(CFG["fig_dir"]/"error_confidence.png", dpi=150, bbox_inches="tight"); plt.close(fig)
show=hard[:6]
if len(show):
    fig, axes = plt.subplots(2,3, figsize=(16,6), sharex=True)
    for ax,i in zip(axes.ravel(), show):
        c=int(y_te[i]); ax.plot(X_te[i], color="k", lw=1, label=f"test #{i} (true class {c})")
        ax.plot(X_tr[y_tr==0].mean(0), color="tab:red", alpha=.6, label="class 0 mean")
        ax.plot(X_tr[y_tr==1].mean(0), color="tab:blue", alpha=.6, label="class 1 mean")
        ax.legend(fontsize=7)
    fig.suptitle("Samples misclassified by all models"); fig.tight_layout()
    fig.savefig(CFG["fig_dir"]/"hard_samples.png", dpi=150, bbox_inches="tight"); plt.close(fig)
# NN learning curves from best single-seed retrain history? Need hist: retrain quickly with best_epoch? Instead load from final training history is not saved.
# To keep figs complete, do one short retrain to capture hist for first seed (same as notebook FINAL hist) — costs extra but needed for plot.
from pathlib import Path as _P
for _n in ("CNN1D","TCN"):
    _m,_h,_i=train_nn(_n, BEST[_n], (X_tr,y_tr,X_va,y_va), seed=P["final_seeds"][0], max_epochs=P["max_epochs_final"], patience=P["patience"])
fig_nn=None
# rebuild hists for plot (reuse last _h? do both)
hists={}
for _n in ("CNN1D","TCN"):
    _m,_h,_i=train_nn(_n, BEST[_n], (X_tr,y_tr,X_va,y_va), seed=P["final_seeds"][0], max_epochs=P["max_epochs_final"], patience=P["patience"])
    hists[_n]=_h
fig, axes = plt.subplots(2,2, figsize=(12,7), squeeze=False)
for j,name in enumerate(["CNN1D","TCN"]):
    h=hists[name]; ep=np.arange(1,len(h["train_loss"])+1)
    axes[0,j].plot(ep,h["train_loss"],label="train"); axes[0,j].plot(ep,h["val_loss"],label="validation")
    axes[0,j].set_title(f"{name} — loss"); axes[0,j].set_xlabel("epoch"); axes[0,j].legend()
    axes[1,j].plot(ep,h["train_acc"],label="train"); axes[1,j].plot(ep,h["val_acc"],label="validation")
    axes[1,j].set_title(f"{name} — accuracy"); axes[1,j].set_xlabel("epoch"); axes[1,j].legend()
fig.tight_layout(); fig.savefig(CFG["fig_dir"]/"learning_curves_nn.png", dpi=150, bbox_inches="tight"); plt.close(fig)

def pick_model(num: pd.DataFrame, tol=0.005) -> str:
    best=num["f1_macro"].max(); cands=num[num["f1_macro"]>=best-tol]
    return str(cands["infer_ms_per_sample_batch"].idxmin())
CHOSEN=pick_model(NUM, tol=0.005)
print("Best macro-F1:", NUM["f1_macro"].idxmax(), "| chosen:", CHOSEN, flush=True)
print(NUM[["f1_macro","roc_auc","infer_ms_per_sample_batch","train_time_s","n_params"]].round(4).to_string(), flush=True)
chosen_info=dict(chosen=CHOSEN, params={k:(int(v) if isinstance(v,(np.integer,)) else float(v) if isinstance(v,(np.floating,)) else v) for k,v in BEST[CHOSEN].items()},
                 label_map={"-1":0,"1":1}, input_length=SEQ_LEN, threshold=0.5, run_mode=RUN_MODE, seeds=P["final_seeds"])
if CHOSEN in NN_REGISTRY:
    # save first-seed model weights as chosen (same as notebook: FINAL first seed model)
    src = CFG["out_dir"]/f"model_{CHOSEN}_seed{P['final_seeds'][0]}.pt"
    import shutil; shutil.copy(src, CFG["out_dir"]/f"chosen_{CHOSEN}.pt")
else:
    import joblib, shutil
    shutil.copy(CFG["out_dir"]/f"model_{CHOSEN}_seed{P['final_seeds'][0]}.joblib", CFG["out_dir"]/f"chosen_{CHOSEN}.joblib")
with open(CFG["out_dir"]/"chosen_model.json","w") as f: json.dump(chosen_info,f,indent=2,default=str)
print("OK done", flush=True)
