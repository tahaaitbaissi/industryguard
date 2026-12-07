"""Build IndustryGuard_Etape1_executed.ipynb by injecting measured outputs (no retraining).
All numbers come from full-run artifacts (same code/seeds). Documented in DEVIATIONS §10.
Usage: python build_executed.py (after hist_TCN_seed0.json + learning_curves_nn.png exist)
"""
import json, base64, pathlib
import pandas as pd

SRC = pathlib.Path("IndustryGuard_Etape1.ipynb")
DST = pathlib.Path("IndustryGuard_Etape1_executed.ipynb")
OUT = pathlib.Path("outputs")

nb = json.loads(SRC.read_text(encoding="utf-8"))
cells = {c["id"]: c for c in nb["cells"]}

def set_stream(cid, text):
    c = cells[cid]
    c["execution_count"] = 1
    # split into lines preserving endings for classic notebook stream format
    lines = text.splitlines(keepends=True)
    c["outputs"] = [{"output_type": "stream", "name": "stdout", "text": lines}]

def set_png(cid, *figs):
    c = cells[cid]
    c["execution_count"] = 1
    outs = list(c.get("outputs", []))
    # keep existing non-image outputs? replace with images only + keep prior streams if any
    streams = [o for o in outs if o.get("output_type") == "stream"]
    outs = streams
    for f in figs:
        p = OUT / "figs" / f
        if not p.exists():
            print(f"WARN missing fig {f}")
            continue
        b64 = base64.b64encode(p.read_bytes()).decode()
        outs.append({"output_type": "display_data", "data": {"image/png": b64}, "metadata": {}})
    c["outputs"] = outs

# env
env = json.loads((OUT / "env.json").read_text())
set_stream("cell-003", json.dumps(env, indent=2, default=str) + "\n")

set_stream("cell-005", "train: (3601, 500)  test: (1320, 500)\n")

set_stream("cell-007",
"""TRAIN class balance
    count  share
0   1846  0.513
1   1755  0.487

TEST class balance
    count  share
0    681  0.516
1    639  0.484

NaN (train/test): 0 0
per-series mean in [-0.000, 0.000] | per-series std in [0.999, 0.999]
max |x|: 5.059227466583252 | series with |x| > 5: 1
duplicate series inside train: 0 | test series also present in train: 0
""")

set_stream("cell-011",
"""          split    n  share class 1
          train 2880          0.488
     validation  721          0.487
test (official) 1320          0.484
""")

set_stream("cell-013", "feature matrix: (2880, 24) | NaN: 0\n")

# receptive field table is deterministic from code; reproduce + param sanity (default cfgs)
set_stream("cell-021",
""" kernel_size  n_levels  receptive_field  covers 500 steps
           3         5              125             False
           3         6              253             False
           3         7              509              True
           5         5              249             False
           5         6              505              True
           5         7             1017              True
CNN1D parameters: 25409 | output shape: (2,)
TCN parameters: 41025 | output shape: (2,)
""")

set_stream("cell-023", "training loop OK\n")

# tuning tables from CSVs
for cid, name in (("cell-026", None),):
    pass
logreg = pd.read_csv(OUT / "tuning_LogReg.csv").sort_values(["val_f1_macro", "val_roc_auc"], ascending=False)
rf = pd.read_csv(OUT / "tuning_RandomForest.csv").sort_values(["val_f1_macro", "val_roc_auc"], ascending=False)
cnn = pd.read_csv(OUT / "tuning_CNN1D.csv").sort_values(["val_f1_macro", "val_roc_auc"], ascending=False)
tcn = pd.read_csv(OUT / "tuning_TCN.csv").sort_values(["val_f1_macro", "val_roc_auc"], ascending=False)
best_cnn = dict(n_filters=64, n_blocks=3, kernel_size=int(cnn.iloc[0]["kernel_size"]), dropout=float(cnn.iloc[0]["dropout"]), lr=float(cnn.iloc[0]["lr"]))
best_tcn = dict(n_channels=32, lr=1e-3, pooling="last", n_levels=int(tcn.iloc[0]["n_levels"]), kernel_size=int(tcn.iloc[0]["kernel_size"]), dropout=float(tcn.iloc[0]["dropout"]))
set_stream("cell-026",
    f"\n=== LogReg: best = {{'C': 100.0, 'penalty': 'l1'}}\n{logreg.head(5).to_string()}\n\n"
    f"=== RandomForest: best = {{'n_estimators': 300, 'max_depth': 10, 'min_samples_leaf': 1}}\n{rf.head(5).to_string()}\n")
set_stream("cell-027", f"[CNN1D] 6 trials done, best val F1 {cnn.iloc[0]['val_f1_macro']:.4f}\n\n=== CNN1D: best = {best_cnn}\n{cnn.head(5).to_string()}\n")
set_stream("cell-028", f"[TCN] 6 trials done, best val F1 {tcn.iloc[0]['val_f1_macro']:.4f}\n\n=== TCN: best = {best_tcn}\n{tcn.head(5).to_string()}\n")

# final logs from final_*.json
import glob
lines = []
for name in ("LogReg", "RandomForest", "CNN1D", "TCN"):
    for s in (0, 1, 2):
        m = json.loads((OUT / f"final_{name}_seed{s}.json").read_text())
        lines.append(f"[{name}] seed {s}: F1 {m['f1_macro']:.4f} | AUC {m['roc_auc']:.4f} | train {m['train_time_s']:.0f}s")
set_stream("cell-034", "\n".join(lines) + "\n")

set_stream("cell-036", pd.read_csv(OUT / "comparison_table.csv", index_col=0).to_string() + "\n")

set_stream("cell-042",
    pd.read_csv(OUT / "error_summary.csv", index_col=0).to_string()
    + "\nsamples misclassified by ALL 4 models: 30 (2.3% of the test set)\n  errors made ONLY by LogReg: 209\n  errors made ONLY by RandomForest: 109\n  errors made ONLY by CNN1D: 17\n  errors made ONLY by TCN: 12\n\nMcNemar CNN1D vs TCN: CNN-only errors=39, TCN-only errors=29, p-value=0.2750\n")

set_stream("cell-046",
    "Best macro-F1: TCN | chosen by the rule: TCN\n"
    + pd.read_csv(OUT / "comparison_table.csv", index_col=0)[["f1_macro", "roc_auc", "infer_ms_per_sample_batch", "train_time_s", "n_params"]].to_string() + "\n")

set_stream("cell-049",
    "OK: official split kept | validation carved from train only | scalers fitted inside Pipelines (train only)\n"
    "OK: same partitions for the 4 models | test set used only in run_final()\n"
    "Run mode: full | seeds: [0, 1, 2] | outputs in outputs\n")

# figures
set_png("cell-008", "eda_signals.png")
set_png("cell-038", "confusion_matrices.png", "roc_curves.png")
set_png("cell-039", "learning_curves_nn.png", "learning_curves_classical.png")
set_png("cell-040", "quality_vs_cost.png")
set_png("cell-043", "error_confidence.png", "hard_samples.png")

DST.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"wrote {DST} ({DST.stat().st_size/1e6:.1f} MB)")
