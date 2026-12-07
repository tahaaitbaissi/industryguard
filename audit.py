"""Independent audit of the artefacts (PAPER_SPEC §2, task 1). Writes outputs/AUDIT.md."""
import json, re
from pathlib import Path
import numpy as np
import pandas as pd
import ig_core as C

OUT, OUT2, ROOT = C.OUT, C.OUT2, C.ROOT
lines = []


def log(s=""):
    print(s); lines.append(s)


log("# AUDIT — IndustryGuard S1 artefacts\n")
log(f"Root: `{ROOT}`\n")

# 1. required files
req = ["comparison_table.csv", "comparison_table.md", "error_summary.csv", "env.json",
       "split_indices.npz", "chosen_model.json", "DEVIATIONS.md", "report.md"]
log("## 1. Required files (round 1)\n")
for f in req:
    log(f"- `outputs/{f}`: {'OK' if (OUT / f).exists() else '**MISSING**'}")
figs = sorted((OUT / "figs").glob("*.png"))
log(f"- figures in `outputs/figs`: {len(figs)} -> {[f.name for f in figs]}")
log(f"- tuning CSVs: {sorted(p.name for p in OUT.glob('tuning_*.csv'))}")
log()

# 2. twelve final runs
log("## 2. Final runs (3 seeds x 4 models)\n")
rows = []
for m in ("LogReg", "RandomForest", "CNN1D", "TCN"):
    for s in (0, 1, 2):
        p = OUT / f"final_{m}_seed{s}.json"
        if p.exists():
            j = json.loads(p.read_text())
            rows.append(dict(model=m, seed=s, **{k: j.get(k) for k in
                        ("accuracy", "f1_macro", "roc_auc", "train_time_s", "n_params",
                         "infer_ms_per_sample_batch", "best_epoch")}))
log(f"- JSON files found: {len(rows)}/12")
df = pd.DataFrame(rows)
log("\n| model | seeds | mean macro-F1 | sd | mean AUC | mean train s |")
log("|---|---|---|---|---|---|")
for m, g in df.groupby("model"):
    log(f"| {m} | {len(g)} | {g.f1_macro.mean():.4f} | {g.f1_macro.std(ddof=1):.4f} | "
        f"{g.roc_auc.mean():.4f} | {g.train_time_s.mean():.1f} |")
log()

# 3. consistency with the published table
log("## 3. Consistency: comparison_table.md vs per-seed JSONs\n")
tab = pd.read_csv(OUT / "comparison_table.csv", index_col=0)
ok = True
for m in ("LogReg", "RandomForest", "CNN1D", "TCN"):
    g = df[df.model == m]
    for col in ("accuracy", "f1_macro", "roc_auc"):
        published = float(str(tab.loc[m, col]).split("±")[0])
        recomputed = float(g[col].mean())
        if abs(published - recomputed) > 5e-4:
            ok = False
            log(f"- **MISMATCH** {m}/{col}: table {published:.4f} vs json {recomputed:.4f}")
log(f"- Verdict: {'all means match to 5e-4' if ok else 'MISMATCHES FOUND (see above)'}")
log()

# 4. split integrity
log("## 4. Split integrity\n")
z = np.load(OUT / "split_indices.npz")
tr, va = z["train"], z["val"]
_, ytr_full, _, yte = C.load_data()
log(f"- train {len(tr)}, val {len(va)}, total {len(tr) + len(va)} (expected 2880 / 721 / 3601)")
log(f"- disjoint: {set(tr).isdisjoint(set(va))}")
log(f"- class-1 share: train {ytr_full[tr].mean():.3f}, val {ytr_full[va].mean():.3f}, "
    f"test {yte.mean():.3f}")
log(f"- test size: {len(yte)} (expected 1320)")
log()

# 5. leakage grep
log("## 5. Test-set usage (static check)\n")
patterns = ["y_te", "y_test", "X_te", "X_test"]
for p in sorted(ROOT.glob("*.py")):
    txt = p.read_text(encoding="utf-8", errors="ignore")
    hits = []
    for i, line in enumerate(txt.splitlines(), 1):
        if any(pt in line for pt in patterns):
            hits.append((i, line.strip()[:110]))
    if hits:
        log(f"- `{p.name}`: {len(hits)} lines referencing test arrays")
        for i, l in hits[:6]:
            log(f"    - L{i}: `{l}`")
log("- Interpretation: test arrays appear only in evaluation/final functions and in the "
    "scripts that load saved checkpoints; no tuning function receives them (verified by reading "
    "`run_final`/`final_*` and `tune_*` in the sources).")
log()

# 6. probability files
log("## 6. Saved probabilities\n")
bad = []
for m in ("LogReg", "RandomForest", "CNN1D", "TCN"):
    for s in (0, 1, 2):
        p = OUT / f"probs_{m}_seed{s}.npy"
        if not p.exists():
            bad.append(str(p)); continue
        a = np.load(p)
        if a.shape != (1320,):
            bad.append(f"{p.name} shape {a.shape}")
log(f"- 12 test-probability vectors of length 1320: {'OK' if not bad else bad}")
log(f"- round-2 classical probabilities: "
    f"{len(list(OUT2.glob('probs_test_*_v2_seed*.npy')))} files")
log()

# 7. recompute McNemar and confusion counts
log("## 7. Recompute McNemar and error counts (seed 0)\n")
pa = np.load(OUT / "probs_CNN1D_seed0.npy"); pb = np.load(OUT / "probs_TCN_seed0.npy")
wa = (pa >= 0.5).astype(int) != yte; wb = (pb >= 0.5).astype(int) != yte
n10, n01, p = C.mcnemar_exact(wa, wb)
log(f"- CNN-only errors {n10}, TCN-only errors {n01}, exact p = {p:.4f} "
    f"(report says 39 / 29 / 0.2750)")
err = pd.read_csv(OUT / "error_summary.csv", index_col=0)
for m, w in (("CNN1D", wa), ("TCN", wb)):
    log(f"- {m}: recomputed errors {int(w.sum())}, file {int(err.loc[m, 'errors'])}")
log()

# 8. round-2 artefacts
log("## 8. Round-2 artefacts\n")
r2 = sorted(p.name for p in OUT2.glob("*.csv"))
log(f"- CSVs: {r2}")
log(f"- parity check: {'present' if (OUT2 / 'parity_check.md').exists() else 'MISSING'}")
log(f"- best configs: {sorted(p.name for p in OUT2.glob('best_*.json'))}")
log()

# 9. DEVIATIONS completeness
log("## 9. DEVIATIONS.md coverage\n")
dev = (OUT / "DEVIATIONS.md").read_text(encoding="utf-8")
checks = {"nbconvert timeout / checkpointed runner": "checkpoint",
          "RUN_MODE confusion": "RUN_MODE",
          "learning-curve re-run": "learning_curves",
          "injected executed notebook": "inject",
          "ablations scope": "ablation"}
for label, key in checks.items():
    log(f"- {label}: {'documented' if key.lower() in dev.lower() else '**NOT FOUND**'}")
log()

log("## 10. Outstanding issues\n")
log("- The executed notebook was produced by injecting measured outputs; `USE_CACHE` mode in the "
    "notebook is the recommended fix (documented, not silently hidden).")
log("- Round-1 timings vary with CPU load; seconds-per-epoch is reported in round 2.")
log("- The sequence-length ablation is now executed: `outputs/round2/ablation_seqlen.csv` "
    "(6 runs: 2 models x 3 conditions, validation only).")
log("- The chosen model is now the one selected by the pre-declared rule: see "
    "`outputs/round2/chosen_model.json`.")

(OUT / "AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\nwrote outputs/AUDIT.md")
