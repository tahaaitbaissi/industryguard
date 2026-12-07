# PAPER_SPEC — IndustryGuard Smart (SAI-5): from Étape 1 results to an academic paper

> **Audience:** the local AI agent (or the students) who must turn the finished Étape 1 experiments into a full academic paper in the style of the professor's reference article.
> **Reference article (structure to imitate):** Raouhi, Lachgar, Hrimech, Kartit, *"Optimization techniques in deep convolutional neural networks applied to olive diseases classification"*, Artificial Intelligence in Agriculture 6 (2022) 77–89, DOI 10.1016/j.aiia.2022.06.001. (Its 2nd author, M. Lachgar, also appears in the project catalogue; if he is the grader he knows this structure well.)
> **Companion file:** `.md` (protocol rules for the experiments: they still apply to anything you re-run).
> **Golden rule:** every number, figure and citation in the paper must be traceable to an output file or a verified source. Never invent, never "round into" a better story.

---

## 0. Where we stand

Done by the first agent (according to its log, **to be verified against `outputs/`**):

| Item | Reported status |
|---|---|
| Data | FordA only, official split 3601 train / 1320 test, length 500, labels −1/+1 → 0/1 |
| Split | stratified validation = 20 % of train (seed 42) → 2880 train / 721 val / 1320 test; class counts train 1846/1755, test 681/639; 0 NaN, 0 duplicates, 0 train/test overlap |
| Models | LogReg, Random Forest (24 handcrafted features), CNN 1D, TCN (from scratch, PyTorch, CPU) |
| Tuning (validation only) | LogReg: C, penalty → best C=100, l1, val-F1 0.7030 · RF: n_estimators/max_depth/min_samples_leaf → best 300/10/1, val-F1 0.7544 · CNN1D: k/dropout/lr → best k=7, drop 0.0, lr 1e-3, val-F1 0.9251 · TCN: levels/k/dropout → best 7/3/0.3, val-F1 0.9293 |
| Final test (mean ± std, 3 seeds) | LogReg F1 0.6893 ± 0.0004 (AUC 0.7799) · RF 0.7621 ± 0.0045 (AUC 0.8548) · CNN1D 0.9305 ± 0.0012 (AUC 0.9819) · **TCN 0.9361 ± 0.0037 (AUC 0.9832)** |
| Errors (seed 0 / first seed) | TCN 82 errors (6.2 %), CNN1D 92; McNemar CNN vs TCN p = 0.275 (**not significant**) |
| Files | 12 final runs, tuning CSVs, `comparison_table.*`, `error_summary.csv`, 8 figures, `chosen_TCN.pt` + `chosen_model.json`, `DEVIATIONS.md`, `report.md` (French), executed notebook + HTML |

Environment: Intel Core i7-1365U, 32 GB RAM, Intel Iris Xe (no CUDA) → CPU-only PyTorch, Python venv.

---

## 1. FIX-FIRST list (problems found when reviewing the agent's log)

Do these **before** writing results sections. Each one can embarrass you in front of a professor.

### F1 — The "executed notebook" was built by injecting outputs (integrity risk) ⚠️
The log says the real run was done by a separate script (`run_resume.py`, checkpointed) and that `IndustryGuard_Etape1_executed.ipynb` was "built by injection of measured tables + PNGs". That means the notebook has **not** been shown to reproduce the numbers by itself. The course asks for "un notebook exécutable".
**Fix (choose one, and disclose it in the paper's reproducibility paragraph):**
- *Best:* add `USE_CACHE = True` to the notebook: if `outputs/final_<model>_seed<s>.json` (+ probs/model) exist, load them instead of retraining, otherwise train. Then *Restart & Run All* works in minutes and regenerates the tables/figures from the real checkpoints; or
- re-run the notebook end to end for real (≈ 4–6 h on this laptop) and keep that executed copy.
Also state in the paper: "the full run was executed in checkpointed chunks by `run_resume.py`, which contains the same code, grids, seeds and budgets as the notebook". Never present the injected notebook as a clean single execution.

### F2 — TCN vs CNN 1D is *not* a statistically clear win ⚠️
ΔF1 = 0.9361 − 0.9305 = 0.0056; McNemar p = 0.275; and the standard error of a single accuracy near 0.93 on n = 1320 is ≈ 0.007 (≈ 0.0095 on the 721-sample validation set). The selection rule "within 0.005 of the best → cheapest at inference" picked TCN by a margin of 0.0006 over the tolerance, which is fragile.
**Fix:** (a) add 95 % bootstrap confidence intervals (10 000 resamples) for accuracy / macro-F1 / AUC of every model **using the saved test probabilities — no retraining**; (b) add a paired bootstrap of ΔF1 (TCN − CNN); (c) write the conclusion honestly: *"TCN is best on average but the difference to CNN 1D is within statistical noise (McNemar p = 0.275). We retain it because <argument based on measured numbers: receptive field, stability across seeds, latency>, or we retain CNN 1D because it trains ~X× faster — decide with the latency/training-time table."* Do not claim superiority.

### F3 — Timing numbers are noisy
Reported TCN seed times: 1746 s (seed 0) vs 3876 s (seed 1) — a 2.2× spread (different early-stopping epochs, laptop load/sleep). **Fix:** also report **seconds per epoch** and number of epochs run (`best_epoch`, `n_epochs_run` are in the JSONs), the single-sample latency p50/p95 and batch ms/sample, parameter counts. State that timings are indicative (laptop, shared CPU).

### F4 — Tuning evidence is weak; don't over-interpret
One seed per trial, 6 of the 12 grid points sampled for each network, validation set of 721 series. Differences like 0.9278 vs 0.9293 are noise. **Fix:** word tuning results as "among the sampled configurations", never as "kernel size 7 is better in general". Show the full tuning table (appendix) and say what the budget was.

### F5 — Required experiment missing: sequence length (and optionally optimizers)
The subject sheet asks to test **sequence length and dropout**. Dropout was tuned; sequence length was *not* run ("ablations non exécutées"). **Fix (validation only, 1 seed, best configs, reuse `run_resume.py`'s checkpoint style):** train CNN 1D and TCN on (i) full length 500, (ii) down-sampled ×2 (250), (iii) truncated to the first 250 points. Expected interest: a TCN with receptive field 509 on 250 points is "over-sized". Budget guess (not measured): CNN ≈ 6 min/run, TCN ≈ 10–30 min/run.
*Optional, mirrors the reference paper's theme:* optimizer comparison (Adam vs RMSprop vs SGD+momentum) with the same validation-only protocol, CNN 1D first, TCN if time allows.

### F6 — The classical baselines are weak (that is expected, but explain it)
LogReg ≈ 0.69, RF ≈ 0.76 macro-F1. This is consistent with the UCR archive's 1-NN Euclidean error of 0.3348 on FordA (≈ 0.665 accuracy), so it is not a bug: the 24 summary features discard the phase/shape information that convolutions exploit. Say so explicitly (and show the feature-importance / the fact that z-normalised mean and std are useless). A reviewer may call them straw men; **optional strengthening (highest value per hour):** add **MiniRocket/ROCKET** (`pip install aeon` in the venv; ridge classifier; tune `alpha` on validation only) as a 5th, strong, cheap model. Do not promise its accuracy; report whatever comes out.

### F7 — Language and format
The Étape 1 `report.md` is in French; the reference paper is in English. Ask the professor (or default to **English** to match the reference). Keep one language across the paper, figures and tables.

### F8 — Report what is a limitation
No engine/recording identifier in FordA → the stratified random validation split cannot rule out correlation between series from the same engine. Class semantics (which label is the "faulty" one) are not given by the archive. Single dataset, single threshold (0.5), CPU-only budget, half-grid tuning, 3 seeds. These go in a *Limitations* paragraph.

---

## 1b. Round-2 findings (after reading the real report, DEVIATIONS.md and the 8 figures)

**Verified correct (recomputed independently):** all four confusion matrices ↔ report error counts/recalls; McNemar exact p = 0.2750 for 39 vs 29 discordant pairs; parameter counts 58,433 (CNN1D k=7) and 41,025 (TCN n=7,k=3,C=32) match the notebook architectures exactly; split sizes; TCN/CNN timing totals consistent with `DEVIATIONS.md`.

### G1 — The classical baselines are handicapped by the feature design (my skeleton's fault) ⚠️ HIGH IMPACT
The EDA spectrum figure shows the class difference lives in roughly FFT bins 25–55 (class 0 has a higher plateau at bins ~40–55, then both drop sharply after ~bin 60). The notebook's `extract_features` splits the 250 spectral bins into 8 equal bands of ~31 bins (1–32, 33–64, …), so only ~1–2 of the 24 features carry that information. LogReg/RF at 0.69/0.76 are therefore partly an artifact of coarse features, not evidence that "classical models are weak". The report's EDA sentence "spectres moyens proches" understates the visible difference.
**Fix:** add a *v2 feature set* with fine spectral resolution where the signal lives (e.g. log-magnitude or Welch PSD of the first 64–80 bins at 1–2-bin resolution, or ~32 bands over bins 0–64), re-tune on validation, evaluate on test. **Disclose the sequence honestly:** v1 was the pre-planned set; v2 was designed after seeing the *training-set* spectrum and the weak v1 results; report **both**, choose between them by validation only. Do not claim the classical models are weak without v2.

### G2 — Best hyper-parameters sit on the edge of the search grid ⚠️
LogReg best C = 100 (= grid max); RF `n_estimators` = 300 (max); CNN1D `kernel_size` = 7 (max) and dropout 0.0 (min); TCN `n_levels` = 7 (max) and dropout 0.3 (max). The optimum may lie outside the grid, so "tuned" claims are weaker than they look. **Fix:** extend the grids at least for the cheap models (C up to 1e3–1e4, more trees) and, if time allows, for the nets (CNN kernel 9/11; TCN n_levels = 8 → receptive field 1021; dropout 0.5). Otherwise state this limitation explicitly.

### G3 — "Same code" is not literally true; verify parity
`DEVIATIONS.md §9` shows that `run_resume.py` has its *own* TCN implementation (`TBlock`, arguments `d=`/`dr=`), different from the notebook's `TemporalBlock(dilation=, dropout=)`. The parameter counts match the notebook, which is reassuring, but the paper must describe the code that actually produced the numbers. **Fix:** (a) diff the two implementations (weight norm, chomp, residual, activation order, init, pooling, optimiser/scheduler settings); (b) run the *fast* profile through both the notebook and `run_resume.py` with the same seeds and compare the metrics (CPU runs should match closely); (c) document the result in `DEVIATIONS.md`. Fold the surviving implementation back into the notebook so there is one source of truth.

### G4 — Learning curves come from a *different training run*
`learning_curves_nn.png` was produced by re-training CNN and TCN (seed 0) after the fact (`hist_only.py`/`tcn_hist.py`), not from the checkpointed models that were evaluated. Label this in the caption/text ("additional run with the same seed and budget"), or better, save per-epoch histories during the final runs. Also note the TCN loss sits at ≈ ln 2 (chance) for ~5 epochs before dropping; the planned `pooling="last"` vs `"mean"` ablation was never run and is the obvious thing to test.

### G5 — Over-confident errors / calibration (valid concern from the figures; needs numbers)
Reading the bars of `error_confidence.png` (seed 0, approximate): about 24 of TCN's 82 errors have confidence > 0.9, versus about 12 of CNN's 92. The validation loss curves point the same way (TCN ≈ 0.19 vs CNN ≈ 0.18 although TCN's accuracy is slightly higher). This is seed 0 only and not yet quantified.
**Fix (no retraining, from saved probabilities):** compute NLL, Brier score and ECE (+ reliability diagram) per model and seed on test; fit temperature scaling on the **validation** set only and report test NLL/ECE before/after. This matters for the brief ("each alert is stored with its score").

### G6 — Selection rule used test numbers, and the TCN "win" rests on two seeds
The rule "best test macro-F1 within 0.005 → cheapest" picked TCN by 0.0006 over the tolerance. Per-seed macro-F1 — TCN: 0.9378, 0.9386, ≈0.932 (derived from the reported mean); CNN1D: 0.9303, 0.9295, 0.9318 — so seed 2 is effectively a tie. On **validation**, the ordering is mixed (val-F1 TCN 0.9293 > CNN 0.9251, but val-AUC TCN 0.9782 < CNN 0.9819), while on test the AUC order flips (TCN 0.9832 > CNN 0.9819): differences are noise-level. **Fix:** present the decision as an engineering trade-off with an explicit latency requirement, show the validation-based comparison too, and state that selecting among models with test numbers carries a small optimistic bias.

### G7 — Latency measurement artefacts
RandomForest single-sample p50 = 64 ms vs 0.131 ms/sample in batch: that is `n_jobs=-1` thread start-up overhead, not model cost. Re-measure with `n_jobs=1` at inference. Torch timings used 8 intra-op threads; also report 1–2 threads, batch size 1, warm vs cold. Training times (TCN 1746 / 3876 / ≈1881 s) include early-stopping differences and possible laptop sleep → also report seconds per epoch.

### G8 — Hard-sample figure and report claim are not supported
`hard_samples.png` overlays the class *mean time series*, which are flat ≈ 0 lines (random phase averages out), so the report's claim "proches de la moyenne adverse" is meaningless. What the figure does show: several hard samples have non-stationary amplitude (decaying envelope #146; late growing bursts #223, #312, #326). Any explanation ("violates stationarity, so dilated convs misfire") is a **hypothesis**, not a finding. **Fix:** compare hard samples with class distributions of spectral energy in the discriminative bins (and/or a spectrogram), test the hypothesis with a simple statistic (e.g. ratio of energy in the first vs second half of the series) over *all* test errors vs correct predictions, and word the result as an association.

### G9 — Internal inconsistency and small items
- `DEVIATIONS.md §7` says ablation results are in `outputs/ablation_seq_len.csv`; `§9` says ablations were not executed. Correct §7.
- CNN **validation** AUC (0.9819) equals CNN **test** AUC (0.9819) to 4 decimals: probably coincidence, but check `tuning_CNN1D.csv` vs the final JSONs.
- "TCN better on all 3 seeds" compares unpaired seeds; drop it.
- No model is dominated in the F1-vs-latency plot, so all four lie on the Pareto front; "CNN is the knee" is a judgement, not a Pareto result.
- Figures: confusion-matrix annotations are dark-blue on dark cells (unreadable) and grid lines cross the cells (use `ax.grid(False)`, white text on dark cells); the bar chart's y-axis is truncated at ≈ 0.59 (start at 0 or use dot plots with CIs); confusion matrices show **seed 0** (TCN F1 0.938) while the table shows the **3-seed mean** (0.936), so label them; zoom the ROC top-left corner with an inset; use English captions.
- Do not call the two classes "FP/FN" or "faulty/normal" until the label semantics are confirmed.
- Do **not** claim that "EDA guided the architecture choice": CNN 1D and TCN were imposed by the brief. The legitimate statement is that the EDA spectrum *motivates why learned convolutional filters should beat coarse summary features*.

---

## 2. Work plan (suggested order)

| # | Task | Output | Rough effort |
|---|---|---|---|
| 1 | **Audit**: open `comparison_table.md`, check the latency/time columns exist, count 12 final JSONs, grep that `X_te/y_te` are used only in `run_final`, check `DEVIATIONS.md` is honest and complete | `outputs/AUDIT.md` | 30–60 min |
| 2 | F1: cache mode or real re-run of the notebook | reproducible notebook | 1 h (cache) or 4–6 h (re-run) |
| 3 | F2: bootstrap CIs + paired bootstrap from saved probabilities | `outputs/bootstrap_ci.csv`, 1 figure | 30 min |
| 4 | F3: per-epoch time, latency, params table | `outputs/cost_table.csv` | 20 min |
| 5 | F5: sequence-length ablation (+ optional optimizer ablation, + optional MiniRocket) | `outputs/ablation_*.csv` + figures | 1–3 h compute |
| 6 | Paper-quality figures (300 dpi, same fonts/colours, English captions "Fig. N.") + architecture/workflow diagrams | `paper/figs/` | 2–3 h |
| 7 | Verify bibliography (§5), then write the paper section by section (§4) | `paper/paper.docx` or LaTeX (Elsevier `elsarticle` on Overleaf) | 1–2 days |
| 8 | Consistency pass: every number ↔ file; every citation ↔ verified; spell/grammar | `paper/CHECKLIST_DONE.md` | 3–4 h |
| 9 | Submission pack + defence rehearsal (§7) | zip: PDF, notebook, outputs, README | 2 h |

---

## 3. Paper at a glance

- **Language:** English (see F7). **Length:** 9–13 pages in two-column journal layout (≈ 5,000–6,500 words + figures/tables). The reference article is 13 pages.
- **Working title:** *"Temporal Convolutional Networks versus 1D CNNs for industrial engine-noise classification: a reproducible comparison with classical baselines on FordA"* (adapt once the final conclusion is known).
- **Authors/affiliations:** students + supervisor, as the professor requires.
- **Do not claim:** time-before-failure / remaining useful life prediction, causal "fault diagnosis" semantics for the labels, or superiority of TCN unless the statistics support it.

### Research questions (mirror the reference paper's three bullets)
- **RQ1** — How do a simple baseline, a classical ensemble, a 1D CNN and a TCN compare on FordA in accuracy, macro-F1 and AUC under an identical, leakage-free protocol?
- **RQ2** — How sensitive are the CNN 1D and the TCN to key hyper-parameters (kernel size, dropout, depth / receptive field, sequence length)?
- **RQ3** — What is the accuracy–cost trade-off (training time, inference latency, parameters), and which model is the right one for a real-time inference service?

---

## 4. Section-by-section specification (aligned with the reference article)

The reference article's skeleton: *Abstract + keywords → 1 Introduction (context, problem, contributions, research questions, paper outline) → 2 Materials and methods (2.1 models + architecture figures, 2.2 domain background, 2.3 related work + comparison table, 2.4 simulations: workflow figure, hardware/software context, data collection, preprocessing, augmentation, feature extraction, classification, evaluation metrics with formulas) → 3 Results (tables of train/val loss & accuracy, learning-curve figure, ROC figure) → 4 Discussion → 5 Conclusions + future work → credit authorship statement → competing interest → references (~35)*.

| § | Content for **our** paper | Source of material | Pages |
|---|---|---|---|
| **Abstract** (150–250 words) + **Keywords** (5–7) | Problem; data (FordA, 3601/1320, 500 steps); 4(+) models; protocol (official split, validation from train, 3 seeds, test used once); headline numbers *with ± and CIs*; honest conclusion on TCN vs CNN; latency. Keywords: time series classification; temporal convolutional network; 1D CNN; FordA; industrial monitoring; deep learning; reproducibility | final tables | ½ |
| **1 Introduction** | Industrial monitoring and predictive maintenance context; why raw-signal deep models; gap (rigorous, leak-free, cost-aware comparison); contributions (bulleted); RQ1–RQ3; paper outline paragraph | agent spec §1, refs | 1 |
| **2.1 Models** | Classical: LogReg, RF on 24 features (list them, give formulas for spectral centroid / band energy). CNN 1D: layer diagram (Conv–BN–ReLU ×3, GAP, linear) + formula of 1D convolution. TCN: dilated causal convolution formula, residual block diagram, weight norm, dropout, **receptive field** `R = 1 + 2(k−1)(2ⁿ−1)`, table of (k, n, R) showing which configs cover 500 steps. Optional: MiniRocket. One architecture figure per network in the style of the reference's Figs. 1–4 | notebook §4, §6 | 2 |
| **2.2 Background / dataset** | FordA: engine noise, motor sensor, balanced binary task, z-normalised per series; official split; what the classes mean (and that the archive doesn't say which is faulty). Class balance + example signals + mean spectrum (EDA figure) | notebook §1–2 | ¾ |
| **2.3 Related work** | (i) deep TSC reviews and baselines (FCN/ResNet/MLP "strong baseline", review of 9 architectures, InceptionTime/ROCKET), (ii) TCN and dilated convolutions (WaveNet, Bai et al., action segmentation), (iii) FordA results in the literature (1-NN ED error 0.3348; best published ≈ 97 %, e.g. WEASEL 0.9765, InceptionTime 0.9689 per arXiv 2102.04179). **Include a comparison table like the reference's Table 2** (paper, model, dataset, reported accuracy, protocol). Only cite figures you have read in the source; mark the protocol differences | §5 bibliography | 1 |
| **2.4 Experimental setup** | **Workflow figure** (like the reference's Fig. 12: data → preprocessing → split → features/raw → models → tuning → final evaluation → metrics); hardware & software context (like the reference's bullet list: i7-1365U, 32 GB, CPU-only, Python x.y, torch, sklearn from `env.json`); split table; leakage controls; training details (Adam, BCE-with-logits, ReduceLROnPlateau, early stopping on validation loss, patience, epochs, batch size, seeds); tuning grids table + search budget; evaluation metrics **with formulas** (accuracy, precision, recall, F1 macro, AUC, BCE loss, McNemar statistic, bootstrap CI) | notebook §3–7, `env.json` | 1½ |
| **3 Results** | Table: comparison (mean ± std, + CIs) incl. cost columns; Table: tuning summaries (full tables in appendix); Fig.: learning curves (CNN, TCN) and classical learning curves; Fig.: ROC curves (all models); Fig.: confusion matrices; Fig.: quality-vs-latency; Table: ablation(s) (sequence length, dropout, optional optimizer/MiniRocket) | `outputs/` | 2½ |
| **4 Discussion** | Answer RQ1–RQ3 explicitly. Why classical baselines are weak (feature information loss; consistent with 1-NN ED). CNN vs TCN: difference size vs noise (CIs, McNemar), receptive-field argument, depth/dropout effects *as observed on the sampled grid*. **Error analysis**: which class is confused, hard samples, confidence of errors, what misclassified signals look like (hard_samples figure). Cost/latency and deployment implications (input contract `[batch,1,500]`, threshold 0.5, ONNX/FastAPI later). Comparison with literature (careful: different protocols). **Limitations** paragraph (F8) | notebook §12–13 | 1½ |
| **5 Conclusions and future work** | 5–7 sentences answering RQs; future work: threshold calibration, other datasets (CWRU bearing), ensembles, explainability, deployment in the microservice platform, drift monitoring | — | ½ |
| **Back matter** | Credit authorship statement; declaration of competing interest; data/code availability (FordA URL + repo), reproducibility paragraph (F1); acknowledgements | — | ¼ |
| **References** | 25–35 entries, consistent style (the reference uses Elsevier author–year). Only verified entries (§5) | §5 | 1 |
| **Appendices** | Full tuning tables; per-seed results; feature list; extra figures | `outputs/` | optional |

### Figures and tables checklist
Figs: (1) workflow; (2) CNN 1D architecture; (3) TCN block/stack with dilations; (4) EDA signals/spectra; (5) learning curves (NN); (6) ROC (all models); (7) confusion matrices; (8) quality vs latency; (9) error confidence + hard samples; (10) ablation plot(s). Tables: (1) related work; (2) dataset & split; (3) features; (4) hyper-parameter grids; (5) main comparison (± std, CI); (6) cost (train time, s/epoch, latency p50/p95, params); (7) error summary; (8) ablations. Every figure/table must be cited in the text and have a self-explanatory caption.

### Mathematical content to include
1D convolution; dilated causal convolution `y_t = Σ_{i=0}^{k−1} w_i · x_{t−d·i}`; TCN receptive field; ReLU; sigmoid + binary cross-entropy; Adam (cite, don't re-derive); accuracy/precision/recall/F1/AUC; McNemar exact test on discordant pairs; percentile bootstrap CI.

---

## 5. Bibliography (verified vs to-verify)

**Existence verified by web search during this session (title/venue/ID resolved — still double-check volume/pages in the publisher record before submission):**
1. Bai, S., Kolter, J. Z., Koltun, V. (2018). *An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling.* arXiv:1803.01271.
2. Wang, Z., Yan, W., Oates, T. (2017). *Time Series Classification from Scratch with Deep Neural Networks: A Strong Baseline.* IJCNN 2017 (IEEE doc. 7966039; arXiv:1611.06455).
3. Ismail Fawaz, H., Forestier, G., Weber, J., Idoumghar, L., Muller, P.-A. (2019). *Deep learning for time series classification: a review.* Data Mining and Knowledge Discovery 33, 917–963. DOI 10.1007/s10618-019-00619-1 (arXiv:1809.04356).
4. Dau, H. A., et al. (2019). *The UCR time series archive.* IEEE/CAA Journal of Automatica Sinica 6(6), 1293–1305. DOI 10.1109/JAS.2019.1911747 (arXiv:1810.07758).
5. Dempster, A., Petitjean, F., Webb, G. I. (2020). *ROCKET: exceptionally fast and accurate time series classification using random convolutional kernels.* Data Mining and Knowledge Discovery 34 (arXiv:1910.13051) — **check page range**.
6. *Plotting time: On the usage of CNNs for time series classification*, arXiv:2102.04179 — only for the FordA ranking quoted from its Table 22 (WEASEL 0.9765, InceptionTime 0.9689).
7. Keras example *Timeseries classification from scratch* (hfawaz), keras.io — data source and FCN reference code.
8. The raw FordA files: `https://raw.githubusercontent.com/hfawaz/cd-diagram/master/FordA/` and the UCR/UEA description page `https://www.timeseriesclassification.com/description.php?Dataset=FordA`.

**Well-known works to cite but whose exact record you must verify (DOI/venue/pages) before use:** Lea et al. 2017 (Temporal Convolutional Networks for action segmentation, CVPR); van den Oord et al. 2016 (WaveNet, arXiv:1609.03499); Yu & Koltun 2016 (dilated convolutions, ICLR); He et al. 2016 (ResNet, CVPR); Ioffe & Szegedy 2015 (batch norm); Salimans & Kingma 2016 (weight normalisation); Srivastava et al. 2014 (dropout, JMLR); Kingma & Ba 2015 (Adam); Breiman 2001 (Random Forests, Machine Learning 45); Pedregosa et al. 2011 (scikit-learn, JMLR 12); Paszke et al. 2019 (PyTorch, NeurIPS); Fawcett 2006 (ROC analysis, Pattern Recognition Letters 27); McNemar 1947 (Psychometrika 12); Dietterich 1998 (statistical tests for comparing classifiers, Neural Computation 10); Bagnall et al. 2017 (the great time series classification bake off, DMKD 31); Ismail Fawaz et al. 2020 (InceptionTime, DMKD 34); Hochreiter & Schmidhuber 1997 (LSTM) if an LSTM is added.
**Unresolved:** the *original* source of the FordA data (the Keras example points to a "FordPaper" by J. Wichard on j-wichard.de; a web search did not confirm the bibliographic record). Cite the UCR archive + the Keras/UCR description page, and add the original paper only after you have opened and verified it.
**Also cite the reference article** (Raouhi et al., 2022) in the related work as a methodological precedent (comparison of CNN architectures × optimizers with a unified evaluation protocol).

**Rules for citations:** open the source (publisher page, arXiv, DOI) before citing; copy volume/pages from the record, not from memory; every statement of a literature number needs the table/page it comes from; no "et al." without checking the author list; drop any entry you cannot verify.

---

## 6. Honesty and quality rules for the writing agent

1. Numbers come only from `outputs/*.csv|json|md` (final `full` run). Re-extract them by script; paste via code, not by hand. Keep a `paper/number_trace.csv` (number → file → cell).
2. Describe exactly what was done, including deviations (`DEVIATIONS.md`): checkpointed runner, half-grid random search, single seed in tuning, ablations scope.
3. Report mean ± std over the 3 seeds **and** bootstrap CIs; never present a single lucky run.
4. Say "not statistically distinguishable" where that is the truth.
5. Test set: used once for final evaluation; the error analysis happens after all choices were frozen — say so.
6. No unsupported causal or physical claims about engine faults.
7. Don't copy sentences from the reference article or from any source; write original text; paraphrase and cite.
8. Don't over-claim generality: one dataset, one split, CPU laptop.
9. Keep the notebook, `outputs/`, `env.json` and the paper consistent: if you re-run anything, regenerate *all* dependent tables/figures/numbers.

---

## 7. Final QA checklist and defence preparation

**QA:**
- [ ] Every number in the text/tables matches `outputs/` (spot-check 10 random numbers by hand)
- [ ] CIs and McNemar included; conclusion wording matches the statistics
- [ ] Sequence-length ablation done (or its absence justified in Limitations)
- [ ] Notebook reproducibility fixed and disclosed (F1)
- [ ] All figures 300 dpi, readable at print size, cited in text, captions complete
- [ ] All references verified; consistent style; no orphan citations
- [ ] Hardware/software environment block present; seeds and budgets stated
- [ ] Credit authorship + competing interest + data/code availability present
- [ ] PDF compiled/exported, page count within 9–13, no overflowing tables

**Likely professor questions (prepare one-sentence answers backed by files):**
1. Why these 4 models, and why is LogReg so weak? (feature information loss; matches 1-NN ED literature)
2. How did you avoid leakage? (official split, validation from train, scaler in Pipeline, test once, same partitions)
3. Is TCN really better than CNN 1D? (difference small; CIs; McNemar p = 0.275; cost ratio; why we kept it)
4. What is the receptive field and does it cover the series? (`1 + 2(k−1)(2ⁿ−1)`; k=3, n=7 → 509 ≥ 500)
5. What do the errors look like? (error analysis, hard samples, confidence)
6. What about inference latency and deployment? (batch vs single-sample p50/p95; input contract; ONNX later)
7. What would you do with more time? (other datasets, ensembles, threshold calibration, optimizer study, XAI)
