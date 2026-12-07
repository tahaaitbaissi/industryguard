"""Aggregate the per-dataset results into the cross-dataset table and figure."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
OUT = ROOT / "outputs" / "cross_dataset"
OUT.mkdir(parents=True, exist_ok=True)

DATASETS = {
    "FordA": ROOT / "outputs" / "round2" / "per_seed.csv",
    "Wafer": ROOT / "outputs" / "Wafer" / "final_table.csv",
    "CWRU": ROOT / "outputs" / "CWRU" / "final_table.csv",
}
# CWRU final table is the mean over rotations: aggregate the three rotation tables
rot_tables = [ROOT / "outputs" / "CWRU" / r / "final_table.csv"
              for r in ("0_007", "0_014", "0_021")]

rows = []
# FordA: per_seed.csv has test_f1_macro per seed
if DATASETS["FordA"].exists():
    ps = pd.read_csv(DATASETS["FordA"])
    mapping = {"LogReg-v2": "LogReg[designed]", "RF-v2": "RF[designed]",
               "LogReg-v1": "LogReg[generic]", "RF-v1": "RF[generic]",
               "CNN1D-ext": "CNN1D", "TCN": "TCN"}
    for m, g in ps.groupby("model"):
        if m in mapping:
            rows.append(dict(dataset="FordA", model=mapping[m],
                             f1=g.test_f1_macro.mean(), sd=g.test_f1_macro.std(ddof=1),
                             n_seeds=len(g)))

for dname, path in (("Wafer", DATASETS["Wafer"]),):
    if path.exists():
        t = pd.read_csv(path)
        for _, r in t.iterrows():
            rows.append(dict(dataset=dname, model=r["model"], f1=r["f1_mean"],
                             sd=r["f1_std"], n_seeds=3))

if all(p.exists() for p in rot_tables):
    tabs = [pd.read_csv(p).assign(rotation=p.parent.name) for p in rot_tables]
    allrot = pd.concat(tabs)
    for m, g in allrot.groupby("model"):
        rows.append(dict(dataset="CWRU", model=m, f1=g.f1_mean.mean(),
                         sd=g.f1_mean.std(ddof=1), n_seeds=3))

df = pd.DataFrame(rows)
if df.empty:
    print("no results yet")
    raise SystemExit

pivot = df.pivot_table(index="model", columns="dataset", values="f1")
pivot.to_csv(OUT / "cross_dataset_f1.csv")
df.to_csv(OUT / "cross_dataset_long.csv", index=False)

ranks = pivot.rank(axis=0, ascending=False)
ranks["mean_rank"] = ranks.mean(axis=1)
ranks.sort_values("mean_rank").to_csv(OUT / "average_ranks.csv")
print(pivot.round(4).to_string())
print()
print(ranks.round(2).to_string())

md = ["# Cross-dataset comparison", "",
      "Macro-F1 on the official test set (FordA/Wafer) or the mean over the three",
      "leave-one-fault-size-out rotations (CWRU).", "",
      pivot.round(4).to_markdown(), "",
      "Average rank (descriptive only; three datasets are too few for Friedman/Nemenyi):", "",
      ranks.round(2).to_markdown()]
(OUT / "cross_dataset.md").write_text("\n".join(md), encoding="utf-8")

fig, ax = plt.subplots(figsize=(7.2, 3.2))
models = pivot.index.tolist()
x = np.arange(len(models))
w = 0.8 / max(len(pivot.columns), 1)
for i, ds in enumerate(pivot.columns):
    ax.bar(x + (i - (len(pivot.columns) - 1) / 2) * w, pivot[ds].values, width=w, label=ds)
ax.set_xticks(x, models, rotation=20, ha="right", fontsize=7)
ax.set_ylabel("test macro-F1")
ax.set_ylim(0, 1.02)
ax.legend(frameon=False, fontsize=7)
ax.set_title("Cross-dataset macro-F1")
fig.tight_layout()
fig.savefig(OUT / "cross_dataset.png", dpi=300)
print("\nwrote", OUT)
