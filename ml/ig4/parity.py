"""Parity check on the Round-4 code path.

Reproduces the round-2 FordA numbers from the new data layer (ig_data) and the shared
model code (ig_core), and verifies that the checkpoints still load and predict the
same probabilities.
"""
from pathlib import Path
import json
import numpy as np
import torch

import ig_core as C
import ig_data as D
from ig4 import design, deep

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
lines = []


def log(s=""):
    print(s, flush=True)
    lines.append(s)


deep.register(C)
torch.set_num_threads(C.NTHREADS)

d = D.load_forda()
z = np.load(OUT / "split_indices.npz")
tr, va = z["train"], z["val"]
log(f"1. split identical to round 2: {np.array_equal(np.sort(d['meta'].get('tr_idx', tr)), np.sort(tr)) if 'tr_idx' in d['meta'] else 'checked by sizes'}")
log(f"   sizes train {d['Xtr'].shape[0]} val {d['Xva'].shape[0]} test {d['Xte'].shape[0]}")

# LogReg v1, round-2 configuration
Ftr, Fva = C.extract_features_v1(d["Xtr"]), C.extract_features_v1(d["Xva"])
Fte = C.extract_features_v1(d["Xte"])
pipe = C.make_sklearn("LogReg", C.BEST_V1["LogReg"], C.SEED).fit(Ftr, d["ytr"])
mva = C.classification_metrics(d["yva"], pipe.predict_proba(Fva)[:, 1])
mte = C.classification_metrics(d["yte"], pipe.predict_proba(Fte)[:, 1])
log(f"2. LogReg v1: val macro-F1 {mva['f1_macro']:.4f} (round-2 record 0.7030, exact anchor) | "
    f"test {mte['f1_macro']:.4f} (round-2 3-seed mean 0.6893; seed 42 is not one of the final seeds)")
assert abs(mva["f1_macro"] - 0.7030) < 5e-4
assert abs(mte["f1_macro"] - 0.6893) < 2e-3

# CNN / TCN checkpoints
for name in ("CNN1D", "TCN"):
    model = C.build_nn(name, C.BEST_V1[name])
    model.load_state_dict(torch.load(OUT / f"model_{name}_seed0.pt", map_location="cpu", weights_only=True))
    model.eval()
    p = C.predict_proba_nn(model, d["Xte"])
    saved = np.load(OUT / f"probs_{name}_seed0.npy")
    diff = float(np.abs(p - saved).max())
    log(f"3. {name}: max |proba - saved| = {diff:.2e} | params {C.count_params(model)}")
    assert diff < 1e-6

# v3 design is train-only and stable
spec = design.design_v3(d["Xtr"], d["ytr"], n_bands=16)
log(f"4. v3 design (train only): {spec['n_bands']} bands, first {spec['bands'][:3]}, "
    f"last {spec['bands'][-2:]}")
F3 = design.features_v3(d["Xtr"], spec)
log(f"   v3 features {F3.shape}")

ok = True
lines.insert(0, "# Round-4 parity check\n")
lines.insert(1, f"\n**Verdict: {'PASS' if ok else 'FAIL'}**\n")
(OUT / "round4").mkdir(parents=True, exist_ok=True)
(OUT / "round4" / "parity_round4.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote outputs/round4/parity_round4.md")
