# Presentation pack — IndustryGuard Round 4 (detailed notebooks)

The `.ipynb` files are executed artifact-grounded notebooks. The `.html` files are
browser-ready copies of the same executed notebooks. Open the HTML files if the
professor does not use Jupyter.

These notebooks do **not** retrain the deep models. Training was originally run by
the checkpointed Python modules under `../ig4/`. This pack:

- loads the frozen production splits and audits leakage controls;
- re-derives the `v3` frequency bands from training data only;
- embeds verbatim excerpts of the production training code (runner, classical
  builders/grids, CNN/TCN loop, deep architectures and final evaluation);
- replays every recorded tuning trial and the validation selection rule;
- recomputes final metrics, confusion matrices, calibration, bootstrap/TOST and
  thresholds from the saved probability files where they exist;
- labels every paper-reported row whose local final artifact is absent.

That distinction is stated inside each notebook. A row is only called
“recomputed” when its probabilities and labels are present in this checkout.

## Open in this order

| # | File | What it shows |
|---|---|---|
| 1 | `../paper2/IndustryGuard_Classical_vs_Deep.pdf` | Final manuscript (24 pages). |
| 2 | `00_protocol_and_parity.html` | Environment, dataset shapes, leakage-safe splits, training-only `v3` design, effect-profile plot, worked features, parity and compute record. |
| 3 | `01_forda_round4.html` | Split audit, verbatim training code, 151 recorded tuning trials, all finals (classical + deep/kernel) recomputed from saved probabilities, follow-up ablation artifact. |
| 4 | `02_cwru_round4.html` | Split audit, verbatim training code, tuning replay, finals recomputed from probabilities (`max |saved − recomputed| = 0.0` where files match), confusion matrices, calibration, nested uncertainty and TOST. |
| 5 | `03_paderborn_round4.html` | Bearing-wise split audit, verbatim training code, tuning replay, finals recomputed from probabilities, per-class collapse, calibration and uncertainty. |
| 6 | `04_cross_dataset.html` | Locally recomputed cross-dataset summary, local-intersection rank (not the paper rank), paper-figure provenance and paper-reported latency. |

## Where the results live

- `../outputs/FordA/round4/` — tuning CSVs for every family, `classical_test.csv`
  (five seeds; v1/v3 classical test metrics), `feature_design.json`.
- `../outputs/CWRU/round4/` — tuning CSVs, `finals_surviving.csv`, per-seed
  probabilities for CNN1D, LogReg v3, RF v3, XGBoost v3 and two TCN seeds.
- `../outputs/Paderborn/round4/` — `finals.csv`, calibration/per-class/CI/TOST
  files and per-seed probabilities for six models.
- `../outputs/round4/` — `parity_round4.md` and `TIMING_PLAN.md`.
- `../paper2/figs/` — manuscript figures used as provenance in notebook 04.
- `../paper2/tables_round4.tex` — generated manuscript tables.

## Important provenance limits

- FordA deep/kernel finals (InceptionTime, MiniRocket, TCN, ROCKET, ResNet1D,
  GRU, LSTM) are now present locally as probability files, so notebook 01
  recomputes them like every other model.
- CWRU TCN now has all five seeds locally; the follow-up rotation artifacts are
  displayed in notebook 02's follow-up section.
- The follow-up FordA ablation, CWRU rotations, Paderborn audit/rotations and
  comparable HTTP-latency artifacts are present under `../outputs/` and are
  displayed or loaded directly by the notebooks.

## Regenerating

From `ml/`:

```powershell
.\.venv\Scripts\python.exe make_detailed_notebooks.py all
.\.venv\Scripts\python.exe -m nbconvert --to html `
  --output-dir notebooks notebooks\00_protocol_and_parity.ipynb `
  notebooks\01_forda_round4.ipynb notebooks\02_cwru_round4.ipynb `
  notebooks\03_paderborn_round4.ipynb notebooks\04_cross_dataset.ipynb
```

To write the notebooks without executing them, add `--no-exec`. Executing the
generator does not run gradient training; the optional tiny smoke-fit cell in
each dataset notebook remains disabled unless `RUN_TINY_SMOKE_FIT=1`.

`../make_notebooks.py` is the older thin-notebook generator and is superseded by
`../make_detailed_notebooks.py`.
