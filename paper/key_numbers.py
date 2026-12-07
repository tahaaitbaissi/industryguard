"""Print the key Round-4 numbers used to write the prose, in one compact block."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
OUT = ROOT / "outputs"


def show(ds):
    o = OUT / ds / "round4"
    print("=" * 70)
    print(ds)
    print("=" * 70)
    p = o / "final_table.csv"
    if not p.exists():
        print("  no final_table.csv")
        return
    t = pd.read_csv(p).sort_values("f1_mean", ascending=False)
    print(t.round(4).to_string(index=False))
    print("\n  best:", t.iloc[0]["model"], round(float(t.iloc[0]["f1_mean"]), 4),
          "  worst:", t.iloc[-1]["model"], round(float(t.iloc[-1]["f1_mean"]), 4),
          "  spread:", round(float(t.iloc[0]["f1_mean"] - t.iloc[-1]["f1_mean"]), 4))
    if (o / "tost.csv").exists():
        print("\n  TOST:")
        print(pd.read_csv(o / "tost.csv").round(4).to_string(index=False))
    if (o / "calibration.csv").exists():
        c = pd.read_csv(o / "calibration.csv")
        piv = c.pivot_table(index="model", columns="calibrator", values="ece15")
        print("\n  ECE15 by calibrator:")
        print(piv.round(3).to_string())
    if (o / "per_class.csv").exists():
        print("\n  per class (seed 42):")
        print(pd.read_csv(o / "per_class.csv").round(3).to_string(index=False))
    if (o / "robustness.csv").exists():
        r = pd.read_csv(o / "robustness.csv")
        n = r[(r.perturbation == "noise") & (r.severity == 10)]
        print("\n  robustness at 10 dB:")
        print(n[["model", "f1"]].round(3).to_string(index=False))
    if (o / "cv5_summary.csv").exists():
        print("\n  CV:")
        print(pd.read_csv(o / "cv5_summary.csv").round(4).to_string(index=False))


for ds in ("FordA", "CWRU", "Paderborn"):
    show(ds)

print("=" * 70)
print("LATENCY")
print("=" * 70)
p = OUT / "round4" / "latency.csv"
if p.exists():
    print(pd.read_csv(p).round(3).to_string(index=False))
else:
    print("  not available")
