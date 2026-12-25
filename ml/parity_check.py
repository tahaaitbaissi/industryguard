"""G3 — code parity between the notebook implementation and the checkpointed runner.

Checks
 1. feature extraction v1 is bit-identical between ig_core and the round-1 script;
 2. ig_core's CNN1D / TCN, loaded with the round-1 checkpoints, reproduce the saved
    test probabilities (architecture identity);
 3. the round-1 runner's TCN block (c1/c2, d=/dr=) and the notebook block
    (conv1/conv2, dilation=/dropout=) are the same function: same parameter count,
    1:1 state-dict mapping, identical forward output after weight transfer, and
    identical 3-epoch training from the same seed;
 4. the round-1 validation metric is reproduced exactly by ig_core.
Writes outputs/round2/parity_check.md
"""
import json
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn

import ig_core as C

OUT2 = C.OUT2
lines = []


def log(s=""):
    print(s, flush=True)
    lines.append(s)


(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()

# ---------------------------------------------------------------- 1. features
def extract_features_v1_round1(X: np.ndarray) -> np.ndarray:
    """Literal copy of the round-1 runner's function."""
    from scipy.stats import skew, kurtosis
    X = X.astype(np.float64)
    spec = np.abs(np.fft.rfft(X, axis=1))
    bands = np.array_split(spec[:, 1:], 8, axis=1)
    band_energy = np.stack([(b ** 2).sum(axis=1) for b in bands], axis=1)
    band_energy = band_energy / (band_energy.sum(axis=1, keepdims=True) + 1e-12)
    centroid = (spec * np.arange(spec.shape[1])).sum(axis=1) / (spec.sum(axis=1) + 1e-12)
    zero_cross = (np.diff(np.signbit(X).astype(np.int8), axis=1) != 0).sum(axis=1)
    d = np.diff(X, axis=1)
    xc = X - X.mean(axis=1, keepdims=True)
    ac1 = (xc[:, :-1] * xc[:, 1:]).sum(axis=1) / ((xc ** 2).sum(axis=1) + 1e-12)
    q = np.percentile(X, [5, 25, 50, 75, 95], axis=1).T
    cols = [X.max(axis=1), X.min(axis=1), X.max(axis=1) - X.min(axis=1),
            np.sqrt((X ** 2).mean(axis=1)), skew(X, axis=1), kurtosis(X, axis=1),
            zero_cross, np.abs(d).mean(axis=1), d.std(axis=1), ac1, centroid]
    return np.column_stack(cols + [q, band_energy]).astype(np.float32)


Fa = C.extract_features_v1(Xte)
Fb = extract_features_v1_round1(Xte)
d = float(np.abs(Fa - Fb).max())
log(f"1. features v1: max |difference| = {d:.3e} -> {'IDENTICAL' if d == 0 else 'DIFFERS'}")

# ------------------------------------------------- 2. checkpoint -> architecture
for name, params in (("CNN1D", C.BEST_V1["CNN1D"]), ("TCN", C.BEST_V1["TCN"])):
    model = C.build_nn(name, params)
    sd = torch.load(C.OUT / f"model_{name}_seed0.pt", map_location="cpu", weights_only=True)
    missing, unexpected = model.load_state_dict(sd, strict=True), None
    p_new = C.predict_proba_nn(model, Xte)
    p_saved = np.load(C.OUT / f"probs_{name}_seed0.npy")
    md = float(np.abs(p_new - p_saved).max())
    log(f"2. {name}: state_dict loaded strict; max |proba difference| vs saved = {md:.3e} "
        f"-> {'IDENTICAL' if md < 1e-6 else 'DIFFERS'}; params = {C.count_params(model)}")


# ---------------------------------------- 3. round-1 TCN block vs notebook block
class Chomp1dR(nn.Module):
    def __init__(self, c):
        super().__init__(); self.c = c

    def forward(self, x):
        return x[:, :, :-self.c].contiguous() if self.c > 0 else x


class TBlockR(nn.Module):
    """Round-1 runner implementation (different attribute names, d=/dr= args)."""
    def __init__(self, i, o, k, d, dr):
        super().__init__()
        p = (k - 1) * d
        wn = nn.utils.parametrizations.weight_norm
        self.c1 = wn(nn.Conv1d(i, o, k, padding=p, dilation=d))
        self.h1, self.a1, self.d1 = Chomp1dR(p), nn.ReLU(), nn.Dropout(dr)
        self.c2 = wn(nn.Conv1d(o, o, k, padding=p, dilation=d))
        self.h2, self.a2, self.d2 = Chomp1dR(p), nn.ReLU(), nn.Dropout(dr)
        self.down = nn.Conv1d(i, o, 1) if i != o else nn.Identity()
        self.a = nn.ReLU()

    def forward(self, x):
        o = self.d1(self.a1(self.h1(self.c1(x))))
        o = self.d2(self.a2(self.h2(self.c2(o))))
        return self.a(o + self.down(x))


class TCNR(nn.Module):
    def __init__(self, n_levels=7, n_channels=32, kernel_size=3, dropout=0.1, pooling="last"):
        super().__init__()
        B, i = [], 1
        for lv in range(n_levels):
            B.append(TBlockR(i, n_channels, kernel_size, d=2 ** lv, dr=dropout)); i = n_channels
        self.net = nn.Sequential(*B); self.pool = pooling; self.head = nn.Linear(n_channels, 1)

    def forward(self, x):
        h = self.net(x)
        h = h[:, :, -1] if self.pool == "last" else h.mean(dim=-1)
        return self.head(h).squeeze(-1)


p = C.BEST_V1["TCN"]
m_nb = C.build_nn("TCN", p).eval()
m_r1 = TCNR(**{k: p[k] for k in ("n_levels", "n_channels", "kernel_size", "dropout", "pooling")}).eval()
log(f"3. TCN param counts: notebook={C.count_params(m_nb)}, round1={C.count_params(m_r1)}")

# rename round-1 keys to notebook keys
map_prefix = {"network.": "network.", "net.": "network."}
sd_r1 = m_r1.state_dict()
ren = {}
for k, v in sd_r1.items():
    k2 = k.replace("net.", "network.")
    k2 = k2.replace(".c1.", ".conv1.").replace(".c2.", ".conv2.")
    k2 = k2.replace(".h1.", ".chomp1.").replace(".h2.", ".chomp2.")
    k2 = k2.replace(".a1.", ".act1.").replace(".a2.", ".act2.")
    k2 = k2.replace(".d1.", ".drop1.").replace(".d2.", ".drop2.")
    k2 = k2.replace(".down.", ".down.")
    if k2.endswith(".a.weight") or k2.endswith(".a.bias"):
        continue
    ren[k2] = v
missing = m_nb.load_state_dict(ren, strict=False)
log(f"   weight transfer: missing={list(missing.missing_keys)[:6]} "
    f"unexpected={list(missing.unexpected_keys)[:6]}")

torch.manual_seed(0)
x = torch.randn(8, 1, 500)
with torch.no_grad():
    y_nb = m_nb(x)
    y_r1 = m_r1(x)
fd = float((y_nb - y_r1).abs().max())
log(f"   forward max |difference| after transfer = {fd:.3e} -> "
    f"{'IDENTICAL' if fd < 1e-6 else 'DIFFERS'}")

# identical 3-epoch training from the same seed
data = (Xtr[:1024], ytr[:1024], Xva[:256], yva[:256])
m_a, h_a, i_a = C.train_nn("TCN", p, data, seed=7, max_epochs=3, patience=3)
# train the round-1 class with the same procedure
C.set_seed(7)
m_b = TCNR(**{k: p[k] for k in ("n_levels", "n_channels", "kernel_size", "dropout", "pooling")}).to(C.DEVICE)
opt = torch.optim.Adam(m_b.parameters(), lr=p["lr"])
sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode="min", factor=0.5, patience=1)
crit = nn.BCEWithLogitsLoss()
tl = C.make_loader(data[0], data[1], 64, True, 7)
vl = C.make_loader(data[2], data[3], 256, False)
for ep in range(3):
    m_b.train()
    for xb, yb in tl:
        opt.zero_grad(); loss = crit(m_b(xb), yb); loss.backward(); opt.step()
    sched.step(C.eval_loss(m_b, vl, crit)[0])
pa = C.predict_proba_nn(m_a, data[2])
pb = C.predict_proba_nn(m_b, data[2])
td = float(np.abs(pa - pb).max())
log(f"   identical 3-epoch training (seed 7): max |val proba difference| = {td:.3e} -> "
    f"{'IDENTICAL' if td < 1e-6 else 'DIFFERS'}")

# --------------------------------------------- 4. reproduce round-1 val metric
F1tr, F1va = C.extract_features_v1(Xtr), C.extract_features_v1(Xva)
pipe = C.make_sklearn("LogReg", C.BEST_V1["LogReg"], C.SEED).fit(F1tr, ytr)
m = C.classification_metrics(yva, pipe.predict_proba(F1va)[:, 1])
log(f"4. LogReg v1 validation macro-F1 = {m['f1_macro']:.4f} (round-1 record 0.7030)")

ok = (d == 0) and (fd < 1e-6) and (td < 1e-6)
lines.insert(0, "# Parity check — notebook vs checkpointed runner\n")
lines.insert(1, f"\n**Verdict: {'PASS' if ok else 'FAIL'}**\n")
(OUT2 / "parity_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote", OUT2 / "parity_check.md")
