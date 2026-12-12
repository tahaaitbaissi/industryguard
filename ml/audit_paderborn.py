"""Step 1 — Professor's Section 1.1: Full Audit of Paderborn (labels, .mat channels,
per-bearing & per-condition confusion matrices, recording-level aggregation, naive baselines).
"""
import json
from pathlib import Path
import numpy as np
import scipy.io as sio
from sklearn.metrics import confusion_matrix, f1_score, accuracy_score

from ig4.paderborn import (
    RAW, CLASSES, SPLIT, COND_RE, _class_of, _read_vibration, _windows, load_paderborn
)

ROOT = Path(__file__).resolve().parent
R4 = ROOT / "outputs" / "Paderborn" / "round4"
OUT_DIR = ROOT / "outputs" / "Paderborn"


def inspect_mat_schema():
    """Verify .mat channels, shapes, NaNs, and bearing-to-class mapping."""
    channel_sets = set()
    bearing_summary = []
    for split, codes in SPLIT.items():
        for code in codes:
            files = sorted((RAW / code).rglob("*.mat"))
            conds = {}
            nan_count = 0
            lengths = set()
            for idx, f in enumerate(files):
                m = COND_RE.search(f.name)
                cond = f"{m.group(1)}_{m.group(2)}_{m.group(3)}" if m else "UNKNOWN"
                conds[cond] = conds.get(cond, 0) + 1
                if idx < 2:  # inspect schema on first 2 files per bearing
                    mat = sio.loadmat(f)
                    key = [k for k in mat if not k.startswith("__")][0]
                    y_struct = mat[key][0, 0]["Y"]
                    names = tuple(str(y_struct[0, i]["Name"][0]) for i in range(y_struct.shape[1]))
                    channel_sets.add(names)
                x = _read_vibration(f)
                if np.isnan(x).any() or np.isinf(x).any():
                    nan_count += 1
                lengths.add(len(x))
            bearing_summary.append({
                "split": split,
                "bearing": code,
                "cls_id": _class_of(code),
                "cls_name": CLASSES[_class_of(code)],
                "n_files": len(files),
                "conditions": conds,
                "min_len": min(lengths),
                "max_len": max(lengths),
                "nan_files": nan_count,
            })
    return sorted(channel_sets), bearing_summary


def build_test_metadata():
    """Rebuild exact test window metadata matching load_paderborn() order."""
    d = load_paderborn()
    rows = []
    for code in SPLIT["test"]:
        for f in sorted((RAW / code).rglob("*.mat")):
            m = COND_RE.search(f.name)
            if not m:
                continue
            cond = f"{m.group(1)}_{m.group(2)}_{m.group(3)}"
            x = _read_vibration(f)
            w = _windows(x)
            for wi in range(len(w)):
                rows.append({
                    "bearing": code,
                    "cond": cond,
                    "file": f.name,
                    "win_idx": wi,
                    "cls": _class_of(code),
                })
    assert len(rows) == len(d["yte"]), f"Mismatch: {len(rows)} vs {len(d['yte'])}"
    yte_rebuilt = np.array([r["cls"] for r in rows])
    assert np.array_equal(yte_rebuilt, d["yte"]), "Label alignment mismatch!"
    return d, rows


def eval_naive_baselines(yte):
    n = len(yte)
    res = {}
    for c, cname in enumerate(CLASSES):
        pred = np.full(n, c, dtype=int)
        res[f"constant_{cname}"] = {
            "macro_f1": float(f1_score(yte, pred, average="macro", zero_division=0)),
            "accuracy": float(accuracy_score(yte, pred)),
        }
    rng = np.random.default_rng(42)
    f1s = []
    accs = []
    for _ in range(1000):
        pred = rng.integers(0, 3, size=n)
        f1s.append(f1_score(yte, pred, average="macro", zero_division=0))
        accs.append(accuracy_score(yte, pred))
    res["uniform_random_1000x"] = {
        "macro_f1_mean": float(np.mean(f1s)),
        "macro_f1_std": float(np.std(f1s)),
        "accuracy_mean": float(np.mean(accs)),
    }
    return res


def analyze_model(model_name, prob_path, yte, rows):
    z = np.load(prob_path, allow_pickle=True)
    # Check keys
    keys = list(z.keys())
    if "probs_te" in z:
        probs = z["probs_te"]
        preds = probs.argmax(axis=1)
    elif "preds_te" in z:
        preds = z["preds_te"].astype(int)
        probs = None
    elif "y_pred" in z:
        preds = z["y_pred"].astype(int)
        probs = None
    else:
        # fallback: find array with len == len(yte)
        arr = None
        for k in keys:
            if z[k].shape[0] == len(yte):
                arr = z[k]
                break
        if arr is None:
            return {"error": f"Unknown keys {keys}"}
        if arr.ndim == 2:
            probs = arr
            preds = probs.argmax(axis=1)
        else:
            probs = None
            preds = arr.astype(int)

    overall_f1 = float(f1_score(yte, preds, average="macro", zero_division=0))
    overall_acc = float(accuracy_score(yte, preds))
    overall_cm = confusion_matrix(yte, preds, labels=[0, 1, 2]).tolist()

    # Per-bearing breakdown
    by_bearing = {}
    for b in SPLIT["test"]:
        idx = [i for i, r in enumerate(rows) if r["bearing"] == b]
        yt_b = yte[idx]
        yp_b = preds[idx]
        counts = np.bincount(yp_b, minlength=3).tolist()
        by_bearing[b] = {
            "true_cls": CLASSES[int(yt_b[0])],
            "n_windows": len(idx),
            "accuracy": float(accuracy_score(yt_b, yp_b)),
            "pred_counts_healthy_IR_OR": counts,
        }

    # Per-condition breakdown
    by_cond = {}
    conds = sorted({r["cond"] for r in rows})
    for c in conds:
        idx = [i for i, r in enumerate(rows) if r["cond"] == c]
        yt_c = yte[idx]
        yp_c = preds[idx]
        by_cond[c] = {
            "n_windows": len(idx),
            "macro_f1": float(f1_score(yt_c, yp_c, average="macro", zero_division=0)),
            "accuracy": float(accuracy_score(yt_c, yp_c)),
            "cm": confusion_matrix(yt_c, yp_c, labels=[0, 1, 2]).tolist(),
        }

    # Recording-level aggregation (5 windows per .mat recording)
    rec_groups = {}
    for i, r in enumerate(rows):
        rec_groups.setdefault((r["bearing"], r["cond"], r["file"], r["cls"]), []).append(i)
    rec_true, rec_pred = [], []
    for (b, c, f, cls_id), idxs in rec_groups.items():
        rec_true.append(cls_id)
        if probs is not None:
            rec_pred.append(int(probs[idxs].mean(axis=0).argmax()))
        else:
            rec_pred.append(int(np.bincount(preds[idxs], minlength=3).argmax()))
    rec_true = np.array(rec_true)
    rec_pred = np.array(rec_pred)
    rec_f1 = float(f1_score(rec_true, rec_pred, average="macro", zero_division=0))
    rec_acc = float(accuracy_score(rec_true, rec_pred))
    rec_cm = confusion_matrix(rec_true, rec_pred, labels=[0, 1, 2]).tolist()

    return {
        "keys": keys,
        "window_macro_f1": overall_f1,
        "window_accuracy": overall_acc,
        "window_cm": overall_cm,
        "by_bearing": by_bearing,
        "by_condition": by_cond,
        "recording_level": {
            "n_recordings": len(rec_true),
            "macro_f1": rec_f1,
            "accuracy": rec_acc,
            "cm": rec_cm,
        },
    }


def main():
    channels, bearing_summary = inspect_mat_schema()
    d, rows = build_test_metadata()
    yte = d["yte"]
    naive = eval_naive_baselines(yte)

    models = {
        "LogReg_v3": R4 / "probs_LogReg_v3_seed42.npz",
        "CNN1D": R4 / "probs_CNN1D_seed42.npz",
        "TCN": R4 / "probs_TCN_seed42.npz",
        "ROCKET": R4 / "probs_ROCKET_seed42.npz",
        "MiniRocket": R4 / "probs_MiniRocket_seed42.npz",
    }
    model_results = {}
    for mname, path in models.items():
        if path.exists():
            model_results[mname] = analyze_model(mname, path, yte, rows)

    report = {
        "channels_in_mat": channels,
        "bearing_summary": bearing_summary,
        "naive_baselines": naive,
        "models_seed42": model_results,
    }
    (OUT_DIR / "audit_paderborn.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Pretty summary
    print("=== PADERBORN AUDIT (Step 1) ===")
    print("MAT channels found:", channels)
    print("Test alignment verified: len(yte) =", len(yte), "| counts =", np.bincount(yte).tolist())
    print("\n--- Naive Baselines ---")
    for k, v in naive.items():
        print(f"  {k:24s}: {v}")
    print("\n--- Seed-42 Models ---")
    for m, r in model_results.items():
        print(f"\n[{m}] window macro-F1={r['window_macro_f1']:.4f}, acc={r['window_accuracy']:.4f} | recording macro-F1={r['recording_level']['macro_f1']:.4f}, acc={r['recording_level']['accuracy']:.4f}")
        print(f"  Window CM (rows=true [H,IR,OR], cols=pred): {r['window_cm']}")
        print(f"  Record CM (rows=true [H,IR,OR], cols=pred): {r['recording_level']['cm']}")
        for b, bi in r["by_bearing"].items():
            print(f"    Bearing {b} ({bi['true_cls']}): acc={bi['accuracy']:.4f}, pred_counts[H,IR,OR]={bi['pred_counts_healthy_IR_OR']}")
        for c, ci in r["by_condition"].items():
            print(f"    Cond {c}: macro-F1={ci['macro_f1']:.4f}, acc={ci['accuracy']:.4f}")


if __name__ == "__main__":
    main()

