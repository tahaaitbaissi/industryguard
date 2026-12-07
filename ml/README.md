# IndustryGuard Smart (SAI-5) — Étape 1, three-dataset extension

Binary and multi-class classification of industrial sensor series: **FordA** (engine
noise), **Wafer** (semiconductor process) and **CWRU** (bearing vibration). CPU-only.

## Where things are

| Path | What it is |
|---|---|
| `paper/paper.tex` / `paper/paper.pdf` | the paper (LaTeX, `elsarticle`) |
| `paper/figs/` | figures at 300 dpi |
| `paper/CHECKLIST_DONE.md` | QA checklist and defence answers |
| `IndustryGuard_Etape1_final.ipynb` | FordA reproduction notebook (tables + figures) |
| `outputs/round2/` | FordA results (corrected features, CIs, calibration, ablation, CV) |
| `outputs/Wafer/` | Wafer results (final_table.csv, calibration, CV, figures) |
| `outputs/CWRU/{0_007,0_014,0_021}/` | the three leave-one-fault-size-out rotations |
| `outputs/CWRU/leaky/` | the **LEAKY** random-window demonstration (never used for selection) |
| `outputs/cross_dataset/` | cross-dataset table, ranks, figure, dataset facts, pilot |
| `data/FordA`, `data/Wafer`, `data/CWRU/raw` | raw data; `data/CWRU/README_cwru.txt` lists SHA-256 |
| `../app/backend/` | Java 21 / Spring Boot microservices (gateway, identity, asset, ingestion, inference, alert) |
| `../app/docker/` | PostgreSQL 16, Prometheus and the containerized application stack |

## Java application

The application side of IndustryGuard lives in `../app/`; it is built and tested
independently from the Python experiments:

```bash
cd ..
docker compose -f app/docker/docker-compose.yml up -d
cd app/backend
./mvnw verify                 # Windows: .\mvnw.cmd verify
cd ../..
powershell -File app/backend/scripts/smoke.ps1 -StopAfter
```

The inference service calls the FastAPI model in `ig4/service.py` over HTTP, so no model
is loaded in the JVM. Ports, environment variables and API examples:
`../app/backend/README.md`. Working rules: `../`; task log:
`../`.

## Datasets

| | FordA | CWRU | Wafer |
|---|---|---|---|
| Domain | engine sensor | bearing vibration | semiconductor process |
| Task | binary | 4 classes | binary, imbalanced |
| Length | 500 | 1,024 (window) | 152 |
| Split | official UCR | leave-one-fault-size-out | official UCR |
| Train / test | 3,601 / 1,320 | ~2,373 / ~1,898 windows | 1,000 / 6,164 |

**CWRU protocol:** recordings are split *before* windowing. In rotation *s*, the test
set is every recording of fault size *s* (all loads) plus the normal bearing at load 3;
training is the other two sizes plus the normal bearing at load 0; validation is the
pool at load 2 plus the normal bearing at load 1. No recording appears in two splits.
`98.mat` and `99.mat` contain the same signal (identical SHA-256), so 99 is dropped —
see `outputs/DEVIATIONS.md` §13.

## Headline results

| Model | FordA | Wafer | CWRU (mean of 3 rotations) |
|---|---|---|---|
| LogReg, generic features | 0.689 | 0.942 | see `outputs/CWRU` |
| RF, generic features | 0.762 | 0.955 | |
| LogReg, designed features | 0.934 | 0.987 | |
| RF, designed features | **0.938** | 0.970 | |
| 1D CNN | 0.935 | **0.988** | |
| TCN | 0.936 | 0.974 | |

Macro-F1 on the test set. The designed-feature gain replicates on both binary
datasets; the TCN is not consistently better than the CNN on either.

## Reproduction order

```powershell
.\.venv\Scripts\Activate.ps1

# data (already present; re-creates the .tsv files and verifies CWRU hashes)
python prepare_datasets.py

# FordA (already run; round-2 artefacts are reused)
python run_round2.py classical
python run_round2.py nets
python run_round2.py ablation
python cv5.py
python parity_check.py
python calibrate_bootstrap.py
python latency_all.py
python make_paper_figs.py

# Wafer
python run_dataset.py Wafer all          # tune + finals (~10 min)
python analyze_dataset.py Wafer          # calibration, CV, figures, errors

# CWRU (three rotations + leaky demonstration, ~4 h)
python run_all_cwru.py

# cross-dataset table and figure
python cross_dataset.py

# paper
cd paper
pdflatex paper.tex
pdflatex paper.tex
```

`latency_all.py` refuses to overwrite the canonical latency table when the laptop is
on battery, because CPU throttling inflates every number.

## Honest notes

- The CWRU split is recording-level; the healthy bearing is necessarily shared across
  loads (only three distinct normal recordings survive the duplicate check), so normal
  recall is optimistic. Per-class recall and a faults-only macro-F1 are reported.
- The leaky CWRU split is a demonstration only, labelled LEAKY everywhere.
- Wafer is close to saturation; differences between models are small and should not be
  over-interpreted.
- Three datasets are too few for a Friedman/Nemenyi test; only per-dataset paired tests
  and descriptive average ranks are reported.
- No model is claimed superior: differences are reported with bootstrap intervals and
  McNemar tests.
