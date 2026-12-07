# HANDOFF PROMPT — paste everything below the line into your local agent

---

You are continuing an academic time-series classification project (IndustryGuard).
The workspace is complete and the paper compiles. Your job is to finish the
missing experimental work and update the paper with the real numbers. Read this
whole prompt before doing anything.

## 1. Non-negotiable rules

1. **Never invent numbers.** Every number in the paper must trace to a result file
   in `outputs/`. If a run is partial, report the seed count explicitly (e.g. n=2).
   Fabricated results are the one failure mode that cannot be fixed later.
2. **Test-set discipline.** The test set is scored once per final model. All tuning,
   early stopping, threshold choice and calibration fitting use the validation split
   only. The ROCKET bridge has two modes for exactly this reason (`tune` writes
   validation metrics only; `final` scores test once per seed).
3. **Seeds are 42, 43, 44, 45, 46.** Report mean ± sd over completed seeds.
4. **Tuning is checkpointed and resumable.** `tuning_*.csv` files append one row per
   trial; re-running the same runner command skips finished trials. Never delete
   `tuning_*.csv`, `probs_*.npz`, `finals*.csv` or `best_configs.json`.
5. **Any budget cut goes in two places**: `outputs/DEVIATIONS.md` (§14 pattern) and
   the paper's Limitations paragraph. Cuts already taken: TCN 16 channels (not 32),
   LSTM/GRU input decimated ×5 with lr grid {1e-2, 3e-2}, CWRU 0.007-inch rotation
   only, Paderborn 5 windows/recording + decimation ×4, deep trials capped
   (FordA 12, CWRU 10, Paderborn 6), finals capped (FordA 20, Paderborn/CWRU 30 epochs).
6. **Do not touch files a running job reads.** Parallel runs are fine only if they
   write to different dataset folders.

## 2. Environment (adjust the root path to your machine)

- Root (mine): `C:\Users\Taha\Documents\jupyter_workspace\PROJET DL` — replace with
  yours in every command. All commands run from root, PowerShell on Windows.
- Main env: `.venv` (Python 3.15, PyTorch CPU, sklearn, scipy, pandas). There is no
  `aeon` build for 3.15, so ROCKET/MiniRocket run through the bridge in `.venv312`
  (Python 3.12 + aeon 1.6.0). Do NOT pip-install aeon into `.venv`.
- Thread control: `$env:IG4_THREADS="4"` (runner honors it); torch thread count lives
  in `ig_core.NTHREADS`.
- Key entry points:
  - `python -m ig4.runner --dataset {FordA,CWRU,Paderborn} --stage {tune,final,all} [--models a,b] [--reprs v1,v3]`
  - Budgets: `$env:IG4_DEEP_TRIALS` (deep random-search trials), `$env:IG4_FINAL_EPOCHS`,
    `$env:IG4_TUNE_EPOCHS` (defaults in `ig4/runner.py`: tune 20/patience 6, final 40/patience 10).
  - `python -m ig4.analyze <ds>` → stats_ci/tost/calibration/per_class/thresholds CSVs.
  - `python finish_dataset.py <ds> [models]` → analyze + robustness.
  - `python rebuild_finals.py <ds>` → rebuilds finals.csv from saved `probs_*.npz`.
  - `python paper/round4_tables.py`, `paper/round4_appendix.py`, `paper/round4_figs.py`,
    `paper/key_numbers.py` (prints all key numbers in one block — run this first).
  - Paper: `cd paper; pdflatex paper.tex` (twice). Tables file `tables_round4.tex`
    is generated — never hand-edit it, edit the generator.
  - Notebooks: `python make_notebooks.py [00|01|02|03|04]` (executes via nbconvert;
    needs ~40 min; set `NB_NOEXEC=1` to regenerate code without executing).

## 3. Bugs already fixed — do not regress them

- `ig_core.classification_metrics`: two-column binary probabilities must use column 1
  for AUC (a single-column path silently wrote NaN AUCs).
- `ig4/stats.py::tost`: the margin must be stored as `margin`, not overwrite the mean
  `delta`.
- `ig4/analyze.py::load_probs`: map `LogReg_v3` → `LogReg[v3]`; ROCKET npz files have
  no `val` array (bridge final mode writes test probs only) — skip calibration for
  models with no validation probs.
- `ig4/paderborn.py`: `_class_of` must test `KI`/`KA` before `K` (all codes start
  with K); filename regex needs `\d{2,3}`; bearing→damage mapping is from
  Lessmeier et al. PHME 2016 Tables 4–5 (`data/Paderborn/PHME16_bearing.pdf`), and
  `outputs/Paderborn/protocol.md` documents the split.
- `ig4/rocket_bridge.py`: aeon takes `n_kernels=`, not `num_kernels=`.
- LSTM/GRU grid MUST include `lr=[1e-2, 3e-2]` — with the default 1e-3 they sit at
  chance (F1 ≈ 0.34) and every trial is wasted.

## 4. Current state (all verified, all real)

- Paper `paper/paper.pdf`: 13 pages, compiles clean, zero placeholders. Decision
  recorded: **LogReg[v3] retained** (FordA 0.9401, CWRU 0.9974, cheapest to train).
- FordA: classical v1+v3 finals complete, 5 seeds (`classical_test.csv`: v3 0.9378–0.9401,
  v1 0.694–0.766). Deep tuning done (CNN 20, TCN 12, LSTM/GRU 10 fixed grid, ResNet 12,
  Inception 8). **Deep finals NOT done.** Old-protocol deep rows (CNN 0.9353, TCN 0.9361,
  3 seeds) are in the table labelled "Round-3 baseline".
- CWRU: LogReg/RF/XGBoost/CNN finals complete, 5 seeds each (0.9974/0.9795/0.9958/0.9964);
  **TCN only seeds 42–43 (0.7662/0.7188)**; ROCKET tuned (val-F1 1.000) but final missing.
  `finals_surviving.csv` holds the rebuild. CWRU `analyze` NOT run.
- Paderborn: COMPLETE — 6 models × 5 seeds, analyze done (stats_ci, tost, calibration,
  per_class). Result: everything below chance (ROCKET 0.215 best); the paper reports it
  as a bearing-confound warning, not a ranking. Do not try to "fix" this with new
  splits — the confound analysis (nearest-centroid 0.34, neighbor check) is in
  `paper/paper.tex` §res-paderborn.
- Deliberately absent from the paper (sections removed, no placeholders): robustness,
  latency/service, thresholds, cross-dataset table. Code exists (`ig4/robustness.py`,
  `ig4/latency.py`, `ig4/service.py`) but was never run.
- `outputs/NOT_DONE.md` is the authoritative gap list; update it as you close items.

## 5. Task list (in order)

1. **P0 — CWRU TCN seeds 44, 45, 46.** Tuning is done; run finals only:
   `IG4_DEEP_TRIALS=10; IG4_FINAL_EPOCHS=30; python -m ig4.runner --dataset CWRU --stage final --models TCN --reprs v3`.
   Then `python rebuild_finals.py CWRU`, then `python -m ig4.analyze CWRU`.
2. **P0 — FordA deep finals** (the long pole, ~1.5 h on this CPU):
   `IG4_DEEP_TRIALS=12; IG4_FINAL_EPOCHS=20; python -m ig4.runner --dataset FordA --stage final`.
   Then `python -m ig4.analyze FordA`. If a deep final beats LogReg[v3] 0.9401 outside
   the equivalence margin, update the deployment decision honestly; otherwise keep it.
3. **P1 — ROCKET/MiniRocket finals** on FordA and CWRU via the bridge
   (`run_rocket_tune`/`final_rocket` in the runner; needs `.venv312`). MiniRocket never
   ran anywhere — add it if the bridge supports it, else record why not.
4. **P1 — Regenerate paper artefacts**: `round4_tables.py`, `round4_appendix.py`,
   `round4_figs.py`; replace the Round-3 baseline rows with Round-4 finals where they
   now exist; recompile twice; confirm zero `!` errors and zero undefined references.
5. **P2 — Robustness** (`python -m ig4.robustness --dataset {FordA,CWRU} --models LogReg,RF,CNN1D,TCN`):
   only if it finishes — if run, re-add a compact Robustness subsection with the real
   curves; if not, leave the paper as is.
6. **P2 — Latency/service** (`python -m ig4.latency`): same rule — real numbers or
   nothing.
7. **P2 — FordA 5-fold CV** (`python -m ig4.cv FordA`, same epochs/early-stopping as
   finals). CWRU grouped CV and Paderborn bearing-grouped CV need new fold builders —
   only attempt with time to spare.
8. **P3 — Notebooks**: `python make_notebooks.py all` (long); verify each executes
   without error; confirm figures match the paper tables.
9. **P3 — Docs**: update `NOT_DONE.md`, `DEVIATIONS.md` §14-style entry, and the
   paper Limitations for anything you changed. Final check: `key_numbers.py` output
   matches every number cited in `paper.tex`.

## 6. Definition of done

`paper.pdf` recompiles with only real, traced numbers; every table row has a seed
count; `NOT_DONE.md` reflects reality; no `FILL`, "not run", or "did not complete"
strings in the PDF (verify with a text-extract grep); notebooks execute end to end.
