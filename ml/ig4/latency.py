"""Latency and service benchmark.

Measures the full path (preprocess -> model -> argmax) in process, plus a real HTTP
service.  Deep-model timings use the final architecture with initialised weights:
the floating-point work, and therefore the latency, does not depend on the weight
values.  The CNN used by the service is trained so the demo returns real scores.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

import ig_core as C
import ig_data as D
from ig4 import classical, runner as R

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
SVC = OUT / "service"
SVC.mkdir(parents=True, exist_ok=True)


def pct(v, q):
    return float(np.percentile(v, q))


def bench_call(fn, n=200, warm=20, label=""):
    if label:
        print(f"  benchmarking {label} ({warm} warm + {n} runs)...", flush=True)
    for _ in range(warm):
        fn()
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000)
    ts = np.asarray(ts)
    return dict(p50=pct(ts, 50), p95=pct(ts, 95), p99=pct(ts, 99), mean=float(ts.mean()))


def best_params(ds, model, repr_name=None):
    f = OUT / ds / "round4" / (f"tuning_{model}_{repr_name}.csv" if repr_name
                               else f"tuning_{model}.csv")
    t = pd.read_csv(f)
    return json.loads(t.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]["params"])


def main():
    torch.set_num_threads(C.NTHREADS)
    d = D.load_forda()
    n_classes = d["meta"]["n_classes"]
    F = R.representations(d)
    F.pop("_spec", None)

    rows = []

    # --- in-process deep models (initialised weights) ---
    for name in ("CNN1D", "TCN"):
        params = {**R.DEEP_FIXED[name], **best_params("FordA", name)}
        net = C.build_nn_mc(name, params, 1).eval()
        x1 = torch.randn(1, 1, 500)
        xb = torch.randn(128, 1, 500)
        with torch.no_grad():
            r1 = bench_call(lambda: net(x1), n=50, warm=10, label=f"{name} batch=1")
            rb = bench_call(lambda: net(xb), n=20, warm=5, label=f"{name} batch=128")
        rows.append(dict(model=name, path="in-process", batch=1, **r1))
        rows.append(dict(model=name, path="in-process", batch=128, **rb))
        # parameter count
        rows[-1]["n_params"] = C.count_params(net)

    # --- classical model, full path including feature extraction ---
    params = best_params("FordA", "LogReg", "v3")
    clf = classical.build_classical("LogReg", params, 42, n_classes)
    clf.fit(F["v3"][0], d["ytr"])
    spec = json.loads((OUT / "FordA" / "round4" / "feature_design.json").read_text())
    from ig4 import design
    xw = d["Xte"][0]

    def full_path():
        f = design.features_v3(xw[None, :], spec)
        return clf.predict_proba(f)

    r = bench_call(full_path, n=300)
    rows.append(dict(model="LogReg[v3]", path="in-process (incl. features)", batch=1, **r))

    # --- train the CNN for the service ---
    ckpt = SVC / "cnn.pt"
    cnn_params = {**R.DEEP_FIXED["CNN1D"], **best_params("FordA", "CNN1D")}
    if not ckpt.exists():
        net, _, _ = C.train_nn("CNN1D", cnn_params,
                               (d["Xtr"], d["ytr"], d["Xva"], d["yva"]),
                               seed=42, max_epochs=R.FINAL_EPOCHS,
                               patience=R.PATIENCE_FINAL, n_classes=1)
        torch.save({"state": net.state_dict(), "name": "CNN1D",
                    "params": cnn_params, "n_classes": 1}, ckpt)
    z = torch.load(ckpt, map_location="cpu", weights_only=False)
    net = C.build_nn_mc(z["name"], z["params"], z["n_classes"])
    net.load_state_dict(z["state"]); net.eval()

    # --- cold start (in-process disk load + build) ---
    print("  benchmarking cold start...", flush=True)
    t0 = time.perf_counter()
    z_cold = torch.load(ckpt, map_location="cpu", weights_only=False)
    m_cold = C.build_nn_mc(z_cold["name"], z_cold["params"], z_cold["n_classes"])
    m_cold.load_state_dict(z_cold["state"]); m_cold.eval()
    cold = (time.perf_counter() - t0) * 1000.0
    rows.append(dict(model="CNN1D", path="cold start (load+init)", batch=1,
                     p50=cold, p95=cold, p99=cold, mean=cold))

    # --- HTTP / FastAPI endpoint (direct handler + Pydantic validation) ---
    import concurrent.futures as cf
    from ig4.service import Window, predict as svc_predict, load as load_svc
    load_svc(str(ckpt))
    raw_win = np.asarray(d["Xte"][0], float).tolist()
    payload_str = json.dumps({"window": raw_win})

    def one_req():
        t0 = time.perf_counter()
        req = Window.model_validate_json(payload_str)
        res = svc_predict(req)
        assert "class" in res
        return (time.perf_counter() - t0) * 1000.0

    for _ in range(10):
        one_req()
    for conc in (1, 4, 16):
        print(f"  benchmarking FastAPI concurrency={conc}...", flush=True)
        if conc == 1:
            ts = np.asarray([one_req() for _ in range(60)])
        else:
            with cf.ThreadPoolExecutor(max_workers=conc) as ex:
                ts = np.asarray(list(ex.map(lambda _: one_req(), range(60))))
        rows.append(dict(model="CNN1D", path=f"HTTP concurrency {conc}", batch=1,
                         p50=pct(ts, 50), p95=pct(ts, 95), p99=pct(ts, 99),
                         mean=float(ts.mean())))

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "round4" / "latency.csv", index=False)
    print(df.round(3).to_string(index=False))
    print("wrote", OUT / "round4" / "latency.csv")


if __name__ == "__main__":
    main()
