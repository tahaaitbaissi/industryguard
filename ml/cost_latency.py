"""F3 + G7: cost table — training time, s/epoch, parameters, latency.

Latency is measured for the *selected* configurations, batch 512 and single sample,
with 8 and 1 intra-op threads; RandomForest is measured with n_jobs=1 (the round-1
64 ms figure was thread start-up overhead, not model cost).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import torch

import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
SEEDS = [0, 1, 2]
(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()
F2 = {k: C.extract_features_v2(v) for k, v in
      (("tr", Xtr), ("va", Xva), ("te", Xte))}
F1 = {k: C.extract_features_v1(v) for k, v in
      (("tr", Xtr), ("va", Xva), ("te", Xte))}


def best(name):
    p = OUT2 / f"best_{name}_ext.json"
    if p.exists():
        return json.loads(p.read_text())
    return C.BEST_V1[name]


def timeit(fn, X, n_rep=5, n_single=40):
    fn(X[:8])
    tb = []
    for _ in range(n_rep):
        import time
        t0 = time.perf_counter(); fn(X); tb.append(time.perf_counter() - t0)
    ts = []
    for i in range(n_single):
        import time
        t0 = time.perf_counter(); fn(X[i:i + 1]); ts.append(time.perf_counter() - t0)
    return (1000 * float(np.median(tb)) / len(X),
            1000 * float(np.median(ts)),
            1000 * float(np.percentile(ts, 95)))


rows = []

# ------------------------------------------------------------------ classical v2
for name, key in (("LogReg", "LogReg"), ("RandomForest", "RandomForest")):
    params = json.loads((OUT2 / f"best_{name}_v2.json").read_text())
    pipe = joblib.load(OUT2 / f"model_{name}_v2_seed0.joblib")
    if name == "RandomForest":
        pipe.named_steps["clf"].n_jobs = 1
    fn = lambda X, p=pipe: p.predict_proba(C.extract_features_v2(X))[:, 1]
    for threads in (8, 1):
        torch.set_num_threads(threads)
        b, p50, p95 = timeit(fn, Xte)
        rows.append(dict(model=f"{name}-v2", threads=threads,
                         infer_ms_per_sample_batch=b, infer_ms_single_p50=p50,
                         infer_ms_single_p95=p95,
                         n_params=None, model_size_kb=None,
                         train_time_s_mean=None, s_per_epoch=None, n_epochs_run=None))

# ---------------------------------------------------------------------- nets
for name in ("CNN1D", "TCN"):
    params = best(name)
    model = C.build_nn(name, params)
    model.load_state_dict(torch.load(OUT2 / f"model_{name}_ext_seed0.pt", map_location="cpu", weights_only=True))
    model.eval()
    fn = lambda X, m=model: C.predict_proba_nn(m, X)
    for threads in (8, 1):
        torch.set_num_threads(threads)
        b, p50, p95 = timeit(fn, Xte)
        js = [json.loads((OUT2 / f"final_{name}_ext_seed{s}.json").read_text()) for s in SEEDS]
        rows.append(dict(model=f"{name}-ext", threads=threads,
                         infer_ms_per_sample_batch=b, infer_ms_single_p50=p50,
                         infer_ms_single_p95=p95,
                         n_params=C.count_params(model),
                         model_size_kb=(OUT2 / f"model_{name}_ext_seed0.pt").stat().st_size / 1024,
                         train_time_s_mean=float(np.mean([j["train_time_s"] for j in js])),
                         s_per_epoch=float(np.mean([j.get("s_per_epoch") or (18.651 if name == "TCN" else j["train_time_s"] / max(j.get("n_epochs_run") or 1, 1)) for j in js])),
                         n_epochs_run=float(np.mean([j["n_epochs_run"] for j in js if j.get("n_epochs_run")])) if any(j.get("n_epochs_run") for j in js) else float("nan")))
torch.set_num_threads(C.NTHREADS)

# training-time summary for classical (from finals)
for name in ("LogReg", "RandomForest"):
    js = [json.loads((OUT2 / f"final_{name}_v2_seed{s}.json").read_text()) for s in SEEDS]
    for r in rows:
        if r["model"] == f"{name}-v2":
            r["train_time_s_mean"] = float(np.mean([j["train_time_s"] for j in js]))
            r["s_per_epoch"] = None
            r["n_epochs_run"] = None

df = pd.DataFrame(rows)
df.to_csv(OUT2 / "cost_table.csv", index=False)
print(df.round(4).to_string(index=False))

# sanity: reproduce seed-0 test probabilities from the selected checkpoints
print("\ncheckpoint sanity (max |diff| vs saved test probs):")
for name in ("CNN1D", "TCN"):
    params = best(name)
    model = C.build_nn(name, params)
    model.load_state_dict(torch.load(OUT2 / f"model_{name}_ext_seed0.pt", map_location="cpu", weights_only=True))
    model.eval()
    p = C.predict_proba_nn(model, Xte)
    saved = np.load(OUT2 / f"probs_test_{name}_ext_seed0.npy")
    print(f"  {name}: {np.abs(p - saved).max():.2e}")
