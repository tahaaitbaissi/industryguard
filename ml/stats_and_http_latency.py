"""Step 4 — Professor's Section 2.3:
1) Multi-seed (42-46) & group-aware TOST (recording-level block bootstrap on CWRU;
   nested seed+window bootstrap on FordA) at delta = 0.01 and 0.02 (90% CI).
2) Comparable HTTP Service Latency (FastAPI + uvicorn) for LogReg_v3, CNN1D, and MiniRocket
   under identical concurrency (1 and 4), reporting cold start, p50, and p95.
"""
import concurrent.futures
import json
import os
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
import requests
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from aeon.classification.convolution_based import MiniRocketClassifier

from ig_data import load_forda
from ig_core import CNN1D
from ig4.design import design_v3, features_v3

ROOT = Path(__file__).resolve().parent
R4_FORDA = ROOT / "outputs" / "FordA" / "round4"
R4_CWRU = ROOT / "outputs" / "CWRU" / "rotations_clean"
OUT_R4 = ROOT / "outputs" / "round4"
SEEDS = [42, 43, 44, 45, 46]


def load_preds_from_npz(path: Path):
    z = np.load(path, allow_pickle=True)
    if "probs_te" in z:
        p = z["probs_te"]
    elif "test_probs" in z:
        p = z["test_probs"]
    else:
        k = [k for k in z.keys() if "prob" in k][0]
        p = z[k]
    if p.ndim == 2 and p.shape[1] > 1:
        return p.argmax(axis=1)
    if p.ndim == 2 and p.shape[1] == 1:
        return (p[:, 0] >= 0.5).astype(int)
    if p.ndim == 1:
        return (p >= 0.5).astype(int) if p.dtype.kind == "f" else p.astype(int)
    return p


def nested_tost_forda(mA: str, mB: str, yte: np.ndarray, B: int = 4000, seed: int = 42):
    preds_A = [load_preds_from_npz(R4_FORDA / f"probs_{mA}_seed{s}.npz") for s in SEEDS]
    preds_B = [load_preds_from_npz(R4_FORDA / f"probs_{mB}_seed{s}.npz") for s in SEEDS]
    rng = np.random.default_rng(seed)
    n = len(yte)
    diffs = np.empty(B, dtype=np.float64)
    for b in range(B):
        s_idx = rng.integers(0, len(SEEDS))
        w_idx = rng.integers(0, n, size=n)
        yt = yte[w_idx]
        fA = f1_score(yt, preds_A[s_idx][w_idx], average="macro", zero_division=0)
        fB = f1_score(yt, preds_B[s_idx][w_idx], average="macro", zero_division=0)
        diffs[b] = fA - fB
    lo, hi = float(np.percentile(diffs, 5)), float(np.percentile(diffs, 95))
    delta_obs = float(np.mean([
        f1_score(yte, preds_A[i], average="macro") - f1_score(yte, preds_B[i], average="macro")
        for i in range(len(SEEDS))
    ]))
    rows = []
    for d in (0.01, 0.02):
        if lo > -d and hi < d:
            verdict = "equivalent"
        elif hi < -d or lo > d:
            verdict = "not equivalent"
        else:
            verdict = "inconclusive"
        rows.append({
            "dataset": "FordA",
            "unit": "seed (5) + window (1320)",
            "pair": f"{mA} vs {mB}",
            "delta_margin": d,
            "diff_mean": delta_obs,
            "ci90_lo": lo,
            "ci90_hi": hi,
            "verdict": verdict,
        })
    return rows


def block_tost_cwru(rot: str, mA: str, mB: str, B: int = 3000, seed: int = 42):
    zA = np.load(R4_CWRU / f"probs_{mA}_rot{rot}.npz", allow_pickle=True)
    zB = np.load(R4_CWRU / f"probs_{mB}_rot{rot}.npz", allow_pickle=True)
    yte = zA["yte"]
    rte = zA["rte"]
    pA_raw = zA["probs_te"]
    pB_raw = zB["probs_te"]
    preds_A = [pA_raw[i].argmax(1) for i in range(len(pA_raw))] if pA_raw.ndim == 3 else [pA_raw.argmax(1)]
    preds_B = [pB_raw[i].argmax(1) for i in range(len(pB_raw))] if pB_raw.ndim == 3 else [pB_raw.argmax(1)]

    # Group indices by recording_id (block bootstrap)
    rec_ids = sorted(set(rte))
    rec_to_idx = {r: np.where(rte == r)[0] for r in rec_ids}
    rng = np.random.default_rng(seed)
    diffs = np.empty(B, dtype=np.float64)
    for b in range(B):
        sA = rng.integers(0, len(preds_A))
        sB = rng.integers(0, len(preds_B))
        sampled_recs = rng.choice(rec_ids, size=len(rec_ids), replace=True)
        idx = np.concatenate([rec_to_idx[r] for r in sampled_recs])
        yt = yte[idx]
        fA = f1_score(yt, preds_A[sA][idx], average="macro", zero_division=0)
        fB = f1_score(yt, preds_B[sB][idx], average="macro", zero_division=0)
        diffs[b] = fA - fB
    lo, hi = float(np.percentile(diffs, 5)), float(np.percentile(diffs, 95))
    mean_A = np.mean([f1_score(yte, p, average="macro", zero_division=0) for p in preds_A])
    mean_B = np.mean([f1_score(yte, p, average="macro", zero_division=0) for p in preds_B])
    delta_obs = float(mean_A - mean_B)
    rows = []
    for d in (0.01, 0.02):
        if lo > -d and hi < d:
            verdict = "equivalent"
        elif hi < -d or lo > d:
            verdict = "not equivalent"
        else:
            verdict = "inconclusive"
        rows.append({
            "dataset": f"CWRU[{rot}]",
            "unit": f"seeds + recording block (n_rec={len(rec_ids)})",
            "pair": f"{mA} vs {mB}",
            "delta_margin": d,
            "diff_mean": delta_obs,
            "ci90_lo": lo,
            "ci90_hi": hi,
            "verdict": verdict,
        })
    return rows


def run_tost():
    d = load_forda()
    yte = d["yte"]
    rows = []
    for mA, mB in [
        ("LogReg_v3", "RF_v3"),
        ("LogReg_v3", "CNN1D"),
        ("CNN1D", "TCN"),
        ("LogReg_v3", "MiniRocket"),
        ("LogReg_v3", "Inception1D"),
    ]:
        rows.extend(nested_tost_forda(mA, mB, yte))

    for rot in ("0.007", "0.014", "0.021"):
        for mA, mB in [
            ("LogReg_v3", "CNN1D"),
            ("LogReg_v3", "MiniRocket"),
            ("CNN1D", "MiniRocket"),
            ("CNN1D", "TCN_mean"),
        ]:
            rows.extend(block_tost_cwru(rot, mA, mB))

    df = pd.DataFrame(rows)
    df.to_csv(OUT_R4 / "tost_multiseed_group.csv", index=False)
    print("=== MULTI-SEED & GROUP-AWARE TOST ===")
    print(df.to_string(index=False))
    return df


# --------------------------------------------------------------------- HTTP Latency
SERVE_CODE = r'''
import os, time, joblib
import numpy as np
import torch
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
STATE = {}

class Req(BaseModel):
    window: list[float]

@app.on_event("startup")
def _load():
    from pathlib import Path
    import sys
    sys.path.insert(0, os.environ["IG_ROOT"])
    from ig_data import load_forda
    from ig_core import CNN1D
    from ig4.design import design_v3, features_v3
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from aeon.classification.convolution_based import MiniRocketClassifier

    t0 = time.perf_counter()
    d = load_forda()
    Xtr, ytr = d["Xtr"], d["ytr"]
    spec = design_v3(Xtr, ytr, n_bands=16)
    lr = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(C=1.0, max_iter=2000))])
    lr.fit(features_v3(Xtr, spec), ytr)
    cnn = CNN1D(64, 11, 3, 0.3, n_classes=1).eval()
    mr = MiniRocketClassifier(n_kernels=10000, random_state=42)
    mr.fit(Xtr[:, None, :], ytr)
    STATE.update(spec=spec, features_v3=features_v3, lr=lr, cnn=cnn, mr=mr, init_ms=(time.perf_counter()-t0)*1000)

@app.get("/health")
def health():
    return {"ok": True, "init_ms": STATE.get("init_ms")}

@app.post("/predict/{model_name}")
def predict(model_name: str, req: Req):
    x = np.asarray(req.window, dtype=np.float32).reshape(1, -1)
    x = (x - x.mean(axis=1, keepdims=True)) / (x.std(axis=1, keepdims=True) + 1e-8)
    if model_name == "logreg_v3":
        F = STATE["features_v3"](x, STATE["spec"])
        p = float(STATE["lr"].predict_proba(F)[0, 1])
    elif model_name == "cnn1d":
        with torch.no_grad():
            p = float(torch.sigmoid(STATE["cnn"](torch.from_numpy(x[:, None, :]))).item())
    elif model_name == "minirocket":
        p = float(STATE["mr"].predict_proba(x[:, None, :])[0, 1])
    else:
        return {"error": "unknown"}
    return {"model": model_name, "prob": p}
'''


def run_http_latency():
    srv_file = ROOT / "outputs" / "round4" / "_bench_srv.py"
    srv_file.write_text(SERVE_CODE, encoding="utf-8")
    env = dict(os.environ, IG_ROOT=str(ROOT), OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "_bench_srv:app", "--host", "127.0.0.1", "--port", "8199", "--log-level", "warning"],
        cwd=str(srv_file.parent),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        for _ in range(60):
            try:
                r = requests.get("http://127.0.0.1:8199/health", timeout=1.0)
                if r.status_code == 200:
                    break
            except Exception:
                time.sleep(0.5)
        else:
            raise RuntimeError("Benchmark server failed to start")

        d = load_forda()
        windows = [d["Xte"][i].tolist() for i in range(200)]
        rows = []
        sess = requests.Session()
        for model_name in ("logreg_v3", "cnn1d", "minirocket"):
            url = f"http://127.0.0.1:8199/predict/{model_name}"
            # Warmup
            for i in range(30):
                sess.post(url, json={"window": windows[i % len(windows)]}, timeout=10)
            for conc in (1, 4):
                lats = []
                n_req = 200
                if conc == 1:
                    for i in range(n_req):
                        t0 = time.perf_counter()
                        resp = sess.post(url, json={"window": windows[i % len(windows)]}, timeout=10)
                        assert resp.status_code == 200
                        lats.append((time.perf_counter() - t0) * 1000.0)
                else:
                    def one_call(idx):
                        t0 = time.perf_counter()
                        resp = requests.post(url, json={"window": windows[idx % len(windows)]}, timeout=10)
                        assert resp.status_code == 200
                        return (time.perf_counter() - t0) * 1000.0
                    with concurrent.futures.ThreadPoolExecutor(max_workers=conc) as ex:
                        lats = list(ex.map(one_call, range(n_req)))
                rows.append({
                    "model": model_name,
                    "concurrency": conc,
                    "n_requests": n_req,
                    "p50_ms": float(np.percentile(lats, 50)),
                    "p95_ms": float(np.percentile(lats, 95)),
                    "p99_ms": float(np.percentile(lats, 99)),
                })
        df_lat = pd.DataFrame(rows)
        df_lat.to_csv(OUT_R4 / "http_latency_comparable.csv", index=False)
        print("\n=== COMPARABLE HTTP LATENCY (LogReg_v3 vs CNN1D vs MiniRocket) ===")
        print(df_lat.to_string(index=False))
        return df_lat
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        srv_file.unlink(missing_ok=True)


if __name__ == "__main__":
    run_tost()
    run_http_latency()

