"""Spectral analysis on TRAIN only to design feature set v2 (no test labels touched)."""
import numpy as np, pandas as pd
from pathlib import Path

def read_ucr(path):
    a = pd.read_csv(path, sep="\t", header=None).to_numpy(dtype=np.float32)
    return a[:, 1:], a[:, 0].astype(int)

X, yr = read_ucr(Path("data/FordA_TRAIN.tsv"))
y = (yr == 1).astype(int)
z = np.load("outputs/split_indices.npz")
tr, va = z["train"], z["val"]
Xtr, ytr = X[tr], y[tr]

spec = np.abs(np.fft.rfft(Xtr.astype(np.float64), axis=1))  # [n, 251]
m0, m1 = spec[ytr == 0].mean(0), spec[ytr == 1].mean(0)
s0, s1 = spec[ytr == 0].std(0), spec[ytr == 1].std(0)
d = m1 - m0
# standardized effect size per bin (Cohen's d)
pooled = np.sqrt((s0**2 + s1**2) / 2) + 1e-12
eff = d / pooled
print("bin  mean0   mean1   diff    effect")
for b in range(0, 120):
    if abs(eff[b]) > 0.15 or b < 12:
        print(f"{b:3d} {m0[b]:7.2f} {m1[b]:7.2f} {d[b]:7.2f} {eff[b]:6.2f}")

# where is the discriminative mass?
w = eff**2
order = np.argsort(-w)
print("\ntop-20 bins by squared effect:", order[:20].tolist())
print("share of effect mass in bins 1..64:", float(w[1:65].sum() / w[1:].sum()))
print("share in bins 1..32:", float(w[1:33].sum() / w[1:].sum()))
print("share in bins 33..64:", float(w[33:65].sum() / w[1:].sum()))
print("share in bins 65..125:", float(w[65:126].sum() / w[1:].sum()))
print("share in bins 126..:", float(w[126:].sum() / w[1:].sum()))

# how many bins to reach 90% of effect mass
c = np.cumsum(w[1:]) / w[1:].sum()
print("bins needed for 90% effect mass:", int(np.searchsorted(c, 0.90)) + 1)

# coarse 8-band energy as currently used: show what fraction of effect each band holds
bands = np.array_split(np.arange(1, 251), 8)
print("\ncurrent 8 equal bands (bins) and effect share:")
for i, b in enumerate(bands):
    print(f"  band {i}: bins {b[0]}-{b[-1]}  share {w[b].sum()/w[1:].sum():.3f}")

# log-magnitude correlation with label in bins 1..64
lg = np.log1p(spec[:, 1:65])
cors = np.array([np.corrcoef(lg[:, i], ytr)[0, 1] for i in range(lg.shape[1])])
print("\nlog-mag |corr| top bins (offset +1):", (np.argsort(-np.abs(cors))[:12] + 1).tolist())
print("max |corr|:", float(np.abs(cors).max()))
