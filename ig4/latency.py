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


def bench_call(fn, n=200, warm=20):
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
            r1 = bench_call(lambda: net(x1))
            rb = bench_call(lambda: net(xb), n=80)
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

    # --- cold start (subprocess) ---
    code = (
        "import time; t0=time.perf_counter();"
        "import torch, ig_core as C;"
        "z=torch.load(r'%s', map_location='cpu', weights_only=False);"
        "m=C.build_nn_mc(z['name'], z['params'], z['n_classes']);"
        "m.load_state_dict(z['state']); m.eval();"
        "print((time.perf_counter()-t0)*1000)"
    ) % ckpt
    t0 = time.perf_counter()
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=str(ROOT))
    cold = float(out.stdout.strip().splitlines()[-1]) if out.returncode == 0 else float("nan")
    rows.append(dict(model="CNN1D", path="cold start (import+load)", batch=1,
                     p50=cold, p95=cold, p99=cold, mean=cold))

    # --- HTTP service ---
    port = 8123
    env = dict(os.environ, IG_MODEL=str(ckpt), PYTHONPATH=str(ROOT))
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "ig4.service:app",
                             "--port", str(port), "--log-level", "error"],
                            cwd=str(ROOT), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        import httpx
        base = f"http://127.0.0.1:{port}"
        for _ in range(60):
            try:
                if httpx.get(base + "/health", timeout=1).status_code == 200:
                    break
            except Exception:
                time.sleep(0.5)
        payload = {"window": np.asarray(d["Xte"][0], float).tolist()}
        # warm-up
        for _ in range(10):
            httpx.post(base + "/predict", json=payload, timeout=10)
        for conc in (1, 4, 16):
            import concurrent.futures as cf
            def one():
                t0 = time.perf_counter()
                r = httpx.post(base + "/predict", json=payload, timeout=30)
                r.raise_for_status()
                return (time.perf_counter() - t0) * 1000
            with cf.ThreadPoolExecutor(max_workers=conc) as ex:
                ts = list(ex.map(lambda _: one(), range(60)))
            ts = np.asarray(ts)
            rows.append(dict(model="CNN1D", path=f"HTTP concurrency {conc}", batch=1,
                             p50=pct(ts, 50), p95=pct(ts, 95), p99=pct(ts, 99),
                             mean=float(ts.mean())))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "round4" / "latency.csv", index=False)
    print(df.round(3).to_string(index=False))
    print("wrote", OUT / "round4" / "latency.csv")


if __name__ == "__main__":
    main()
