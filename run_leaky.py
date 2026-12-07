"""LEAKY CWRU demonstration: pool all windows, random 70/15/15 split.

Runs once with the configurations selected for CWRU[0.007]. Every output is written
under outputs/CWRU/leaky/ and must be labelled LEAKY in the paper.
"""
import json
from pathlib import Path
import pandas as pd
import torch

import ig_data as D
import run_dataset as R
import ig_core as C

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
OUT = ROOT / "outputs" / "CWRU" / "leaky"
OUT.mkdir(parents=True, exist_ok=True)

torch.set_num_threads(C.NTHREADS)
d = D.load_cwru_leaky()
n_classes = d["meta"]["n_classes"]
specs = R.make_specs(d)
best = json.loads((ROOT / "outputs" / "CWRU" / "0_007" / "best_configs.json").read_text())
cfg = R.DATASETS["CWRU[0.007]"]

print(f"LEAKY pool: train {d['Xtr'].shape} val {d['Xva'].shape} test {d['Xte'].shape}", flush=True)
df, probs, val_probs, models, hists = R.run_final(d, specs, best, OUT, n_classes, cfg)
tab = R.summarize(df, probs, d["yte"], OUT)
print(tab.round(4).to_string(index=False))
(OUT / "README_LEAKY.txt").write_text(
    "LEAKY DEMONSTRATION ONLY. Windows were pooled across recordings and split 70/15/15 "
    "at random, so windows from the same recording appear in train and test. Numbers here "
    "must never be compared with the recording-level protocol and were not used for any "
    "selection.\n", encoding="utf-8")
print("wrote", OUT)
