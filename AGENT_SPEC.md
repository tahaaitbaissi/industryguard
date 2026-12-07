#  — IndustryGuard Smart (SAI-5) · Étape 1: algorithm comparison

> **Audience:** a local AI coding agent (or a human) that must finish, run and document `IndustryGuard_Etape1.ipynb` on the student's laptop.
> **Read this whole file before touching anything.** Follow the rules in §3 literally. When in doubt, choose the more conservative (leak-free, honest) option and log it in `outputs/DEVIATIONS.md`.

---

## 1. Context

University project (LACHGAR / OUDGHIRI catalogue), subject **1.7 — SAI-5 IndustryGuard Smart: industrial monitoring by time series** (SmartAI platform). Final product (later steps): Spring Boot services + a Python FastAPI `ai-inference` service that loads the chosen trained model and returns class + score + latency; alerts are stored with their score.

**Étape 1 (this task) only:** objectively compare algorithms on the dataset and choose the most suitable one for the following steps. No microservices, no web UI, no Docker in this step.

### 1.1 Étape 1 requirements (verbatim from the course, in French)

> *Étape 1 :* comparaison d'algorithmes. Pour votre sujet, comparez objectivement au moins 4 algorithmes (dont une baseline simple, les modèles de l'énoncé et l'architecture avancée imposée s'il y en a une) afin de choisir le plus adapté. Les datasets sont indiqués dans l'énoncé de votre sujet, section « Jeux de données et liens » : utilisez-les, sans en chercher d'autres. Construisez un pipeline unique et reproductible : exploration et nettoyage des données, découpage train/validation/test fixé une fois (chronologique pour les séries temporelles, par arbre ou par patient pour les images), entraînement de chaque algorithme sur les mêmes partitions, réglage de 2 à 3 hyperparamètres sur la validation, puis évaluation finale sur le test, sans fuite de données. Évaluez avec des métriques adaptées à la tâche : accuracy, précision, rappel, F1, matrice de confusion et courbe ROC (avec AUC) pour la classification ; MAE, RMSE et R² pour la prévision ; IoU, Dice et mAP pour la détection ou la segmentation. Ajoutez les temps d'entraînement et d'inférence ainsi que les courbes d'apprentissage. Rendez un notebook exécutable, un tableau comparatif, les graphiques et un rapport court de 3 à 4 pages avec l'analyse des erreurs et le choix argumenté de l'algorithme retenu pour la suite.
>
> Les sujets SmartAI (SAI-1 à SAI-7) ne proposent que 2 modèles dans leur énoncé (un modèle de référence et une architecture avancée). Pour atteindre 4 algorithmes, les étudiants devront ajouter une baseline simple et un autre modèle classique de leur choix, par exemple Random Forest ou XGBoost pour les séries temporelles, ou un CNN simple pour les images.

### 1.2 Subject sheet 1.7 (SAI-5), essentials

| Item | Content |
|---|---|
| Problem | Classify series from sensors/vibrations and flag abnormal behaviour. |
| Dataset | **FordA** (UCR/UEA; Keras example "Timeseries classification from scratch"). Official description: <https://www.timeseriesclassification.com/description.php?Dataset=FordA>. *CWRU Bearing* is listed as an optional extra marked "à vérifier" → **do not use it.** |
| Models in the brief | Reference: **CNN 1D** (local motifs). Imposed advanced architecture: **TCN** (dilated causal convolutions, large receptive field). Starter code: <https://github.com/locuslab/TCN>. |
| Optimisation | Train CNN 1D and TCN on the same partitions; test sequence length and dropout. |
| Protocol | Identical partitions for both models; respect the **official FordA train/test split**; confusion matrix and recall per class; each alert is stored with its score (later steps). |
| Metrics | Macro-F1, recall, confusion matrix, latency. |
| Limit | **Never present FordA classification as a prediction of time-before-failure.** |

### 1.3 The 4 algorithms (+ optional 5th)

| # | Name in code | Model | Input | Tuned hyperparameters (validation only) |
|---|---|---|---|---|
| 1 | `LogReg` | Logistic Regression (simple baseline) | 24 handcrafted features | `C`, `penalty` (l1/l2) |
| 2 | `RandomForest` | Random Forest | same 24 features | `n_estimators`, `max_depth`, `min_samples_leaf` |
| 3 | `CNN1D` | 1D CNN (3 × [Conv-BN-ReLU], GAP, linear) | raw series `[B,1,500]` | `kernel_size`, `dropout`, `lr` |
| 4 | `TCN` | Residual dilated causal TCN | raw series `[B,1,500]` | `n_levels`, `kernel_size`, `dropout` |
| (5) | optional | small LSTM **or** ROCKET | raw series | only after everything else is finished |

---

## 2. Dataset (the only one allowed)

- **FordA**: engine noise measured by a motor sensor; detect the presence of a specific engine issue; balanced binary task; each series has 500 points; data already z-normalised per series (Keras example).
- **Official split:** 3,601 training series / 1,320 test series. *(One paper found online lists the sizes the other way round for an older version; the notebook asserts 3601/1320 and stops otherwise. If it stops, do not "fix" it silently: report in `outputs/DEVIATIONS.md`.)*
- Download (the notebook does it automatically into `data/`):
  - `https://raw.githubusercontent.com/hfawaz/cd-diagram/master/FordA/FordA_TRAIN.tsv`
  - `https://raw.githubusercontent.com/hfawaz/cd-diagram/master/FordA/FordA_TEST.tsv`
- Format: tab-separated; column 0 = label ∈ {−1, +1}; columns 1..500 = signal. Mapping used: −1 → 0, +1 → 1. The archive does not say which class is "faulty": use "class 0 (label −1)" / "class 1 (label +1)" until verified in the original Ford paper.
- Manual fallback: put the two `.tsv` files in `data/` (the notebook skips the download if they exist).

---

## 3. Hard rules (non-negotiable)

1. **Only FordA.** No other datasets, no external pretrained weights, no data augmentation that uses the test set.
2. **Official test set = used once**, only inside `run_final()` (section 9). Never for tuning, early stopping, threshold choice, model selection, feature selection or EDA-driven decisions.
3. **Same partitions for all models.** The split is computed once (seed 42), saved to `outputs/split_indices.npz`, and reused. Do not re-split per model.
4. **Validation = stratified 20 % of the official TRAIN file.** Tuning and early stopping use only it.
5. **No fitted preprocessing outside the training part.** Scalers live inside sklearn `Pipeline`s. Feature extraction is stateless.
6. **Fixed seeds, versions and budgets**, saved in `outputs/env.json`. Final results = mean ± std over seeds (3 seeds in `full` mode).
7. **Honesty.** Every number in the report comes from an executed cell of the final `full` run. Never invent, round up, copy from papers or reuse `fast`-mode numbers. If something failed, say so.
8. **Do not change the protocol to improve scores** (e.g. tuning on test, peeking at test errors to tune). Looking at test errors for the *error analysis* is allowed **after** all choices are frozen.
9. Keep notebook code readable and commented; do not delete the documentation cells.
10. Never state that FordA predicts remaining useful life / time before failure.

---

## 4. Environment

- Target machine: Windows laptop, **Intel Core i7-1365U (2 P-cores + 8 E-cores, 12 threads, 15 W-class chip), 32 GB RAM, Intel Iris Xe integrated graphics, no CUDA GPU.** → **CPU-only PyTorch.** Do not try to set up GPU/DirectML/XPU: FordA is small enough for CPU.
- Python 3.10–3.12 recommended (virtual environment).
- Install:
  ```
  python -m venv .venv
  .venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
  pip install torch --index-url https://download.pytorch.org/whl/cpu
  pip install -r requirements.txt
  python -m ipykernel install --user --name industryguard
  ```
- On Windows keep DataLoader `num_workers=0` (default in the notebook). The notebook sets `torch.set_num_threads(min(8, cpu_count))`; close heavy apps while running `full` mode.
- Rough compute expectation (order of magnitude, **not measured**): `fast` mode a few minutes; `full` mode possibly 1–3 hours on this CPU, dominated by the TCN tuning and the 3-seed final runs. If it is too slow, reduce `n_trials_nn` or `max_epochs_*` in `PROFILES["full"]` (same budget for CNN 1D and TCN), and say so in the report. Colab free tier is an acceptable fallback if the laptop is too slow (still CPU/GPU-agnostic code).

## 5. Files

```
industryguard_etape1/
├─ IndustryGuard_Etape1.ipynb      # the skeleton to finish and execute
├─ .md                   # this file
├─ requirements.txt
├─ data/                           # FordA_TRAIN.tsv, FordA_TEST.tsv  (auto-downloaded)
└─ outputs/                        # created by the notebook
   ├─ env.json, split_indices.npz
   ├─ tuning_<model>.csv           # one per model
   ├─ comparison_table.csv / .md
   ├─ error_summary.csv
   ├─ chosen_model.json, chosen_<model>.pt|.joblib
   ├─ figs/*.png                   # eda_signals, confusion_matrices, roc_curves, learning_curves_nn,
   │                               # learning_curves_classical, quality_vs_cost, error_confidence, hard_samples
   ├─ DEVIATIONS.md                # anything that differs from this spec, and why
   └─ report.md  (+ report.pdf/docx exported by the student)
```

---

## 6. Workflow for the agent

**Step A — Smoke test (`RUN_MODE = "fast"`).**
1. Create the venv, install packages, open the notebook.
2. Run all cells top to bottom (`jupyter nbconvert --to notebook --execute IndustryGuard_Etape1.ipynb --output smoke.ipynb` or in Jupyter/VS Code). Fix any error *without changing the protocol*. Expected result: no exceptions, all figures and CSVs created.
3. Typical issues: `torch.nn.utils.parametrizations.weight_norm` missing on very old torch (upgrade torch, or fall back to `nn.utils.weight_norm`); `display` not defined outside Jupyter (the code falls back to `print`); download blocked (use manual fallback); scikit-learn < 1.8 vs ≥ 1.8 `LogisticRegression` penalty handling (already handled by `_logreg_kwargs`).
4. Delete/ignore the `fast` outputs (`outputs/`), do not use them in the report.

**Step B — Complete the TODOs** marked `TODO(agent)` in the notebook:
- EDA findings (measured numbers).
- Tuning observations (3–5 bullets).
- Optional ablations (sequence length via down-sampling; TCN pooling `last` vs `mean`; a 5th model only if time allows).
- Error analysis findings (5–8 bullets).
- Argued choice paragraph.
- Optional ONNX export check (for Étape 2).
Fill markdown cells **after** the numbers exist, using only the printed results.

**Step C — Real run (`RUN_MODE = "full"`).**
1. Set `RUN_MODE = "full"`; restart kernel; *Run All*. Do not edit code mid-run.
2. Export an executed copy: `jupyter nbconvert --to notebook --execute IndustryGuard_Etape1.ipynb --output IndustryGuard_Etape1_executed.ipynb` and an HTML copy (`--to html`).
3. Check §7 acceptance criteria.

**Step D — Report.** Write `outputs/report.md` (3–4 pages once exported; language: French unless the student says otherwise) following §8, copying numbers from `comparison_table.md` and figures from `outputs/figs/`.

---

## 7. Acceptance criteria (check every box)

**Protocol**
- [ ] Only FordA used; shapes asserted (3601×500 train, 1320×500 test).
- [ ] Split saved once (`split_indices.npz`), disjoint train/val, test untouched until `run_final()`.
- [ ] Scalers only inside `Pipeline`; no statistic computed on val/test.
- [ ] Same partitions, same metrics, same threshold (0.5), comparable tuning budget for the 4 models.
- [ ] 2–3 hyperparameters tuned per model on validation only; tuning tables saved.
- [ ] Final results = mean ± std over 3 seeds (`full` mode).

**Results**
- [ ] Comparison table with: accuracy, precision, recall, macro-F1, ROC-AUC, training time, inference time (batch ms/sample, single-sample p50/p95), parameter count.
- [ ] Figures: confusion matrices, ROC curves (all models in one plot), learning curves (CNN 1D, TCN: loss+accuracy per epoch; classical: score vs training size), quality-vs-latency chart.
- [ ] Error analysis: per-class errors, hard samples, confidence of errors, McNemar CNN 1D vs TCN, ≥ 5 written findings.
- [ ] A one-paragraph argued choice that uses numbers and weighs accuracy against latency.

**Deliverables**
- [ ] Executable notebook (runs top to bottom without error) + executed copy with outputs.
- [ ] `outputs/` populated; `DEVIATIONS.md` exists (even if "none").
- [ ] Report of 3–4 pages (§8).

**Sanity ranges (to catch bugs, not to tune towards):** the FordA test set is balanced; chance level ≈ 50 % accuracy. In the literature, a plain 1-NN Euclidean baseline has an error rate around 0.33 on FordA, while the best published methods reach roughly 97 % accuracy (e.g. WEASEL ≈ 0.977, InceptionTime ≈ 0.969). A well-trained CNN 1D/TCN should land somewhere clearly above the classical baselines, but **do not expect or force the paper numbers**; if a model is at ~50 %, suspect a bug (labels mapping, shapes, normalisation, learning rate), not "bad luck". Do not treat these figures as targets and never quote them as your own results.

---

## 8. Report outline (3–4 pages)

1. **Problem and dataset** (½ page): task, FordA key statistics (sizes, length, balance, z-normalisation), what the task is *not* (not time-to-failure).
2. **Pipeline and leakage control** (½ page): official split, validation carve-out, seeds, scalers in pipelines, test used once, limitation (no engine id).
3. **Models and tuning** (¾ page): the 4 models with one-sentence principle each (inputs/outputs, TCN receptive field formula `1 + 2(k−1)(2ⁿ−1)`), hyperparameter grids, search budget.
4. **Results** (1 page): comparison table + ROC + learning curves + quality-vs-latency chart; mean ± std over seeds.
5. **Error analysis** (¾ page): confusion per class, hard samples, over-confident errors, CNN 1D vs TCN (McNemar), what classical vs deep models miss.
6. **Choice of the algorithm** (½ page): decision rule, chosen model with numbers, runner-up and why not, risks/limitations, consequences for the `ai-inference` service (input contract, latency, ONNX).

Style: factual, every claim backed by a table/figure of the run; no marketing language; state limitations.

---

## 9. Style and engineering rules

- Keep the notebook linear and re-runnable (*Restart & Run All* must work). No hidden state, no absolute paths, no manual edits of outputs.
- Prefer small, commented functions; keep the existing names (`run_final`, `BEST`, `FINAL`, `TABLE`, `NUM`).
- If you add cells (ablation, 5th model), put them in a clearly labelled "Optional" section and do not let them alter the main results.
- Log every deviation or surprise in `outputs/DEVIATIONS.md` (what, why, impact).
- Do not commit data files or `.venv`; keep `outputs/` and the executed notebook.

## 10. After Étape 1 (do not implement now)

Keep in mind for later steps: the chosen model must be loadable by a FastAPI `ai-inference` service (`chosen_model.json` stores hyper-parameters, label map, input length, threshold); inference latency per request matters; every alert must be stored with its score and model version.
