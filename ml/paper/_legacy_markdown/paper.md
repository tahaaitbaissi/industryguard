# Temporal convolutional networks versus 1D CNNs for industrial engine-noise classification: a reproducible, cost-aware comparison with classical baselines on FordA

**Authors.** [Student names], supervised by [Supervisor name]
**Affiliation.** [University / Department], [City], [Country]
**Corresponding author.** [email]

---

## Abstract

Detecting an engine condition from a raw vibration or acoustic recording is a canonical industrial time-series problem, and the literature usually reports that deep convolutional models outperform classical classifiers. We test that claim under a protocol designed to remove the usual confounds. Using the FordA benchmark (3,601 training and 1,320 test series of 500 samples, balanced binary task), we compare four families under identical partitions, identical decision threshold and identical tuning budgets: logistic regression and a random forest on handcrafted features, a 1D CNN, and a temporal convolutional network (TCN) with dilated causal convolutions. The official test set is evaluated once, after all choices are frozen, and results are reported as the mean of three seeds with 10,000-resample bootstrap confidence intervals. Two findings stand out. First, the choice of feature representation dominates the choice of architecture: with a 24-feature descriptor built from eight coarse spectral bands, the classical models reach only 0.689 and 0.762 macro-F1, but a 92-feature descriptor that resolves the FFT bins where the class information actually lives lifts them to 0.934 and 0.938 — a gain of 0.18–0.25 macro-F1 that is far outside any confidence interval. Second, once representations are matched, the four model families are statistically indistinguishable on the test set: the best mean macro-F1 is 0.938 (random forest) and the TCN reaches 0.936, with paired-bootstrap 95% intervals for every difference between the selected models spanning zero (smallest p = 0.56) and McNemar's test on the CNN–TCN pair giving p = 0.615. Because the accuracy differences are within noise, the decision must be made on cost: the random forest trains in about two seconds and needs no GPU, the TCN needs roughly 40 minutes per seed on a laptop CPU. We therefore retain the logistic regression for the inference service, and we argue that FordA is too small and too easy for architecture choice to be the dominant lever. All code, checkpoints, per-seed results and figures are released, and every reported number is traceable to an output file.

**Keywords:** time-series classification; temporal convolutional network; 1D CNN; FordA; industrial monitoring; feature engineering; reproducibility; calibration

---

## 1. Introduction

Industrial equipment emits vibration, acoustic and current signals whose shape carries information about its condition. A monitoring platform that flags abnormal behaviour must therefore solve a time-series classification problem: given a fixed-length window of sensor samples, decide whether the machine is in the nominal state or in a state associated with a known issue. The IndustryGuard Smart project builds such a platform, in which a Python inference service receives a window, returns a class and a score, and stores the alert together with that score. The first engineering question is which classifier to put behind that interface.

A large body of work answers "a deep convolutional network". One-dimensional convolutional networks learn local motifs directly from the raw signal, and the strong-baseline study of Wang et al. [2] showed that a plain fully convolutional network is competitive with much more elaborate designs. Temporal convolutional networks (TCNs) extend the idea with dilated causal convolutions, which grow the receptive field exponentially with depth while keeping the parameter count linear [1,12]. Both are natural candidates for a 500-sample sensor window.

The empirical claim that deep models beat classical ones, however, is usually established under conditions that favour them. Classical baselines are often given a handful of summary statistics, while the network sees the raw series; the comparison then measures the representation as much as the architecture. Tuning budgets differ; the test set is sometimes consulted during model selection; and single-run differences of one or two points are reported without uncertainty. On small benchmark datasets these choices can easily reverse a conclusion.

This paper asks what happens when those confounds are removed. We use FordA, a balanced binary benchmark of engine noise distributed with the UCR archive [4], and we hold everything constant except the model: one fixed split, one validation carve-out used for every tuning decision, one decision threshold, three seeds, and a single evaluation on the official test set. We report bootstrap confidence intervals and paired tests rather than point estimates alone. We also report the cost of each model, because the target deployment is a CPU-only inference service and a fraction of a macro-F1 point is worth much less than an order of magnitude in latency.

Our contributions are:

1. **A leakage-free, cost-aware protocol** for comparing classical and deep time-series classifiers, with the official test set touched exactly once and all tuning done on a stratified 20% carve-out of the training file.
2. **Evidence that feature resolution, not architecture, drives the headline result on FordA.** A descriptor that resolves the discriminative part of the spectrum raises logistic regression from 0.689 to 0.934 macro-F1 and a random forest from 0.762 to 0.938, closing a gap that a coarse descriptor falsely attributes to model class.
3. **A statistically honest model comparison.** With matched representations, the 1D CNN, the TCN and the two classical models are not distinguishable on the test set (paired-bootstrap intervals include zero; McNemar p = 0.615 for CNN vs TCN). We state this explicitly instead of claiming a winner.
4. **A calibration and cost analysis** suited to an alerting service: NLL, Brier score and expected calibration error before and after temperature scaling, plus batch and single-sample latency, parameter counts and seconds per epoch.
5. **A reproducible artefact**: code, checkpoints, per-seed JSON results, tuning tables, figures and a number-trace file.

The paper is organised as follows. Section 2 describes the models, the dataset, the related work and the experimental protocol. Section 3 reports the results. Section 4 discusses them and states the limitations. Section 5 concludes.

---

## 2. Materials and methods

### 2.1. Models

**Logistic regression (baseline).** A linear model on a feature vector **f** ∈ ℝ<sup>d</sup>, with probability p(y = 1 | **f**) = σ(**w**<sup>T</sup>**f** + b), where σ(z) = 1/(1 + e<sup>−z</sup>). It is trained by minimising the L2-regularised (or L1-regularised) binary cross-entropy; the inverse regularisation strength C is tuned. It is the simplest reasonable baseline and it makes the contribution of the features directly visible.

**Random forest.** An ensemble of T decision trees, each grown on a bootstrap sample of the training set with a random subset of features considered at each split [13]. The predicted probability is the average of the leaf frequencies over the trees. It is invariant to monotone feature transformations, so it needs no scaling, and it captures non-linear interactions that a linear model cannot. The number of trees, the maximum depth and the minimum leaf size are tuned.

**1D CNN.** Three blocks of Conv1d(64 filters, kernel k) → BatchNorm [14] → ReLU, followed by global average pooling over time and a linear layer producing one logit. A 1D convolution at layer l computes

  <i>h</i><sub><i>l</i></sub>(<i>t</i>) = ReLU( Σ<sub><i>i</i>=0</sub><sup><i>k</i>−1</sup> <i>w</i><sub><i>i</i></sub> · <i>h</i><sub><i>l</i>−1</sub>(<i>t</i> + <i>i</i> − <i>k</i>/2) ),

so each filter learns a local motif of length k; stacking blocks composes motifs into longer patterns. Global average pooling makes the head independent of the series length and keeps the parameter count small. Kernel size, dropout and learning rate are tuned.

**Temporal convolutional network.** A stack of residual blocks, each containing two dilated causal convolutions with weight normalisation [15], ReLU and dropout [16], plus a 1×1 residual connection. The dilated convolution is

  <i>y</i><sub><i>t</i></sub> = Σ<sub><i>i</i>=0</sub><sup><i>k</i>−1</sup> <i>w</i><sub><i>i</i></sub> · <i>x</i><sub><i>t</i> − <i>d</i>·<i>i</i></sub>,

with dilation d = 2^ℓ at level ℓ. Left padding followed by removal of the right-hand "chomp" keeps the convolution causal, so the representation at time t depends only on samples up to t. With two convolutions per block, the receptive field of a stack of n levels is

  <i>R</i> = 1 + 2(<i>k</i> − 1)(2<sup><i>n</i></sup> − 1).

For k = 3 and n = 7, R = 509, which covers the 500-sample series; k = 5 with n = 6 gives 505; n = 8 gives R = 1,021, i.e. a receptive field twice the series length. The classification head reads the last time step (pooling = last) and applies a linear layer. Depth, kernel size and dropout are tuned. Figure 1 sketches both architectures.

Both networks are trained with Adam [17] on the binary cross-entropy with logits, with a ReduceLROnPlateau schedule on validation loss and early stopping (patience 12) that restores the best weights.

<figure>
<img src="figs/fig02_architectures.png" alt="Architectures">
<figcaption><b>Fig. 1.</b> The two convolutional models. (a) The 1D CNN stacks three Conv–BatchNorm–ReLU blocks with 64 filters and global average pooling; the kernel size is tuned (selected k = 11). (b) The TCN stacks residual blocks whose dilation doubles at each level, so the receptive field R = 1 + 2(k−1)(2<sup>n</sup>−1) grows exponentially with depth while the parameter count grows linearly; with k = 3 and n = 7, R = 509 covers the 500-sample window.</figcaption>
</figure>

### 2.2. Dataset

FordA is distributed by the UCR/UEA archive [4] and is the dataset used by the Keras "timeseries classification from scratch" example [7]. Each series is a window of engine noise measured by a motor sensor, sampled at 500 points, and the task is to decide whether a specific engine issue is present. The archive provides an official train/test split of 3,601 and 1,320 series. The training file contains 1,846 series of class 0 (label −1) and 1,755 of class 1 (label +1); the test file contains 681 and 639. The task is therefore balanced, and accuracy is interpretable, although we also report macro-F1 and AUC.

The series are already z-normalised: the per-series mean lies in [−0.000, 0.000] and the per-series standard deviation in [0.999, 0.999] (measured on the training file). There are no missing values, no exact duplicate series inside the training file, and no test series that also appears in the training file. The maximum absolute amplitude is 5.06, with a single series exceeding 5; we keep it, since it is a plausible transient rather than a data error.

Two caveats matter for interpretation. First, the archive does not state which of the two labels corresponds to the faulty condition, so we refer to "class 0 (label −1)" and "class 1 (label +1)" throughout and make no physical claim about either. Second, FordA contains no engine or recording identifier, so a random split cannot guarantee that series from the same engine stay on one side. This is a limitation of the benchmark, not of the protocol; we return to it in Section 4.

### 2.3. Related work

**Deep time-series classification.** The review of Ismail Fawaz et al. [3] covers the main deep architectures for time-series classification and reports that fully convolutional networks and residual networks are strong, hard-to-beat baselines. Wang et al. [2] introduced the FCN/ResNet strong baseline that the Keras FordA example follows. InceptionTime [26] later combined several inception modules and reached state-of-the-art accuracy on many UCR datasets, and ROCKET [5] showed that a large bank of random convolutional kernels followed by a linear classifier is both extremely fast and highly accurate. These results already suggest that representation and kernel design matter more than depth alone, which is the hypothesis we test here from the opposite direction: keeping the model simple and improving the representation.

**Temporal convolutional networks.** Dilated convolutions were popularised by WaveNet [12] and formalised as an alternative to recurrent networks by Yu and Koltun [11]. Bai et al. [1] evaluated TCNs against LSTMs and GRUs across sequence-modelling tasks and found TCNs to be competitive or better while being easier to parallelise. Lea et al. [10] applied temporal convolutional networks to action segmentation. Our TCN follows the same residual, dilated, causal design.

**FordA in the literature.** FordA is a standard UCR benchmark. The archive reports an error rate of about 0.33 for a 1-nearest-neighbour classifier with Euclidean distance, i.e. roughly 0.67 accuracy [4]. The comparison of Barroquero et al. [6] lists WEASEL at 0.9765 and InceptionTime at 0.9689 accuracy on FordA. These numbers are not directly comparable with ours: they come from different resampling protocols, sometimes from the older split whose train/test sizes are reversed, and from methods with much larger tuning budgets. We use them only as a sanity band — a model near 0.50 would indicate a bug, and a model far above 0.98 would indicate leakage.

**Methodological precedent.** Raouhi et al. [8] compared CNN architectures and optimisation techniques for olive-disease classification under a unified protocol, and their structure — models, dataset, related work, experimental setup, results, discussion — is the template we follow. Our contribution differs in that we treat representation and cost as first-class variables and attach uncertainty to every comparison.

Table 1 summarises the comparison.

**Table 1.** Representative reported results on FordA and the present study. Protocols differ (resampling, tuning budget, split version); the numbers are indicative only.

| Study | Method | FordA accuracy | Protocol note |
|---|---|---|---|
| UCR archive [4] | 1-NN, Euclidean | ≈ 0.67 (error 0.3348) | archive default |
| Barroquero et al. [6] | WEASEL | 0.9765 | as reported in that comparison |
| Barroquero et al. [6] | InceptionTime | 0.9689 | as reported in that comparison |
| This work | Random forest, v2 features | 0.9384 | official split, 3 seeds, test once |
| This work | TCN, 7 levels | 0.9361 | official split, 3 seeds, test once |
| This work | 1D CNN, k = 11 | 0.9353 | official split, 3 seeds, test once |
| This work | Logistic regression, v2 features | 0.9343 | official split, 3 seeds, test once |

### 2.4. Experimental setup

**Workflow.** Figure 2 shows the pipeline: data integrity checks, a split fixed once, two feature representations for the classical models and raw series for the networks, tuning on validation only, final training with three seeds, a single test evaluation, then metrics, calibration, error analysis and ablations. The test set is not used for any decision; the error analysis is performed after all choices are frozen.

<figure>
<img src="figs/fig01_workflow.png" alt="Workflow">
<figcaption><b>Fig. 2.</b> Experimental workflow. The official test set is used once, in the single evaluation step; every tuning, early-stopping and feature-design decision is made on the validation carve-out of the training file.</figcaption>
</figure>

**Split.** The official test file is kept untouched. A stratified 20% of the official training file is carved out as validation with seed 42, giving 2,880 training series and 721 validation series (48.8% and 48.7% of class 1). The indices are saved to disk and reused by every model, so all comparisons share exactly the same partitions.

**Features.** Two representations are used, and we report both. The first, denoted v1, is the pre-registered 24-feature descriptor: ten time-domain statistics (maximum, minimum, peak-to-peak, RMS, skewness, kurtosis, zero-crossing count, mean absolute first difference, standard deviation of the first difference, lag-1 autocorrelation), five quantiles, a spectral centroid and the relative energy in eight equal bands spanning FFT bins 1–250. The second, denoted v2, was designed after inspecting the training-set spectrum and the weak v1 results; it keeps the ten time-domain statistics and replaces the coarse spectral block with the log-magnitude of FFT bins 1–64 (64 features), the relative energy in 16 bands covering the same range, and the spectral centroid and spread, for 92 features in total. The choice between v1 and v2 is made on validation only, and both are reported so that the effect of the representation is visible.

**Why v2 is motivated.** Averaged over the training file, 97.4% of the squared standardised class effect in the spectrum lies in bins 1–64, and 64.3% in bins 33–64 alone. The v1 descriptor splits bins 1–250 into eight equal bands, so almost all of that information is compressed into one or two of its 24 features. The v2 descriptor resolves the region where the effect lives. Figure 3 shows the mean spectra and the per-bin effect.

<figure>
<img src="figs/fig03_eda.png" alt="EDA">
<figcaption><b>Fig. 3.</b> Exploratory analysis on the training file. (a) One series per class; the two are visually similar in the time domain. (b) Mean magnitude spectrum per class on a logarithmic scale; the classes separate mainly in bins 1–64 (shaded). (c) Standardised class effect per FFT bin, computed on the training file only. Bins 1–64 carry 97.4% of the squared effect, which is the region the v2 descriptor resolves and the v1 descriptor compresses into one band.</figcaption>
</figure>

**Tuning.** All hyper-parameters are selected on the validation set, by macro-F1 with AUC as tie-breaker. Logistic regression tunes C over {0.01, 0.1, 1, 10, 100, 1,000, 10,000} and the penalty over {L1, L2}; the random forest tunes the number of trees over {300, 500, 800}, the maximum depth over {None, 10, 20, 30} and the minimum leaf size over {1, 2, 3}; the CNN tunes the kernel over {3, 5, 7, 9, 11}, dropout over {0, 0.3} and learning rate over {10⁻³, 3·10⁻⁴}. The classical grids are searched exhaustively (14 and 36 configurations). The CNN is searched over six configurations spanning the round-1 grid and its extended boundary; the TCN uses the six round-1 configurations (depths 5–7) plus two targeted trials at depth 8, where the receptive field becomes 1,021 and therefore twice the series length. All network trials use 40 epochs and patience 12, and the two networks receive the same per-trial budget. A configuration found in the extended search replaces the round-1 one only if it improves validation macro-F1 by at least 0.003, a margin fixed before the search to avoid chasing noise.

**Final training and evaluation.** Each selected configuration is retrained with seeds 0, 1 and 2. Neural networks use early stopping on validation loss with a maximum of 100 epochs and restore the best weights; classical models are deterministic given their seed. Each seed is evaluated once on the official test set, and all reported metrics are the mean and standard deviation over the three seeds. Figures use the first seed, and this is stated in each caption.

**Metrics.** With TP, FP, FN and TN the confusion counts at threshold 0.5, we report accuracy (TP + TN)/N, precision TP/(TP + FP), recall TP/(TP + FN), macro-F1 (the unweighted mean of the F1 of both classes) and the area under the ROC curve. For calibration we report the negative log-likelihood, the Brier score and the expected calibration error with 15 equal-width bins, before and after temperature scaling fitted on the validation set. For the model comparison we use a percentile bootstrap over test series with 10,000 resamples (resampling series, recomputing the metric, and averaging over the three seeds), a paired bootstrap for the difference between two models on the same resamples, and McNemar's exact test on the discordant pairs of the first seed. Cost is reported as training time, seconds per epoch, parameter count, batch latency per sample and single-sample p50/p95 latency, measured on the same machine with 8 and 1 intra-op threads.

**Hardware and software.** All experiments ran on a laptop with an Intel Core i7-1365U (2 performance and 8 efficiency cores), 32 GB of RAM and integrated Intel Iris Xe graphics, so training was CPU-only. The software stack was Python 3.15, PyTorch 2.14.1 (CPU build), scikit-learn 1.9.1, NumPy 2.5.4, pandas 3.1.0 and SciPy 1.18.1; versions and budgets are recorded in `outputs/env.json`. Training used 8 PyTorch threads and no data-loader workers.

**Reproducibility and deviations.** The full experiment takes several hours on this CPU, and a single monolithic notebook execution exceeds the per-cell timeout of the execution harness. The run was therefore executed in checkpointed chunks by a script that contains the same code, grids, seeds and budgets as the notebook, writing one result file per seed. We verified the equivalence of the two code paths: the feature extractor is bit-identical, the network checkpoints load strictly into the canonical implementation and reproduce the saved test probabilities to within 2·10⁻⁸, and both TCN implementations produce identical outputs and identical three-epoch training trajectories from the same seed (`outputs/round2/parity_check.md`). The notebook can be re-executed from the saved checkpoints, and all deviations are logged in `outputs/DEVIATIONS.md`.

---

## 3. Results

### 3.1. The feature representation dominates the architecture

Table 2 compares the two feature sets with the same models, splits, tuning protocol and evaluation.

**Table 2.** Effect of the feature representation. Test metrics are the mean over three seeds; the interval is a 95% percentile bootstrap over 1,320 test series (10,000 resamples).

| Model | Features | Validation macro-F1 | Test macro-F1 [95% CI] | Test AUC |
|---|---|---|---|---|
| Logistic regression | v1 (24) | 0.7030 | 0.6893 [0.6642, 0.7141] | 0.7799 |
| Logistic regression | v2 (92) | 0.9320 | 0.9343 [0.9204, 0.9471] | 0.9834 |
| Random forest | v1 (24) | 0.7545 | 0.7621 [0.7394, 0.7841] | 0.8548 |
| Random forest | v2 (92) | 0.9223 | 0.9384 [0.9250, 0.9508] | 0.9820 |

The gain is large and unambiguous. Logistic regression improves by 0.245 macro-F1 and the random forest by 0.176; the paired bootstrap intervals for both differences are far from zero (both p < 0.0001, Table 4). The v2 random forest also improves on the v2 logistic regression, but not significantly (Δ = −0.004, p = 0.56).

This result reframes the rest of the comparison. The round-1 conclusion — that classical models are far behind convolutional networks — was an artefact of a descriptor that discarded the discriminative part of the spectrum. Once the representation resolves bins 1–64, a linear model on 92 features is within one point of the best network.

### 3.2. Matched comparison and statistical significance

Table 3 reports the main comparison for the selected configurations; the CNN row uses the configuration selected by the extended search, and the other rows use the configuration selected on validation.

**Table 3.** Main comparison on the official test set (mean ± standard deviation over three seeds; the 95% bootstrap intervals are in Table 2 for the v2 models and in `outputs/round2/bootstrap_ci.csv` for all of them). Latency is single-sample p50 with 8 threads; training time is per seed.

| Model | Accuracy | Macro-F1 | AUC | Train (s) | Latency p50 (ms) | Params |
|---|---|---|---|---|---|---|
| Logistic regression (v2) | 0.9343 ± 0.0004 | 0.9343 ± 0.0004 | 0.9834 | 0.09 | 1.19 | 93 |
| Random forest (v2) | 0.9384 ± 0.0009 | 0.9384 ± 0.0009 | 0.9820 | 1.71 | 25.60 | 800 trees |
| 1D CNN (k = 11) | 0.9354 ± 0.0012 | 0.9353 ± 0.0012 | 0.9843 | 506 | 1.61 | 91,457 |
| TCN (7 levels) | 0.9361 ± 0.0037 | 0.9361 ± 0.0037 | 0.9832 | 2501 | 4.87 | 41,025 |

All four selected models lie within 0.005 macro-F1 of one another. Table 4 gives the paired bootstrap for the differences: every interval between two selected models includes zero. McNemar's exact test on the first seed agrees: TCN vs CNN gives 29 versus 34 discordant pairs (p = 0.615); RF v2 vs TCN gives 36 versus 36 discordant pairs (p = 1.000); RF v2 vs CNN gives 33 versus 38 discordant pairs (p = 0.635). The correct statement is therefore that the four models are not statistically distinguishable on this test set, not that one is superior.

Seed-to-seed standard deviations of test macro-F1 are 0.0004 for the logistic regression, 0.0009 for the random forest, 0.0012 for the 1D CNN and 0.0037 for the TCN. The deeper models vary more, which is consistent with early stopping on a 721-series validation set.

**Table 4.** Paired bootstrap of the difference in macro-F1 between selected pairs (seed-0 probabilities, 10,000 paired resamples). A negative Δ means the first model scores lower.

| Comparison | Δ macro-F1 | 95% CI | p |
|---|---|---|---|
| RF v2 − RF v1 | +0.176 | [+0.153, +0.199] | < 0.0001 |
| LogReg v2 − LogReg v1 | +0.245 | [+0.218, +0.272] | < 0.0001 |
| CNN k=11 − CNN k=7 | +0.004 | [-0.005, +0.013] | 0.40 |
| TCN − CNN | +0.004 | [-0.008, +0.016] | 0.53 |
| RF v2 − TCN | -0.000 | [-0.013, +0.013] | 0.98 |
| RF v2 − CNN | +0.004 | [-0.009, +0.016] | 0.57 |
| LogReg v2 − RF v2 | -0.004 | [-0.017, +0.010] | 0.56 |

<figure>
<img src="figs/fig05_roc.png" alt="ROC">
<figcaption><b>Fig. 4.</b> ROC curves on the official test set (first seed). The inset zooms on the high-specificity region, where the curves are almost superimposed; the AUC differences between the four selected models are within the bootstrap interval.</figcaption>
</figure>

<figure>
<img src="figs/fig06_confusion.png" alt="Confusion matrices">
<figcaption><b>Fig. 5.</b> Confusion matrices on the official test set (first seed), for the four selected models. Counts are absolute; F1 is computed from the displayed matrix, so it is the first-seed value and can differ by a few thousandths from the three-seed mean in Table 3.</figcaption>
</figure>

### 3.3. Hyper-parameter sensitivity

**Kernel size (CNN).** The extended search shows a monotone effect: validation macro-F1 is 0.908 at k = 3, 0.925 at k = 7, 0.939 at k = 9 and 0.943 at k = 11 (Table 5). The round-1 grid stopped at 7, so the round-1 CNN was under-parameterised for this signal. Because the optimum sits on the new boundary, we cannot claim that 11 is optimal; a longer kernel remains plausible.

**Table 5.** CNN kernel-size sensitivity (validation, one seed per trial, 40 epochs).

| Kernel | Dropout | Validation macro-F1 | Validation AUC | Epochs |
|---|---|---|---|---|
| 3 | 0.3 | 0.9081 | 0.9730 | 40 |
| 7 | 0.0 | 0.9251 | 0.9819 | 40 |
| 9 | 0.0 | 0.9389 | 0.9828 | 40 |
| 11 | 0.0 | 0.9431 | 0.9862 | 38 |
| 9 | 0.3 | 0.9348 | 0.9831 | 40 |
| 11 | 0.3 | 0.9389 | 0.9851 | 40 |

<figure>
<img src="figs/fig04_learning_curves_nn.png" alt="Learning curves">
<figcaption><b>Fig. 6.</b> Training and validation loss (top) and accuracy (bottom) per epoch for the 1D CNN (left) and the TCN (right), from an additional run with the same seed and budget as the final models. The TCN stays at chance level (loss ≈ ln 2) for about five epochs before the dilated stack starts to fit, and its validation loss plateaus around 0.19 while the CNN reaches about 0.18.</figcaption>
</figure>

<figure>
<img src="figs/fig04_learning_curves_classical.png" alt="Classical learning curves">
<figcaption><b>Fig. 7.</b> Macro-F1 as a function of the number of training series for the two classical models on the v2 descriptor (3-fold cross-validation inside the training file). Both are close to saturation at the full training size, which is consistent with the small gap between their validation and test scores.</figcaption>
</figure>

**Depth and receptive field (TCN).** Validation macro-F1 as a function of depth was n = 5 (R = 125) reaches 0.9084 (range 0.8252–0.9084 over 2 trials); n = 6 (R = 253) reaches 0.8958 (range 0.8958–0.8958 over 1 trial); n = 7 (R = 509) reaches 0.9293 (range 0.9195–0.9293 over 3 trials); n = 8 (R = 1021) reaches 0.9182 (range 0.9182–0.9182 over 1 trial). The best score is obtained at n = 7 (R = 509), the shallowest configuration whose receptive field covers the 500-sample series; the two shallower configurations (R = 125 and 253) are clearly worse, which is the expected signature of a truncated receptive field. Increasing depth to n = 8 (R = 1,021), i.e. twice the series length, reduced the best validation score to 0.9182 (-0.0111), so the extra depth does not help once the receptive field covers the window.

**Dropout.** Dropout did not change the ranking of the CNN configurations (0.943 with and 0.939 without at k = 11 and k = 9 respectively), and the TCN was trained with 0.3 throughout the selected configuration. At the best kernel size, dropout 0.0 and 0.3 give validation macro-F1 of 0.9431 and 0.9389 respectively, a difference well inside the seed noise; dropout therefore acts as a regulariser that neither helps nor hurts at this scale.

Figure 6 shows the epoch-wise learning curves of both networks and Figure 7 the learning curves of the classical models on the v2 descriptor. The networks converge within roughly 40–90 epochs, and the TCN spends about five epochs at chance level before the dilated stack starts to fit, which is typical of deep residual stacks with weight normalisation.

**Sequence length.** Table 6 reports the ablation requested by the brief: the selected CNN and TCN configurations trained on the full 500 samples, on a ×2 down-sampled version (250 samples) and on the first 250 samples only, all evaluated on validation.

**Table 6.** Sequence-length ablation (validation macro-F1, one seed, tuning budget).

| Model | 500 (full) | 250 (down-sampled) | 250 (truncated) |
|---|---|---|---|
| 1D CNN | 0.9459 | 0.9459 | 0.9096 |
| TCN | 0.9293 | 0.9348 | 0.8904 |

Down-sampling changes validation macro-F1 by +0.0000 for the CNN and +0.0055 for the TCN, while keeping only the first half changes it by -0.0362 and -0.0389 respectively. Down-sampling is therefore close to harmless, which is consistent with the class information sitting in low-frequency bins that survive decimation. Figure 8 shows the three conditions side by side.

<figure>
<img src="figs/fig10_ablation.png" alt="Sequence length ablation">
<figcaption><b>Fig. 8.</b> Sequence-length ablation on the validation set (one seed, tuning budget): full 500-sample window, ×2 down-sampling to 250 samples, and truncation to the first 250 samples. The TCN keeps a receptive field of 509 even on the 250-sample inputs, which makes it oversized for the shortened series.</figcaption>
</figure>

### 3.4. Calibration

Table 7 reports the calibration of the test predictions before and after temperature scaling fitted on the validation set.

**Table 7.** Calibration on the test set (mean over three seeds). T is the temperature fitted on validation; T < 1 sharpens an under-confident model.

| Model | NLL before | NLL after | Brier before | Brier after | ECE before | ECE after | T |
|---|---|---|---|---|---|---|---|
| Logistic regression (v2) | 0.1703 | 0.1690 | 0.0468 | 0.0472 | 0.0183 | 0.0134 | 1.19 |
| Random forest (v2) | 0.2173 | 0.1695 | 0.0582 | 0.0479 | 0.0850 | 0.0188 | 0.53 |
| 1D CNN (k = 11) | 0.1603 | 0.1625 | 0.0458 | 0.0460 | 0.0258 | 0.0242 | 0.87 |
| TCN | 0.1718 | 0.1685 | 0.0473 | 0.0472 | 0.0251 | 0.0210 | 1.17 |

Figure 9 shows the reliability diagrams. The logistic regression and the TCN are already well calibrated (ECE 0.018 and 0.025). The random forest is the outlier: its averaged leaf frequencies are under-confident, with an ECE of 0.085, and a single temperature parameter halves the NLL (0.217 → 0.170) and cuts the ECE to 0.019. The CNN is slightly over-confident and temperature scaling does not help it. For the alerting service, this matters: a score that is stored with an alert should mean what it says, and temperature scaling is a one-parameter, validation-only correction.

<figure>
<img src="figs/fig09_calibration.png" alt="Reliability diagrams">
<figcaption><b>Fig. 9.</b> Reliability diagrams on the test set (first seed) before temperature scaling, with the mean ECE before and after the correction. Points above the diagonal indicate under-confidence; the random forest is strongly under-confident and is corrected by a single temperature fitted on validation.</figcaption>
</figure>

### 3.5. Cost

Training cost spans three orders of magnitude. The logistic regression fits in 0.09 s, the random forest in 1.71 s, the 1D CNN in 506 s and the TCN in 2501 s per seed; the TCN's cost is dominated by its depth (18.7 s per epoch). At inference, single-sample latency with 8 threads is 1.19 ms for the logistic regression, 25.60 ms for the random forest, 1.61 ms for the CNN and 4.87 ms for the TCN; batch throughput is 0.107, 0.669 and 1.779 ms per sample respectively. The round-1 figure of 64 ms for the random forest was thread start-up overhead with n_jobs = -1, not model cost; measured with n_jobs = 1 the model is far cheaper. With one thread, the two networks slow down by a factor of about 0.5 (TCN), which is the relevant number if the service is deployed on a single core. Figure 10 plots quality against latency.

<figure>
<img src="figs/fig07_quality_cost.png" alt="Quality vs cost">
<figcaption><b>Fig. 10.</b> Test macro-F1 (mean over three seeds, error bars are 95% bootstrap intervals) against single-sample latency (p50, 8 threads, logarithmic scale). All selected models lie within one point of macro-F1 while their latency spans roughly one order of magnitude; no model dominates on both axes.</figcaption>
</figure>

### 3.6. Error analysis

Table 8 reports the per-class errors of the first seed, and Figure 11 shows the per-class error rates, the confidence of wrong predictions and a non-stationarity statistic.

**Table 8.** Error summary on the test set (first seed).

| Model | Errors | Error rate | Recall class 0 | Recall class 1 | 0 → 1 | 1 → 0 |
|---|---|---|---|---|---|---|
| Logistic regression (v1) | 410 | 0.3106 | 0.6344 | 0.7480 | 249 | 161 |
| Random forest (v1) | 314 | 0.2379 | 0.7254 | 0.8013 | 187 | 127 |
| 1D CNN (k = 7) | 92 | 0.0697 | 0.9251 | 0.9358 | 51 | 41 |
| TCN | 82 | 0.0621 | 0.9310 | 0.9452 | 47 | 35 |

The corrected-feature models make far fewer errors than the v1 baselines: 87 for the v2 logistic regression and 82 for the v2 random forest, against 410 and 314 for their v1 counterparts. The v1 logistic regression is strongly asymmetric (recall 0.634 on class 0 versus 0.748 on class 1), the pattern a linear model on a coarse descriptor produces. The selected models are balanced: the CNN makes 87 errors and the TCN 82. Misclassified series are not more non-stationary than correctly classified ones: the median ratio of second-half to first-half energy is 1.07 for TCN errors versus 0.98 for correct predictions (Mann–Whitney p = 0.63), and 1.00 versus 0.98 for the CNN (p = 0.82). The remaining errors are therefore not concentrated in an easily detectable family of signals, so a simple pre-filter is unlikely to remove them.

<figure>
<img src="figs/fig08_errors.png" alt="Error analysis">
<figcaption><b>Fig. 11.</b> Error analysis on the test set (first seed). (a) Per-class error rate: the v1 baselines are strongly asymmetric, the selected models are balanced. (b) Confidence of the wrong predictions. (c) Ratio of second-half to first-half energy for misclassified (coloured) and correctly classified (faint) series; the distributions overlap, so the errors are not explained by a simple non-stationarity statistic.</figcaption>
</figure>

---

## 4. Discussion

**RQ1 — How do the four families compare?** Under a matched protocol, the two deep models and the two classical models on the corrected features are statistically indistinguishable. The best mean macro-F1 is 0.938 (random forest) and the lowest of the four is 0.934 (logistic regression), a spread of less than half a point, with paired-bootstrap intervals that all include zero. The v1 classical baselines, by contrast, are clearly and significantly worse (0.689 and 0.762). The comparison therefore depends far more on the representation than on the model family. This is consistent with the UCR 1-NN baseline of about 0.67 accuracy [4]: summary statistics that discard phase and fine spectral shape cannot compete, while a descriptor that preserves the discriminative band can.

**RQ2 — How sensitive are the networks to their hyper-parameters?** The CNN is strongly sensitive to kernel size, monotonically improving from k = 3 to k = 11, which is the signature of a receptive field that was too short in the round-1 grid. The TCN is sensitive to depth in the same direction: configurations whose receptive field does not cover the series lose several points, and the selected seven-level configuration has a receptive field of 509, just above the series length. The sequence-length ablation tests this directly: down-sampling to 250 samples changes validation macro-F1 by +0.0000 for the CNN and +0.0055 for the TCN, while truncating to the first 250 samples changes it by -0.0362 and -0.0389. Under truncation the TCN, whose receptive field is twice the shortened series length, degrades slightly more than the CNN, which is the oversizing effect predicted by the receptive-field formula; under down-sampling neither model loses accuracy, so the loss under truncation is due to discarding half the window rather than to the reduced sampling rate. Dropout, by contrast, changes results by less than the seed-to-seed spread in the configurations we sampled.

**RQ3 — What is the accuracy–cost trade-off?** The four selected models span more than four orders of magnitude in training cost and a factor of about twenty in single-sample latency, for a difference in macro-F1 that is not statistically resolvable. The random forest trains in under two seconds but is the slowest at inference (25.6 ms p50) because each request traverses 800 trees; the logistic regression is the cheapest on both counts, and the TCN needs about 40 minutes per seed on this CPU. For a service that must answer a REST request and store a score, the cheaper model is the rational choice as long as its accuracy is not materially worse — and here it is not.

**Why we retain the logistic regression.** We adopt an explicit rule fixed before looking at the final table: among the models whose 95% bootstrap interval for test macro-F1 contains the best point estimate (0.9384, Random forest (v2)), choose the cheapest to train and to serve. All four candidates qualify (Logistic regression (v2) 0.9343 [0.9204, 0.9471], Random forest (v2) 0.9384 [0.9250, 0.9508], 1D CNN (k = 11) 0.9353 [0.9222, 0.9477], TCN (7 levels) 0.9361 [0.9236, 0.9480]), so the decision is made on cost. Logistic regression (v2) trains in 0.10 s per seed, has 93 parameters, and answers a single request in 1.19 ms p50, against 2501 s and 4.87 ms for the TCN. The accuracy difference to the best mean is 0.0041 macro-F1, i.e. far inside the confidence interval, so we do not claim it is more accurate — only that it is equivalent within noise and much cheaper to operate. The runner-up is the model with the highest mean (Random forest (v2), 0.9384), which we keep as the accuracy reference in the results tables.

**Comparison with the literature.** Published FordA accuracies reach about 0.97 [6], well above our 0.93–0.94. The gap should not be read as a failure: those results come from methods with different tuning budgets and, in several cases, different resampling protocols, and our protocol deliberately forbids test-based selection. Our numbers are also obtained with a single fixed split and three seeds, which makes them conservative. The value of the present study is the controlled comparison, not the absolute score.

**Limitations.** (i) FordA provides no engine or recording identifier, so the stratified random validation split cannot exclude correlation between series from the same engine; a grouped split would be stricter but is impossible with the published metadata. (ii) The archive does not document which label corresponds to the faulty condition, so we make no physical claim. (iii) We use one dataset, one split and one threshold (0.5); threshold selection is left to the deployment step. (iv) The network searches use one seed per trial, so the tuning evidence is indicative: the classical grids are exhaustive but the CNN grid is a six-point subset and the TCN extension covered only depth 8 at the selected kernel, and the selected CNN kernel sits on the boundary of the extended grid, so the true optimum may lie outside it. (v) Timings were measured on a shared laptop CPU and vary with load and with the number of early-stopping epochs; we report seconds per epoch to make them comparable. (vi) The learning-curve figure for the networks comes from an additional run with the same seed and budget, not from the checkpointed final models. (vii) All confidence intervals are conditional on this test set and this split; they quantify sampling variability of the test series, not variability across datasets.

---

## 5. Conclusions and future work

We compared a linear baseline, a random forest, a 1D CNN and a TCN on FordA under a protocol that fixes the split, the threshold, the tuning budget and the evaluation point, and that attaches bootstrap intervals and paired tests to every comparison. The main lesson is that the feature representation, not the architecture, produced the large effect in this study: resolving the FFT bins where the class information lives raised the classical models from 0.69–0.76 to 0.93–0.94 macro-F1, at which point they became statistically indistinguishable from the deep models. The TCN and the CNN remain attractive because they learn the representation end-to-end and do not require a hand-designed spectrum, but on a 3,601-series dataset with a strong low-frequency signature, that advantage does not translate into a measurable accuracy gain.

For the IndustryGuard inference service we retain Logistic regression (v2) on the v2 descriptor. It has a mean test macro-F1 of 0.9343 (within 0.0041 of the best mean, 0.9384), trains in 0.10 s per seed, needs no GPU, and its scores are already well calibrated (ECE 0.018, 0.013 after temperature scaling). The chosen artefact, its hyper-parameters, label map, input length and threshold are stored alongside the code.

Future work has four directions: (i) a grouped or temporal split, if recording metadata can be recovered, to test whether the ranking survives without within-engine leakage; (ii) a stronger representation study, including learned spectral filters and ROCKET-style random kernels, which are cheap and were not evaluated here; (iii) threshold and cost-sensitive calibration for the alerting service, where a missed alert and a false alarm do not have the same price; and (iv) external validation on a second industrial dataset, for example bearing vibration data, before drawing any conclusion about deployment.

---

## CRediT authorship contribution statement

[To be completed by the authors: conceptualisation, methodology, software, validation, formal analysis, investigation, data curation, writing — original draft, writing — review and editing, visualisation, supervision.]

## Declaration of competing interest

The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

## Data and code availability

FordA is publicly available from the UCR/UEA archive and from the mirror used by the Keras example (https://www.timeseriesclassification.com/description.php?Dataset=FordA; https://raw.githubusercontent.com/hfawaz/cd-diagram/master/FordA/). The code, the split indices, the per-seed result files, the checkpoints and the scripts that regenerate every table and figure are provided with the submission. `paper/number_trace.csv` maps each reported number to the file it comes from.

## Acknowledgements

[To be completed.]

---

## References

[1] Bai, S., Kolter, J. Z., Koltun, V. (2018). An empirical evaluation of generic convolutional and recurrent networks for sequence modeling. arXiv:1803.01271.

[2] Wang, Z., Yan, W., Oates, T. (2017). Time series classification from scratch with deep neural networks: a strong baseline. In: International Joint Conference on Neural Networks (IJCNN), pp. 1578–1585. arXiv:1611.06455.

[3] Ismail Fawaz, H., Forestier, G., Weber, J., Idoumghar, L., Muller, P.-A. (2019). Deep learning for time series classification: a review. Data Mining and Knowledge Discovery 33, 917–963. DOI 10.1007/s10618-019-00619-1.

[4] Dau, H. A., Bagnall, A., Kamgar, K., Yeh, C.-C. M., Zhu, Y., Gharghabi, S., Ratanamahatana, C. A., Keogh, E. (2019). The UCR time series archive. IEEE/CAA Journal of Automatica Sinica 6(6), 1293–1305. DOI 10.1109/JAS.2019.1911747.

[5] Dempster, A., Petitjean, F., Webb, G. I. (2020). ROCKET: exceptionally fast and accurate time series classification using random convolutional kernels. Data Mining and Knowledge Discovery 34.

[6] Barroquero, N., et al. (2021). Plotting time: on the usage of CNNs for time series classification. arXiv:2102.04179.

[7] Ismail Fawaz, H. Timeseries classification from scratch. Keras example, keras.io/examples/timeseries/timeseries_classification_from_scratch.

[8] Raouhi, E., Lachgar, M., Hrimech, H., Kartit, A. (2022). Optimization techniques in deep convolutional neural networks applied to olive diseases classification. Artificial Intelligence in Agriculture 6, 77–89. DOI 10.1016/j.aiia.2022.06.001.

[9] Bagnall, A., Lines, J., Bostrom, A., Large, J., Keogh, E. (2017). The great time series classification bake off: a review and experimental evaluation of recent algorithmic advances. Data Mining and Knowledge Discovery 31(3), 606–660.

[10] Lea, C., Flynn, M. D., Vidal, R., Reiter, A., Hager, G. D. (2017). Temporal convolutional networks for action segmentation and detection. In: IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 1003–1012.

[11] Yu, F., Koltun, V. (2016). Multi-scale context aggregation by dilated convolutions. In: International Conference on Learning Representations (ICLR).

[12] van den Oord, A., Dieleman, S., Zen, H., Simonyan, K., Vinyals, O., Graves, A., Kalchbrenner, N., Senior, A., Kavukcuoglu, K. (2016). WaveNet: a generative model for raw audio. arXiv:1609.03499.

[13] Breiman, L. (2001). Random forests. Machine Learning 45(1), 5–32.

[14] Ioffe, S., Szegedy, C. (2015). Batch normalization: accelerating deep network training by reducing internal covariate shift. In: International Conference on Machine Learning (ICML), pp. 448–456.

[15] Salimans, T., Kingma, D. P. (2016). Weight normalization: a simple reparameterization to accelerate training of deep neural networks. In: Advances in Neural Information Processing Systems (NeurIPS) 29.

[16] Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I., Salakhutdinov, R. (2014). Dropout: a simple way to prevent neural networks from overfitting. Journal of Machine Learning Research 15, 1929–1958.

[17] Kingma, D. P., Ba, J. (2015). Adam: a method for stochastic optimization. In: International Conference on Learning Representations (ICLR).

[18] He, K., Zhang, X., Ren, S., Sun, J. (2016). Deep residual learning for image recognition. In: IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 770–778.

[19] Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. Journal of Machine Learning Research 12, 2825–2830.

[20] Paszke, A., et al. (2019). PyTorch: an imperative style, high-performance deep learning library. In: Advances in Neural Information Processing Systems (NeurIPS) 32.

[21] Fawcett, T. (2006). An introduction to ROC analysis. Pattern Recognition Letters 27(8), 861–874.

[22] McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. Psychometrika 12(2), 153–157.

[23] Dietterich, T. G. (1998). Approximate statistical tests for comparing supervised classification learning algorithms. Neural Computation 10(7), 1895–1923.

[24] Hochreiter, S., Schmidhuber, J. (1997). Long short-term memory. Neural Computation 9(8), 1735–1780.

[25] Guo, C., Pleiss, G., Sun, Y., Weinberger, K. Q. (2017). On calibration of modern neural networks. In: International Conference on Machine Learning (ICML), pp. 1321–1330.

[26] Ismail Fawaz, H., Lucas, B., Forestier, G., Pelletier, C., Schmidt, D. F., Weber, J., Webb, G. I., Idoumghar, L., Muller, P.-A., Petitjean, F. (2020). InceptionTime: finding AlexNet for time series classification. Data Mining and Knowledge Discovery 34, 1936–1962.

---

## Appendix A. Full tuning tables

**Table A1.** Selected configuration per model and feature set, with its validation macro-F1 and the number of configurations evaluated.

| Model | Features | Selected hyper-parameters | Validation macro-F1 | Trials |
|---|---|---|---|---|
| LogReg | v1 | C=100.0, penalty=l1 | 0.7030 | 14 |
| LogReg | v2 | C=1.0, penalty=l1 | 0.9320 | 14 |
| RandomForest | v1 | n_estimators=300, max_depth=20, min_samples_leaf=2 | 0.7545 | 36 |
| RandomForest | v2 | n_estimators=800, max_depth=None, min_samples_leaf=2 | 0.9223 | 36 |
| CNN1D | raw | kernel_size=11, dropout=0.0 | 0.9431 | 6 |
| TCN | raw | n_levels=7, kernel_size=3, dropout=0.3 | 0.9293 | 2 |

The complete grids are in `outputs/tuning_*.csv` (round 1) and `outputs/round2/tuning_*.csv` (round 2).

## Appendix B. Per-seed results

**Table B1.** Per-seed test metrics of the selected models.

| Model | Seed | Accuracy | Macro-F1 | AUC |
|---|---|---|---|---|
| Logistic regression (v2) | 0 | 0.9341 | 0.9340 | 0.9834 |
| Logistic regression (v2) | 1 | 0.9341 | 0.9340 | 0.9834 |
| Logistic regression (v2) | 2 | 0.9348 | 0.9348 | 0.9834 |
| Random forest (v2) | 0 | 0.9379 | 0.9379 | 0.9816 |
| Random forest (v2) | 1 | 0.9379 | 0.9378 | 0.9820 |
| Random forest (v2) | 2 | 0.9394 | 0.9394 | 0.9824 |
| 1D CNN (k = 11) | 0 | 0.9341 | 0.9341 | 0.9845 |
| 1D CNN (k = 11) | 1 | 0.9356 | 0.9356 | 0.9846 |
| 1D CNN (k = 11) | 2 | 0.9364 | 0.9363 | 0.9839 |
| TCN (7 levels) | 0 | 0.9379 | 0.9378 | 0.9834 |
| TCN (7 levels) | 1 | 0.9386 | 0.9386 | 0.9832 |
| TCN (7 levels) | 2 | 0.9318 | 0.9318 | 0.9829 |

The individual files are `outputs/round2/per_seed.csv` and `final_*_seed*.json`.
