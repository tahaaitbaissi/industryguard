"""Single-session latency measurement for every model (idle machine).

Writes outputs/round2/cost_table.csv with a session id so that no stale timing
from a loaded machine can be mixed in. Run this when nothing else is training.
"""
import json, time, platform, subprocess
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import torch

import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()
SESSION = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def on_battery():
    """True when Windows reports the machine is discharging (CPU is throttled)."""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_Battery).BatteryStatus"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out.splitlines()[-1].strip() == "1"
    except Exception:
        return None


BATTERY = on_battery()
F1 = {k: C.extract_features_v1(v) for k, v in (("tr", Xtr), ("va", Xva), ("te", Xte))}
F2 = {k: C.extract_features_v2(v) for k, v in (("tr", Xtr), ("va", Xva), ("te", Xte))}


def timeit(fn, X, n_rep=7, n_single=50):
    fn(X[:8])
    tb = []
    for _ in range(n_rep):
        t0 = time.perf_counter(); fn(X); tb.append(time.perf_counter() - t0)
    ts = []
    for i in range(n_single):
        t0 = time.perf_counter(); fn(X[i:i + 1]); ts.append(time.perf_counter() - t0)
    return (1000 * float(np.median(tb)) / len(X),
            1000 * float(np.median(ts)),
            1000 * float(np.percentile(ts, 95)))


rows = []


def add(model, kind, fn, n_params=None, size_kb=None, train_s=None, s_per_epoch=None,
        epochs=None):
    for threads in (8, 1):
        torch.set_num_threads(threads)
        b, p50, p95 = timeit(fn, Xte)
        rows.append(dict(session=SESSION, model=model, kind=kind, threads=threads,
                         infer_ms_per_sample_batch=b, infer_ms_single_p50=p50,
                         infer_ms_single_p95=p95, n_params=n_params,
                         model_size_kb=size_kb, train_time_s_mean=train_s,
                         s_per_epoch=s_per_epoch, n_epochs_run=epochs))
        print(f"{model:22s} threads={threads} batch={b:.4f} p50={p50:.3f} p95={p95:.3f}",
              flush=True)
        time.sleep(0.3)


# ---------------------------------------------------------------- classical v1
for name, tag in (("LogReg", "LogReg-v1"), ("RandomForest", "RF-v1")):
    pipe = joblib.load(OUT / f"model_{name}_seed0.joblib")
    if name == "RandomForest":
        pipe.named_steps["clf"].n_jobs = 1
    js = [json.loads((OUT / f"final_{name}_seed{s}.json").read_text()) for s in (0, 1, 2)]
    add(tag, "classical", lambda X, p=pipe: p.predict_proba(C.extract_features_v1(X))[:, 1],
        train_s=float(np.mean([j["train_time_s"] for j in js])),
        size_kb=(OUT / f"model_{name}_seed0.joblib").stat().st_size / 1024)

# ---------------------------------------------------------------- classical v2
for name, tag in (("LogReg", "LogReg-v2"), ("RandomForest", "RF-v2")):
    pipe = joblib.load(OUT2 / f"model_{name}_v2_seed0.joblib")
    if name == "RandomForest":
        pipe.named_steps["clf"].n_jobs = 1
    js = [json.loads((OUT2 / f"final_{name}_v2_seed{s}.json").read_text()) for s in (0, 1, 2)]
    add(tag, "classical", lambda X, p=pipe: p.predict_proba(C.extract_features_v2(X))[:, 1],
        train_s=float(np.mean([j["train_time_s"] for j in js])),
        size_kb=(OUT2 / f"model_{name}_v2_seed0.joblib").stat().st_size / 1024)

# ---------------------------------------------------------------------- nets
for name, tag in (("CNN1D", "CNN1D-ext"), ("TCN", "TCN-ext")):
    params = json.loads((OUT2 / f"best_{name}_ext.json").read_text())
    model = C.build_nn(name, params)
    model.load_state_dict(torch.load(OUT2 / f"model_{name}_ext_seed0.pt", map_location="cpu", weights_only=True))
    model.eval()
    js = [json.loads((OUT2 / f"final_{name}_ext_seed{s}.json").read_text()) for s in (0, 1, 2)]
    ep = [j["n_epochs_run"] for j in js if j.get("n_epochs_run")]
    spe = float(np.mean([j.get("s_per_epoch") or (18.651 if name == "TCN" else np.nan)
                         for j in js]))
    add(tag, "deep", lambda X, m=model: C.predict_proba_nn(m, X),
        n_params=C.count_params(model),
        size_kb=(OUT2 / f"model_{name}_ext_seed0.pt").stat().st_size / 1024,
        train_s=float(np.mean([j["train_time_s"] for j in js])),
        s_per_epoch=spe, epochs=float(np.mean(ep)) if ep else np.nan)

torch.set_num_threads(C.NTHREADS)
df = pd.DataFrame(rows)
target = (OUT2 / "cost_table_battery.csv") if BATTERY else (OUT2 / "cost_table.csv")
df.to_csv(target, index=False)
if BATTERY:
    print("\n*** WARNING: machine is on battery (discharging). CPU is throttled, so these "
          "absolute latencies are NOT representative. Written to cost_table_battery.csv; "
          "cost_table.csv left untouched. Re-run while plugged in. ***")
(OUT2 / "cost_session.json").write_text(json.dumps(dict(
    session=SESSION, machine=platform.platform(), processor=platform.processor(),
    torch_threads=[8, 1], note="all models measured in one idle session; n_jobs=1 for forests",
), indent=2))
print("\n" + df[["model", "threads", "infer_ms_single_p50", "infer_ms_single_p95",
                "infer_ms_per_sample_batch", "n_params"]].to_string(index=False))
print("\nsession:", SESSION, "| on battery:", BATTERY, "| wrote:", target.name)
