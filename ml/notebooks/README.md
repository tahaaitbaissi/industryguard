# Presentation pack — IndustryGuard Round 4

Everything here is generated from the result files in `../outputs/`. The notebooks are
already executed: the `.html` files open in any browser and show the tables and figures
without needing Jupyter.

## Open in this order

| # | File | What the professor sees |
|---|---|---|
| 1 | `../paper2/IndustryGuard_Classical_vs_Deep_final.pdf` | The paper (23 pages, 11 figures, 12 tables). |
| 2 | `00_protocol_and_parity.html` | Dataset shapes, the three splits, the v3 band design, the parity check against the old binary pipeline, and the compute budget. |
| 3 | `01_forda_round4.html` | FordA: tuning trials (validation only), final test scores for v1 vs v3 classical models, per-seed spread, confusion matrix. |
| 4 | `02_cwru_round4.html` | CWRU: the saturated validation set vs the held-out-fault-size test ranking, per-seed spread, confusion matrix. |
| 5 | `03_paderborn_round4.html` | Paderborn: the full six-model result, the below-chance collapse, TOST and calibration, confusion matrix. |
| 6 | `04_cross_dataset.html` | Cross-dataset comparison chart, equivalence tests, robustness and latency (where files exist). |

The `.ipynb` files are the editable versions of the same notebooks.

## Where the results live

- `../outputs/FordA/round4/` — tuning CSVs for every model, `classical_test.csv`
  (5 seeds, test macro-F1/AUC for the v1 and v3 classical models), feature design.
- `../outputs/CWRU/round4/` — tuning CSVs, per-seed probabilities for LogReg, RF,
  XGBoost, CNN and TCN, `finals_surviving.csv`, ROCKET tuning output.
- `../outputs/Paderborn/round4/` — `finals.csv`, `final_table.csv`, `stats_ci.csv`,
  `tost.csv`, `calibration.csv`, `per_class.csv`, per-seed probabilities for six models.
- `../outputs/round4/` — `parity_round4.md` and `TIMING_PLAN.md`.
- `../paper2/figs/` — every figure used in the paper (10 numbered + the appendix one),
  plus the exploratory and architecture diagrams.
- `../paper2/tables_round4.tex` — the generated tables (the paper inputs this file).

## What is not in the notebooks

The extra finals produced on the teammate's machine (InceptionTime, MiniRocket,
ROCKET, ResNet1D, LSTM, GRU on FordA; CWRU TCN seeds 44–46) are reported in the paper
but their result files were never copied into this workspace. The notebooks therefore
show only the runs whose CSVs/`.npz` files are present here. If those files arrive, drop
them into `outputs/<dataset>/round4/` as `finals.csv` and re-run
`python make_notebooks.py <01|02|03|04>` from the repository root.

## Re-running

```
python make_notebooks.py all        # executes and overwrites the notebooks
cd notebooks
python -m nbconvert --to html *.ipynb
```
