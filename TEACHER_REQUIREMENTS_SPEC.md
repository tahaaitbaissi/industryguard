#  — Round 4: the professor's 44 remarks → concrete work

Audience: local AI agent. Read together with `.md`, `PAPER_SPEC.md`, `MULTIDATASET_SPEC.md`. All earlier rules stay (no placeholders except where stated, no invented numbers/refs, test touched once per final model, every reference opened and verified, DEVIATIONS.md kept up to date). Numbers (#1–#44) below are the professor's own numbering. Priority items named by the professor: **2, 7, 8, 14, 16, 18, 23, 26, 34, 37, 41, 42** — do these first and best.

## 0. Changes to MULTIDATASET_SPEC.md (read first)

The professor's point 2 asks for **bearing and motor vibration** data and point 27 asks for **regime changes (speed, load, conditions)**. Wafer (semiconductor process sensors) is not vibration. New plan:

| Role | Dataset | Why |
|---|---|---|
| D1 | FordA (done) | original benchmark |
| D2 | **CWRU** drive-end 12 kHz (as in MULTIDATASET_SPEC §3.2) | bearing vibration, 4 loads/speeds 1797/1772/1750/1730 rpm → regime-shift protocol (#27) |
| D3 | **Paderborn University bearing data (KAt)** — preferred; vibration channel, 4 operating conditions (speed/torque/radial force), 6 healthy + 12 artificial + 14 real-damage bearings | second, different test rig; real damage; leave-bearing-out protocol (#9). Page (verified): https://mb.uni-paderborn.de/en/kat/research/bearing-datacenter/data-sets-and-download → data at https://groups.uni-paderborn.de/kat/BearingDataCenter/ , `.mat`, 20 recordings × 4 s per setting, names like `N15_M07_F10_KA01_1.mat` (code = condition + 4-char bearing). Large download: take a SUBSET and document it (e.g., 6 healthy `K001–K006`, artificial `KA*`, real `KI/KB*` as available; at least 3 bearings per class so that bearing-wise train/test is possible). |
| optional | Wafer (already downloaded) | keep only as a cheap supplementary imbalanced-binary check, clearly labelled "not vibration" |
| optional | FordB | independent test of the FROZEN v2 recipe (#8) |

If a pre-windowed Paderborn derivative is easier (UCR/UEA "FaultDetectionA/B" are said to derive from it; **[VERIFY existence, size, length, class definition, and split on timeseriesclassification.com before use — I could not confirm them]**), the agent may use it, but must state its protocol and whether its split is bearing-wise.

Protocol for D3 (decide BEFORE looking at test results; write in `outputs/Paderborn/protocol.md`): classes = {healthy, inner-race damage, outer-race damage} (drop other types or merge, document); **split by bearing code**, stratified by class (e.g., test = ≥1 bearing per class never seen in train/val, validation = separate bearings); window after split; windows 4096 samples at the native rate, optionally downsampled (document); report each operating condition separately and "cross-condition" (train on 3 conditions, test on the 4th) for #27. Artificial→real damage transfer as a secondary scenario.

Compute guard: whole round-4 must fit a laptop. Use caps (windows per recording, max epochs 100 with early stopping 10, thread count fixed). If a model is too slow, reduce its size and DOCUMENT; never silently drop it.

## 1. Global protocol upgrades (apply to ALL datasets)

- **#17 five seeds** (42, 43, 44, 45, 46) for every NN and for RF/XGBoost; report mean ± sd and per-seed table.
- **#16 equal tuning budget:** one rule for everyone: random search, **N = 20 trials per model family per dataset**, same validation set, same selection metric (macro-F1), early stopping identical for NNs. LogReg/SVM/RF/XGBoost/NN/ROCKET all get 20 trials (grids smaller than 20 are enumerated fully and noted). Log trials actually run in `outputs/<ds>/tuning_budget.csv`. This replaces the old 14/36/grid-search budgets; re-tune classical models accordingly.
- **#38 CV budget:** run the 5-fold CV with the SAME epoch budget and early stopping as the final training (not 40). For CWRU/Paderborn use grouped CV (by load for CWRU, by bearing for Paderborn), never random folds. If compute forbids, run CV on the top 2 NN configs only and say so.
- **#39 reproducibility:** `run_all.py` (or Makefile) with `--dataset --stage`, a single `configs/*.yaml` per dataset, fixed seeds, `requirements.lock` (pip freeze), saved best configs (`best_configs.json`), checkpoints (`checkpoints/`), SHA-256 of data files and result CSVs. After finishing, re-run one small end-to-end smoke test from a clean venv and record the result in `outputs/REPRODUCIBILITY.md`. State honestly which stages ran stepwise.
- **#18 equivalence tests (TOST):** predefine margin **δ = 0.01 macro-F1** (and report δ = 0.02 as sensitivity) BEFORE results. For each pair of interest (CNN vs TCN, LogReg vs RF, best-classical vs best-NN) run paired-bootstrap TOST: equivalent if the 90 % CI of Δ lies within (−δ, +δ). Report "equivalent / not equivalent / inconclusive". Also keep McNemar.
- **#19 two-source uncertainty:** report (a) test-sample bootstrap, (b) seed variance, (c) combined: nested resampling (draw a seed, then bootstrap the test set with that seed's predictions; 10 000 draws) and a variance decomposition table (share of variance from test sampling vs seeds). For CWRU/Paderborn also a recording-/bearing-level bootstrap.
- **#29 per-class metrics:** precision, recall, specificity, F1 per class, with class names as in §2 (#3). For multi-class also one-vs-rest.
- **#30 thresholds:** ROC and PR curves; choose operating points ON VALIDATION only (e.g., threshold for target recall 0.95/0.99, threshold minimising a stated cost ratio FN:FP = 1:1, 5:1, 10:1), then apply to test and report FN/FP counts. Never choose thresholds on test.
- **#31/#32 calibration:** compare temperature scaling, Platt scaling, isotonic regression (all fitted on validation only; test untouched), report NLL/Brier/ECE with 15 bins and 10 bins, plus reliability diagrams. **Explain RF's initial ECE 0.085:** bagged-tree vote fractions are under-confident near 0/1 because averaging over trees pulls probabilities toward the middle (Niculescu-Mizil & Caruana 2005 — open and verify before citing); show the reliability curve and the effect of each calibrator. Note isotonic can overfit with 721 validation points; say so.
- **#33 resources:** per model: saved model size (MB), peak RSS (psutil), CPU-seconds for training and inference, params. **Energy:** a laptop without RAPL access cannot measure it reliably; report CPU-time × nominal package power ONLY as a clearly labelled proxy (or use CodeCarbon if it works on the machine and say it is an estimate). Do not claim measured joules otherwise.
- **#34 end-to-end latency:** time the real service path: raw JSON/array → preprocessing → FFT/feature extraction → scaler → model → response, per request (batch size 1) and batched; include cold start (process launch + model load) separately from warm p50/p95/p99. Same thread count for all models; 1000 warm requests after 50 warm-up.
- **#36 service benchmark:** build a minimal REST inference service (FastAPI or Flask, `service/`) for the selected model(s); measure REST response times, throughput (req/s), p50/p95/p99 under concurrency 1/4/16 with a load script (locust or a small `requests`+threads script), CPU use. A Spring Boot front is **not** assumed to exist: if the team has one, add a proxy measurement; otherwise write "Python service measured; Spring Boot integration planned" in Limitations/Future work. Do not report Spring Boot numbers that were not measured.

## 2. Item-by-item plan

**A. Datasets and generalisation**
- **#1** Section "Choice of benchmarks": FordA = standard UCR task (3601/1320, len 500), but a single noisy-engine sensor benchmark; state exactly what generalises (methodology, representation-vs-architecture question) and what does not (physics, class semantics). Pair with D2/D3.
- **#2** D2 + D3 (§0). Results per dataset + cross-dataset table.
- **#3 class meaning:** the data do not tell us. FordA is documented only as engine-noise data with a symptom present/absent task; the UCR page does not define which label is "fault". **Do not assign a meaning.** Write: classes are "class 0 (label −1)" and "class 1 (label +1)"; add an empirical characterisation (spectral/statistical differences) and a sentence that failure-class assignment needs the data owner; per-class metrics are reported symmetrically. For CWRU/Paderborn classes are physically defined (healthy, inner, ball, outer) — use that to give the failure-class reading there.
- **#27 regime changes:** CWRU cross-load (train loads {0,1,2}, test load 3, all rotations of the held-out load; speeds 1797→1730 rpm); Paderborn cross-condition. Report degradation vs in-condition. 
- **#44** Future-work/limitations paragraph only (real plant recordings with labelled failures, drift); no experiments.

**B. Exploratory analysis (#4)** For each dataset and class: ≥6 example signals each, mean ± sd envelope per class, class-mean spectra (log scale) with CI bands, spectrogram examples, per-bin Welch/Mann-Whitney or effect size (Cohen's d) with FDR correction, kurtosis/RMS/crest-factor distributions. Figures `outputs/<ds>/eda_*.png`. Computed on TRAIN only.

**C. Features (#5, #6, #7, #8, #21, #22)**
- **#7 selection bias, #8 clean redesign.** Be explicit: v2 was designed after round-1 test results were seen, so FordA's official test set is no longer a clean test for v2. It cannot be made independent again. Mitigations (all required):
  1. Write an **automatic, train-only feature-design procedure** (`design_features.py`): spectral class-effect profile → choose band edges by rules fixed in code (e.g., cumulative effect-size mass, 16 bands) using only train(+validation via CV on train). Call it **v3**. Run it on FordA, CWRU, Paderborn, each time from that dataset's train data only. Compare v1, v2 (hand-made), v3 (automatic) on FordA test, and state that v2's number is contaminated while v3's is not (its procedure never saw test).
  2. **Frozen-recipe transfer:** evaluate the v3 recipe (not v2) on FordB (independent dataset, never used in design) if included; and on CWRU/Paderborn, where it is applied fresh.
  3. Report the contamination honestly in Methods and Limitations (what was seen, when).
- **#5/#6 contribution and importance:** per feature group ablations (time stats / low bins / bands / centroid-spread), leave-one-group-out and add-one-group-in for LogReg, RF, XGBoost; permutation importance on validation; L1/elastic-net paths; RF impurity importance (flag its bias); **SHAP** (TreeExplainer for RF/XGBoost, LinearExplainer for LogReg) on validation or test-inference-only (no refitting on test). Map important features back to frequency (Hz via sampling rate where known; otherwise bins) and to physical fault frequencies for CWRU (BPFO/BPFI/BSF/FTF from the published geometry — cite the CWRU page; verify numbers).
- **#21** v1→v2 explained band by band: add-bands-one-by-one curve of LogReg macro-F1 on validation (train-only fit), plus the class-effect profile showing bins 1–64.
- **#22** representations: FFT resolution (N-point FFT / number of retained bins: 16, 32, 64, 128, 250), STFT (window/hop grid, log-magnitude → pooled features and → 2-D→flattened for MLP), wavelet (PyWavelets: `db4`, `sym8`, level 4–6; energy per level + statistics). Compare with the same classifiers and budget (20 trials).

**D. Architectures and search (#10–#16, #23–#25)**
- **#10** Table per model: layer, input→output tensor shape (batch, channels, length), kernel, dilation, padding, params; residual connection diagram; activation, normalisation, dropout, optimiser, LR schedule, loss, batch size, epochs, early stopping. Auto-generate with a `summary()` helper so numbers are real.
- **#11** CNN depth × width study: depth {1,2,3,4,5} × filters {16, 32, 64, 128}, 5 seeds on a reduced grid if needed (document), validation-based; show params vs macro-F1.
- **#12** CNN kernel sizes {3, 5, 7, 11, 15, 21, 31, 41, 63} (extend until validation stops improving or a rule-of-thumb limit is reached); choose on validation.
- **#13** TCN: kernel {3, 5, 7} × depth {3,…,9} × dilation base {2, 3 (and constant dilation 1 as control)}; table with receptive field R, params, train time, validation macro-F1; plot macro-F1 vs R/L (R/L<1, ≈1, >1). Fix R formula for dilation base b: R = 1 + 2(k−1)·(b^n − 1)/(b − 1) for two convs per block; verify against code.
- **#14 extra models** (same 20-trial budget, 5 seeds, same splits): LSTM, GRU (1–2 layers, hidden size tuned; may need downsampled input for speed — document factor), ResNet1D (3 residual blocks, as in Wang 2017 FCN/ResNet baseline), InceptionTime (Ismail Fawaz 2020, ensemble of 5 → run a single network plus the 5-ensemble only if compute allows), ROCKET and MiniRocket (via `aeon` or `sktime`, ridge classifier). If the CPU cannot do InceptionTime-ensemble, state it and run one network.
- **#15** SVM (RBF and linear; scaled features) and XGBoost (`pip install xgboost`) on v1/v2/v3 features, same budget.
- **#23 factorial design:** architectures {LogReg, RF, XGBoost, MLP, CNN1D, TCN} × representations {raw series, v2/v3 features, log-magnitude spectrum (FFT bins), STFT, wavelet-energy}. NN on spectral inputs: MLP on features; CNN1D/TCN on the 1-D log-magnitude spectrum (treat frequency as the sequence axis). Report a macro-F1 matrix with CIs per dataset, then a two-way variance analysis (e.g., mixed-effects or simple ANOVA on seed-level scores: architecture, representation, interaction) so that the "representation vs architecture" claim (#42) is tested rather than asserted. 5 seeds.
- **#24/#25 length ablation:** truncation (first L, last L, centred) vs downsampling (factors 2, 4, 8; anti-aliased decimation vs naive stride vs average pooling) vs random crop, for CNN, TCN, LogReg-features; 5 seeds; report CIs; do this on FordA, CWRU and Paderborn windows.

**E. Robustness (#26)** Apply perturbations to TEST inputs only (models trained on clean data, no retraining; optionally also a "noise-augmented training" variant as separate rows): Gaussian noise at SNR {30, 20, 10, 5, 0} dB; random spikes/impulses; missing values (random point dropout 1/5/10/20 % and contiguous gaps, filled by zero or linear interpolation — state which); amplitude scaling ×{0.5, 0.8, 1.2, 2} and DC offset; for CWRU also speed/load shift (#27). Curves macro-F1 vs severity with 5 seeds per model; the feature-based and NN models compared. Apply the SAME perturbed arrays to every model.

**F. Errors, metrics, calibration (#28–#32)** Per model and dataset: list misclassified test samples with confidence, plot their spectra next to class means, cluster errors (shared by models? hard samples), calibration of errors (confidence histogram correct vs wrong), per-class and per-condition error rates. See §1 for #29–#32.

**G. Costs and deployment (#33–#36)** §1. Plus final **#35** justification table: constraints (latency budget, accuracy floor, memory, calibration) vs each model; justify the retained model against the numbers, and say if the choice changes per dataset.

**H. Literature and positioning (#37, #41, #42, #43)**
- **#37** Compare with published FordA results of WEASEL and InceptionTime (>96 %): **open the original sources** (Schäfer & Leser WEASEL, CIKM 2017; Ismail Fawaz et al. 2020 InceptionTime, DMKD 34; Bagnall et al. 2017 bake-off; the UCR archive paper) and copy the exact numbers, whether they use accuracy and the official split, and the number of runs. Then put in the paper a table "published vs ours" with a column "protocol differences" (official split, tuning on train via CV vs our fixed validation split, ensembles, accuracy vs macro-F1, no test-set peeking). FordA is balanced so accuracy ≈ macro-F1; give both. Also run **InceptionTime and ROCKET ourselves** on our split (§D #14) so the comparison is not only literature-vs-us. Do not claim our models are comparable unless protocols match, and say if our best (~0.94) is below the >0.96 published numbers.
- **#41 novelty:** reposition contributions: (i) frequency-representation effect with a train-only automatic feature design (v3) and a factorial architecture×representation study; (ii) leakage-aware, reproducible protocol across 3 datasets (bearing-wise/recording-wise splits, contamination disclosure); (iii) accuracy–cost–calibration trade-off including end-to-end latency. Do not claim a new architecture.
- **#42 nuance:** the "representation > architecture" statement may only be written as "on FordA, with these models and budgets…" unless the factorial results on CWRU and Paderborn support it; report where it fails.
- **#43 final comparison:** table + paragraph naming best accuracy, fastest (end-to-end), best calibrated (after calibration), best trade-off for an industrial service, per dataset and overall; justify with numbers and CIs; allow the answer to differ per dataset.
- **#20** Explain RF ≥ NN: small training set (2880), engineered features capture the discriminative band, trees insensitive to scaling, NN receptive field/representation learning needs more data; supported by (i) learning curves vs train size (5 fractions, 5 seeds), (ii) NN on spectral input from #23, (iii) TOST equivalence (#18). Words only after those results exist.
- **#40** Complete CRediT and Acknowledgements: **ask the user for the real author names and roles; never invent them.** Provide a CRediT template with the 14 standard roles; fill only roles the user confirms. Acknowledgements: supervision, SmartAI platform, public data providers (UCR/UEA, CWRU, Paderborn University KAt). Run a consistency pass: reference style, figure/table numbering, units, same number formatting, same names for models in all figures.

## 3. Execution order and priority

Tier 1 (priority items): D2/D3 setup + protocols → budgets/seeds (#16, #17) → v3 train-only design (#7, #8) → extra models (#14, #15) → factorial study (#23) → TOST + two-source CIs (#18, #19) → robustness (#26) → end-to-end latency (#34) → literature comparison (#37) → reframing (#41, #42).

Tier 2: #5, #6, #9–#13, #20–#22, #24, #25, #27–#33, #35, #36, #38, #39, #43.

Tier 3 (text): #1, #3, #40, #44, limitations.

If compute runs short, finish Tier 1 on all three datasets before starting Tier 2, and list what was not done, with the reason, in `outputs/NOT_DONE.md`. A short honest "not done" list beats unfinished fake completeness.

## 4. Paper structure changes

Abstract/Intro: three datasets, RQs: RQ1 CNN vs TCN vs classical (accuracy, calibration, cost) across datasets; RQ2 representation vs architecture (factorial); RQ3 leakage-safe protocol and contamination; RQ4 robustness and regime shift; RQ5 deployability (end-to-end latency, REST).

New/extended sections: Datasets and justification; Protocols and leakage; Feature design (v1/v2/v3, importance, SHAP); Architectures (tables with shapes); Experimental design (budgets, seeds, TOST, two-source CI); Results per dataset; Cross-dataset; Robustness; Calibration; Costs; Service benchmark; Comparison with literature; Discussion (explain RF≥NN, nuance #42); Limitations (healthy-bearing leakage, v2 contamination, no real plant data, energy proxy, no Spring Boot if absent); Reproducibility statement; CRediT; Acknowledgements.

Appendix: full hyperparameter tables, per-seed tables, CWRU/Paderborn file lists with hashes.

References: only opened-and-verified ones; keep the list in `outputs/REFERENCES_CHECKED.md` with the URL/DOI opened and the date.

## 5. Acceptance checklist (agent must tick, with file paths)

- [ ] Datasets D1–D3 with protocols files; split audits (no recording/bearing in two splits)
- [ ] 5 seeds, 20-trial budget logged for every model×dataset
- [ ] v3 train-only design + disclosure of v2 contamination in the paper
- [ ] LSTM, GRU, ResNet1D, InceptionTime, ROCKET/MiniRocket, SVM, XGBoost results (or documented reduction)
- [ ] Factorial matrix + variance analysis
- [ ] TOST (δ=0.01, 0.02), two-source CIs, variance decomposition
- [ ] Robustness curves; regime-shift results (CWRU loads, Paderborn conditions)
- [ ] Calibration comparison (temperature/Platt/isotonic) + RF-ECE explanation
- [ ] End-to-end latency + REST benchmark (measured only)
- [ ] Literature table (WEASEL/InceptionTime) with verified numbers and protocol differences
- [ ] CRediT filled only with names given by the user
- [ ] `REPRODUCIBILITY.md`, `NOT_DONE.md`, `REFERENCES_CHECKED.md`, updated `DEVIATIONS.md`
- [ ] new `paper.pdf`, CSVs, figures delivered
