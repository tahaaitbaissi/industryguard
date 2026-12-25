"""Bridge to the Python 3.12 environment for the reference ROCKET / MiniRocket.

Two modes, so that the test set is never touched during tuning:

  tune  : python rocket_bridge.py tune  splits_tune.npz  configs.json out.npz
          fits every config on train, scores on validation, writes val metrics only
  final : python rocket_bridge.py final splits_final.npz best.json out.npz
          fits the chosen config once per seed and writes test probabilities
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / ".venv312" / "Lib" / "site-packages"))
import numpy as np
from sklearn.metrics import f1_score, roc_auc_score
from aeon.classification.convolution_based import RocketClassifier, MiniRocketClassifier


def _make(model, n_kernels, seed):
    cls = RocketClassifier if model == "ROCKET" else MiniRocketClassifier
    return cls(n_kernels=int(n_kernels), random_state=seed)


def _safe_path(raw: str, base_dir: Path) -> Path:
    candidate = Path(raw)
    resolved = candidate.resolve() if candidate.is_absolute() else (base_dir / candidate).resolve()
    if not resolved.is_relative_to(base_dir):
        raise ValueError(f"Path escapes working directory: {raw!r}")
    return resolved


def main():
    base_dir = Path.cwd().resolve()
    mode = sys.argv[1]
    splits = _safe_path(sys.argv[2], base_dir)
    cfg_path = _safe_path(sys.argv[3], base_dir)
    out_path = _safe_path(sys.argv[4], base_dir)
    d = np.load(splits)
    Xtr = d["Xtr"][:, None, :].astype(np.float32)
    ytr = d["ytr"]
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    model = cfg["model"]

    if mode == "tune":
        Xva = d["Xva"][:, None, :].astype(np.float32)
        yva = d["yva"]
        f1s, aucs, ks = [], [], []
        for c in cfg["configs"]:
            clf = _make(model, c["n_kernels"], 42)
            clf.fit(Xtr, ytr)
            pv = clf.predict_proba(Xva)
            pred = pv.argmax(1)
            f1s.append(f1_score(yva, pred, average="macro"))
            try:
                aucs.append(roc_auc_score(yva, pv, multi_class="ovr", average="macro")
                            if pv.shape[1] > 2 else roc_auc_score(yva, pv[:, 1]))
            except Exception:
                aucs.append(float("nan"))
            ks.append(int(c["n_kernels"]))
            print(f"{model} n_kernels={c['n_kernels']} val-F1 {f1s[-1]:.4f}", flush=True)
        np.savez(out_path, val_f1=np.array(f1s), val_auc=np.array(aucs),
                 n_kernels=np.array(ks))
        print("tune done", flush=True)
        return

    # final: test probabilities only, one per seed
    Xte = d["Xte"][:, None, :].astype(np.float32)
    n_kernels = int(cfg["n_kernels"])
    probs = []
    for s in cfg["seeds"]:
        clf = _make(model, n_kernels, s)
        clf.fit(Xtr, ytr)
        probs.append(clf.predict_proba(Xte))
        print(f"{model} seed {s} test probs {probs[-1].shape}", flush=True)
    np.savez(out_path, test_probs=np.stack(probs), seeds=np.array(cfg["seeds"]))
    print("final done", flush=True)


if __name__ == "__main__":
    main()
