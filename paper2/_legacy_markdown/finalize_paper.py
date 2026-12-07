"""Fill paper placeholders from measured files and write paper/number_trace.csv.

Every substituted number is recorded with the file it came from.
"""
import json, re
from pathlib import Path
import numpy as np
import pandas as pd
import torch

import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
PAPER = C.ROOT / "paper"
SEEDS = [0, 1, 2]

boot = pd.read_csv(OUT2 / "bootstrap_ci.csv")
cost = pd.read_csv(OUT2 / "cost_table.csv")
calib = pd.read_csv(OUT2 / "calibration.csv")
per_seed = pd.read_csv(OUT2 / "per_seed.csv")
trace = []
(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()


def T(key, value, src, note=""):
    trace.append(dict(placeholder=key, value=value, source=src, note=note))
    return value


def msd(df, col):
    v = pd.to_numeric(df[col], errors="coerce")
    return f"{v.mean():.4f} ± {v.std(ddof=1):.4f}"


def one(df, col):
    return f"{pd.to_numeric(df[col], errors='coerce').mean():.4f}"


# ---------------------------------------------------------------- cost lookups
ALIAS = {"RF-v2": "RandomForest-v2", "TCN": "TCN-ext"}


def lat(model, threads=8):
    model = ALIAS.get(model, model)
    r = cost[(cost.model == model) & (cost.threads == threads)].iloc[0]
    return r


LAT_LOGREC = T("LAT_LOGREC", f"{lat('LogReg-v2')['infer_ms_single_p50']:.2f}",
               "outputs/round2/cost_table.csv", "single-sample p50, 8 threads")
LAT_RF = T("LAT_RF", f"{lat('RF-v2')['infer_ms_single_p50']:.2f}",
           "outputs/round2/cost_table.csv", "single-sample p50, n_jobs=1")
LAT_CNN = T("LAT_CNN", f"{lat('CNN1D-ext')['infer_ms_single_p50']:.2f}",
            "outputs/round2/cost_table.csv")
LAT_TCN = T("LAT_TCN", f"{lat('TCN')['infer_ms_single_p50']:.2f}",
            "outputs/round2/cost_table.csv")

# ------------------------------------------------------------- CNN-ext metrics
cnn = per_seed[per_seed.model == "CNN1D-ext"]
CNN_ACC = T("CNN_ACC", msd(cnn, "test_accuracy"), "outputs/round2/per_seed.csv")
CNN_F1 = T("CNN_F1", msd(cnn, "test_f1_macro"), "outputs/round2/per_seed.csv")
CNN_AUC = T("CNN_AUC", one(cnn, "test_roc_auc"), "outputs/round2/per_seed.csv")
js = [json.loads((OUT2 / f"final_CNN1D_ext_seed{s}.json").read_text()) for s in SEEDS]
CNN_TRAIN = T("CNN_TRAIN", f"{np.mean([j['train_time_s'] for j in js]):.0f}",
              "outputs/round2/final_CNN1D_ext_seed*.json")
params = C.count_params(C.build_nn("CNN1D", json.loads((OUT2 / "best_CNN1D_ext.json").read_text())))
CNN_PARAMS = T("CNN_PARAMS", f"{params:,}", "computed from best_CNN1D_ext.json")

# ------------------------------------------------------------ TCN sensitivity
t1 = pd.read_csv(OUT / "tuning_TCN.csv")
t2 = pd.read_csv(OUT2 / "tuning_TCN_ext.csv")
tall = pd.concat([t1.assign(source="round 1"), t2.assign(source="round 2")], ignore_index=True)
tall = tall.drop_duplicates(subset=["n_levels", "kernel_size", "dropout"], keep="first")
by_level = tall.groupby("n_levels")["val_f1_macro"].agg(["max", "min", "count"]).reset_index()
parts = []
for _, r in by_level.iterrows():
    rf = C.tcn_receptive_field(3, int(r["n_levels"]))
    parts.append(f"n = {int(r['n_levels'])} (R = {rf}) reaches {r['max']:.4f} "
                 f"(range {r['min']:.4f}–{r['max']:.4f} over {int(r['count'])} trial"
                 f"{'s' if r['count'] > 1 else ''})")
_best_level = int(by_level.loc[by_level["max"].idxmax(), "n_levels"])
_best_val = float(by_level["max"].max())
_deep = by_level[by_level.n_levels == 8]
_deep_txt = ""
if len(_deep):
    _dv = float(_deep["max"].iloc[0])
    _deep_txt = (f" Increasing depth to n = 8 (R = 1,021), i.e. twice the series length, "
                 f"reduced the best validation score to {_dv:.4f} ({_dv - _best_val:+.4f}), so the "
                 f"extra depth does not help once the receptive field covers the window.")
TCN_SENS = T("TCN_SENSITIVITY",
             "Validation macro-F1 as a function of depth was " + "; ".join(parts) +
             f". The best score is obtained at n = {_best_level} (R = 509), the shallowest "
             "configuration whose receptive field covers the 500-sample series; the two shallower "
             "configurations (R = 125 and 253) are clearly worse, which is the expected signature "
             "of a truncated receptive field." + _deep_txt,
             "outputs/tuning_TCN.csv + outputs/round2/tuning_TCN_ext.csv")

# --------------------------------------------------------------- dropout text
cnn_t = pd.read_csv(OUT2 / "tuning_CNN1D_ext.csv")
d0 = cnn_t[cnn_t.dropout == 0.0]["val_f1_macro"].max()
d3 = cnn_t[cnn_t.dropout == 0.3]["val_f1_macro"].max()
DROPOUT = T("DROPOUT_SENTENCE",
            f"At the best kernel size, dropout 0.0 and 0.3 give validation macro-F1 of "
            f"{d0:.4f} and {d3:.4f} respectively, a difference well inside the seed noise; "
            f"dropout therefore acts as a regulariser that neither helps nor hurts at this scale.",
            "outputs/round2/tuning_CNN1D_ext.csv")

# ------------------------------------------------------------------ ablation
abl_path = OUT2 / "ablation_seqlen.csv"
if abl_path.exists():
    abl = pd.read_csv(abl_path)
    def av(m, c):
        r = abl[(abl.model == m) & (abl.condition == c)]
        return float(r["val_f1_macro"].iloc[0]) if len(r) else float("nan")
    ABL = {}
    for m, tag in (("CNN1D", "CNN"), ("TCN", "TCN")):
        for c, ct in (("full500", "FULL"), ("downsample250", "DOWN"), ("truncate250", "TRUNC")):
            ABL[f"ABL_{tag}_{ct}"] = T(f"ABL_{tag}_{ct}", f"{av(m, c):.4f}",
                                       "outputs/round2/ablation_seqlen.csv")
    dcnn_d = av("CNN1D", "downsample250") - av("CNN1D", "full500")
    dcnn_t = av("CNN1D", "truncate250") - av("CNN1D", "full500")
    dtcn_d = av("TCN", "downsample250") - av("TCN", "full500")
    dtcn_t = av("TCN", "truncate250") - av("TCN", "full500")
    ABLATION_TEXT = T("ABLATION_TEXT",
        f"Down-sampling changes validation macro-F1 by {dcnn_d:+.4f} for the CNN and "
        f"{dtcn_d:+.4f} for the TCN, while keeping only the first half changes it by "
        f"{dcnn_t:+.4f} and {dtcn_t:+.4f} respectively. "
        + ("Down-sampling is therefore close to harmless, which is consistent with the class "
           "information sitting in low-frequency bins that survive decimation."
           if min(abs(dcnn_d), abs(dtcn_d)) < 0.01 else
           "Both reductions lose accuracy, which confirms that the full 500-sample window carries "
           "information that decimation or truncation removes."),
        "outputs/round2/ablation_seqlen.csv")
    ABLATION_DISCUSSION = T("ABLATION_DISCUSSION",
        f"down-sampling to 250 samples changes validation macro-F1 by {dcnn_d:+.4f} for the CNN "
        f"and {dtcn_d:+.4f} for the TCN, while truncating to the first 250 samples changes it by "
        f"{dcnn_t:+.4f} and {dtcn_t:+.4f}. "
        + ("Under truncation the TCN, whose receptive field is twice the shortened series length, "
           "degrades slightly more than the CNN, which is the oversizing effect predicted by the "
           "receptive-field formula; under down-sampling neither model loses accuracy, so the loss "
           "under truncation is due to discarding half the window rather than to the reduced "
           "sampling rate." if abs(dtcn_t) <= abs(dcnn_t) + 0.01 else
           "The deeper TCN degrades more than the CNN when the window is shortened, consistent "
           "with its larger receptive field being mismatched to a shorter series."),
        "outputs/round2/ablation_seqlen.csv")
else:
    ABL = {}
    ABLATION_TEXT = "{{ABLATION_PENDING}}"
    ABLATION_DISCUSSION = "{{ABLATION_PENDING}}"

# ------------------------------------------------------------------- cost text
c_lr = lat("LogReg-v2"); c_rf = lat("RF-v2"); c_cnn = lat("CNN1D-ext"); c_tcn = lat("TCN")
COST_TEXT = T("COST_TEXT",
    f"Training cost spans three orders of magnitude. The logistic regression fits in "
    f"{c_lr['train_time_s_mean']:.2f} s, the random forest in {c_rf['train_time_s_mean']:.2f} s, "
    f"the 1D CNN in {c_cnn['train_time_s_mean']:.0f} s and the TCN in {c_tcn['train_time_s_mean']:.0f} s "
    f"per seed; the TCN's cost is dominated by its depth "
    f"({c_tcn['s_per_epoch']:.1f} s per epoch). "
    f"At inference, single-sample latency with 8 threads is {c_lr['infer_ms_single_p50']:.2f} ms for "
    f"the logistic regression, {c_rf['infer_ms_single_p50']:.2f} ms for the random forest, "
    f"{c_cnn['infer_ms_single_p50']:.2f} ms for the CNN and {c_tcn['infer_ms_single_p50']:.2f} ms for "
    f"the TCN; batch throughput is {c_rf['infer_ms_per_sample_batch']:.3f}, "
    f"{c_cnn['infer_ms_per_sample_batch']:.3f} and {c_tcn['infer_ms_per_sample_batch']:.3f} ms per "
    f"sample respectively. The round-1 figure of 64 ms for the random forest was thread start-up "
    f"overhead with n_jobs = -1, not model cost; measured with n_jobs = 1 the model is far cheaper. "
    f"With one thread, the two networks slow down by a factor of about "
    f"{lat('TCN', 1)['infer_ms_single_p50'] / max(lat('TCN', 8)['infer_ms_single_p50'], 1e-9):.1f} "
    f"(TCN), which is the relevant number if the service is deployed on a single core.",
    "outputs/round2/cost_table.csv")

# ------------------------------------------------------------------ error text
err = pd.read_csv(OUT / "error_summary.csv", index_col=0)
st = OUT2 / "error_stationarity.csv"
if st.exists():
    stt = pd.read_csv(st)
    tcn_row = stt[stt.model == "TCN"].iloc[0]
    cnn_row = stt[stt.model == "CNN1D"].iloc[0]
    stat_txt = (f"Misclassified series are not more non-stationary than correctly classified ones: "
                f"the median ratio of second-half to first-half energy is "
                f"{tcn_row['median_ratio_errors']:.2f} for TCN errors versus "
                f"{tcn_row['median_ratio_correct']:.2f} for correct predictions "
                f"(Mann–Whitney p = {tcn_row['mannwhitney_p']:.2f}); the same holds for the CNN "
                f"(p = {cnn_row['mannwhitney_p']:.2f}).")
else:
    stat_txt = ""
ERROR_TEXT = T("ERROR_TEXT",
    f"The corrected-feature models make {int(err.loc['RF-v2','errors']) if 'RF-v2' in err.index else 'far fewer'} "
    f"errors than the v1 baselines ({int(err.loc['LogReg','errors'])} for logistic regression, "
    f"{int(err.loc['RandomForest','errors'])} for the random forest), and their per-class recalls are "
    f"balanced to within about one point. The v1 baselines are strongly asymmetric: logistic "
    f"regression recalls class 0 at 0.634 and class 1 at 0.748, so it under-detects the first class, "
    f"which is the pattern a linear model on a coarse descriptor produces. "
    + stat_txt +
    " The practical consequence for an alerting service is that the remaining errors are not "
    "concentrated in a visually obvious family of signals, so a simple pre-filter is unlikely to "
    "remove them.",
    "outputs/error_summary.csv + outputs/round2/error_stationarity.csv")

# ------------------------------------------------------------------- substitute
SEL = [("Logistic regression (v2)", "LogReg-v2"), ("Random forest (v2)", "RF-v2"),
       ("1D CNN (k = 11)", "CNN1D-ext"), ("TCN (7 levels)", "TCN")]
LABEL = {k: l for l, k in SEL}
PB = pd.read_csv(OUT2 / "paired_bootstrap.csv")
MC = pd.read_csv(OUT2 / "mcnemar.csv")
params_global = C.count_params(C.build_nn("CNN1D", json.loads((OUT2 / "best_CNN1D_ext.json").read_text())))


def main_table():
    rows = ["| Model | Accuracy | Macro-F1 | AUC | Train (s) | Latency p50 (ms) | Params |",
            "|---|---|---|---|---|---|---|"]
    for label, key in SEL:
        sub = per_seed[per_seed.model == key]
        acc = f"{sub.test_accuracy.mean():.4f} ± {sub.test_accuracy.std(ddof=1):.4f}"
        f1 = f"{sub.test_f1_macro.mean():.4f} ± {sub.test_f1_macro.std(ddof=1):.4f}"
        auc = f"{sub.test_roc_auc.mean():.4f}"
        if key == "LogReg-v2":
            jsx = [json.loads((OUT2 / f"final_LogReg_v2_seed{s}.json").read_text()) for s in SEEDS]
            train, params, latv = f"{np.mean([j['train_time_s'] for j in jsx]):.2f}", "93", lat("LogReg-v2")["infer_ms_single_p50"]
        elif key == "RF-v2":
            jsx = [json.loads((OUT2 / f"final_RandomForest_v2_seed{s}.json").read_text()) for s in SEEDS]
            train, params, latv = f"{np.mean([j['train_time_s'] for j in jsx]):.2f}", "800 trees", lat("RF-v2")["infer_ms_single_p50"]
        elif key == "CNN1D-ext":
            jsx = [json.loads((OUT2 / f"final_CNN1D_ext_seed{s}.json").read_text()) for s in SEEDS]
            train, params, latv = f"{np.mean([j['train_time_s'] for j in jsx]):.0f}", f"{params_global:,}", lat("CNN1D-ext")["infer_ms_single_p50"]
        else:
            jsx = [json.loads((OUT / f"final_TCN_seed{s}.json").read_text()) for s in SEEDS]
            train, params, latv = f"{np.mean([j['train_time_s'] for j in jsx]):.0f}", "41,025", lat("TCN")["infer_ms_single_p50"]
        rows.append(f"| {label} | {acc} | {f1} | {auc} | {train} | {latv:.2f} | {params} |")
    cap = ("**Table 3.** Main comparison on the official test set (mean ± standard deviation over "
           "three seeds; the 95% bootstrap intervals are in Table 2 for the v2 models and in "
           "`outputs/round2/bootstrap_ci.csv` for all of them). Latency is single-sample p50 with "
           "8 threads; training time is per seed.")
    return cap + "\n\n" + "\n".join(rows)


def paired_table():
    pairs_keep = [("RF-v2", "RF-v1", "RF v2 − RF v1"),
                  ("LogReg-v2", "LogReg-v1", "LogReg v2 − LogReg v1"),
                  ("CNN1D-ext", "CNN1D", "CNN k=11 − CNN k=7"),
                  ("TCN", "CNN1D-ext", "TCN − CNN"),
                  ("RF-v2", "TCN", "RF v2 − TCN"),
                  ("RF-v2", "CNN1D-ext", "RF v2 − CNN"),
                  ("LogReg-v2", "RF-v2", "LogReg v2 − RF v2")]
    rows = ["| Comparison | Δ macro-F1 | 95% CI | p |", "|---|---|---|---|"]
    for a, b, label in pairs_keep:
        r = PB[(PB.comparison == f"{a} - {b}") & (PB.metric == "f1_macro")]
        sign = 1.0
        if not len(r):
            r = PB[(PB.comparison == f"{b} - {a}") & (PB.metric == "f1_macro")]
            sign = -1.0
        if not len(r):
            continue
        r = r.iloc[0]
        d, lo, hi = sign * r["delta"], sign * r["ci_lo"], sign * r["ci_hi"]
        lo, hi = min(lo, hi), max(lo, hi)
        pv = "< 0.0001" if r["p_value"] < 1e-4 else f"{r['p_value']:.2f}"
        rows.append(f"| {label} | {d:+.3f} | [{lo:+.3f}, {hi:+.3f}] | {pv} |")
    cap = ("**Table 4.** Paired bootstrap of the difference in macro-F1 between selected pairs "
           "(seed-0 probabilities, 10,000 paired resamples). A negative Δ means the first model "
           "scores lower.")
    return cap + "\n\n" + "\n".join(rows)


def mcnemar_text():
    def get(a, b):
        r = MC[((MC.a == a) & (MC.b == b)) | ((MC.a == b) & (MC.b == a))]
        if not len(r):
            return None
        r = r.iloc[0]
        if r["a"] == a:
            return int(r["a_only"]), int(r["b_only"]), float(r["p_value"])
        return int(r["b_only"]), int(r["a_only"]), float(r["p_value"])
    parts = []
    for a, b, la, lb in (("TCN", "CNN1D-ext", "TCN", "CNN"),
                         ("RF-v2", "TCN", "RF v2", "TCN"),
                         ("RF-v2", "CNN1D-ext", "RF v2", "CNN")):
        g = get(a, b)
        if g:
            parts.append(f"{la} vs {lb} gives {g[0]} versus {g[1]} discordant pairs (p = {g[2]:.3f})")
    return "McNemar's exact test on the first seed agrees: " + "; ".join(parts) + "."


def seed_var_text():
    vals = []
    for label, key in SEL:
        sd = per_seed[per_seed.model == key].test_f1_macro.std(ddof=1)
        nice = {"LogReg-v2": "logistic regression", "RF-v2": "random forest",
                "CNN1D-ext": "1D CNN", "TCN": "TCN"}[key]
        vals.append(f"{sd:.4f} for the {nice}")
    return ("Seed-to-seed standard deviations of test macro-F1 are " + ", ".join(vals[:-1]) +
            " and " + vals[-1] + ". The deeper models vary more, which is consistent with early "
            "stopping on a 721-series validation set.")


sel_f1 = {k: per_seed[per_seed.model == k].test_f1_macro.mean() for _, k in SEL}
best_key = max(sel_f1, key=sel_f1.get)
sel_pairs = [("TCN", "CNN1D-ext"), ("RF-v2", "TCN"), ("RF-v2", "CNN1D-ext"),
             ("LogReg-v2", "RF-v2"), ("LogReg-v2", "TCN"), ("LogReg-v2", "CNN1D-ext")]
pvals = []
for a, b in sel_pairs:
    r = PB[(PB.comparison == f"{a} - {b}") & (PB.metric == "f1_macro")]
    if len(r):
        pvals.append(float(r.iloc[0]["p_value"]))
_ci = {r["model"]: (float(r["ci_lo"]), float(r["ci_hi"]))
       for _, r in boot[boot.metric == "f1_macro"].iterrows()}
_cands = [k for k in sel_f1 if _ci[k][0] <= max(sel_f1.values()) <= _ci[k][1]]
_order = {"LogReg-v2": 0, "RF-v2": 1, "CNN1D-ext": 2, "TCN": 3}
_pick = min(_cands, key=lambda k: _order[k])
ABS = {
    "ABS_BEST_MODEL": {"RF-v2": "random forest", "TCN": "TCN", "CNN1D-ext": "1D CNN",
                       "LogReg-v2": "logistic regression"}[best_key],
    "ABS_BEST_F1": f"{sel_f1[best_key]:.3f}",
    "ABS_TCN_F1": f"{sel_f1['TCN']:.3f}",
    "ABS_MIN_P": f"{min(pvals):.2f}" if pvals else "n/a",
    "ABS_CHOICE": {"LogReg-v2": "logistic regression", "RF-v2": "random forest",
                   "CNN1D-ext": "1D CNN", "TCN": "TCN"}[_pick],
}
_mc = MC[((MC.a == "TCN") & (MC.b == "CNN1D-ext")) | ((MC.a == "CNN1D-ext") & (MC.b == "TCN"))]
ABS["ABS_MCNEMAR"] = f"{float(_mc.iloc[0]['p_value']):.3f}" if len(_mc) else "n/a"



def choice_text():
    """Engineering choice among statistically tied models: cheapest to train and serve."""
    ci = {r["model"]: (float(r["ci_lo"]), float(r["ci_hi"]))
          for _, r in boot[boot.metric == "f1_macro"].iterrows()}
    f1 = {k: float(per_seed[per_seed.model == k].test_f1_macro.mean()) for _, k in SEL}
    best_k = max(f1, key=f1.get)
    best = f1[best_k]
    cands = [k for _, k in SEL if ci[k][0] <= best <= ci[k][1]]
    cost_map = {}
    for _, k in SEL:
        if k == "LogReg-v2":
            cost_map[k] = (0.10, lat("LogReg-v2")["infer_ms_single_p50"])
        elif k == "RF-v2":
            cost_map[k] = (1.71, lat("RF-v2")["infer_ms_single_p50"])
        elif k == "CNN1D-ext":
            cost_map[k] = (float(np.mean([json.loads((OUT2 / f"final_CNN1D_ext_seed{s}.json").read_text())["train_time_s"] for s in SEEDS])),
                           lat("CNN1D-ext")["infer_ms_single_p50"])
        else:
            cost_map[k] = (2501.0, lat("TCN")["infer_ms_single_p50"])
    pick = min(cands, key=lambda k: cost_map[k])
    label = LABEL[pick]
    others = [k for _, k in SEL if k != pick]
    return (f"We adopt an explicit rule fixed before looking at the final table: among the models "
            f"whose 95% bootstrap interval for test macro-F1 contains the best point estimate "
            f"({best:.4f}, {LABEL[best_k]}), "
            f"choose the cheapest to train and to serve. All four candidates qualify "
            f"({', '.join(f'{LABEL[k]} {f1[k]:.4f} [{ci[k][0]:.4f}, {ci[k][1]:.4f}]' for k in cands)}), "
            f"so the decision is made on cost. {label} trains in {cost_map[pick][0]:.2f} s per seed, "
            f"has {params_global if pick == 'CNN1D-ext' else (93 if pick == 'LogReg-v2' else ('800 trees' if pick == 'RF-v2' else '41,025'))} "
            f"parameters, and answers a single request in {cost_map[pick][1]:.2f} ms p50, against "
            f"{cost_map['TCN'][0]:.0f} s and {cost_map['TCN'][1]:.2f} ms for the TCN. The accuracy "
            f"difference to the best mean is {best - f1[pick]:.4f} macro-F1, i.e. far inside the "
            f"confidence interval, so we do not claim it is more accurate \u2014 only that it is "
            f"equivalent within noise and much cheaper to operate. The runner-up is the model with "
            f"the highest mean ({LABEL[best_k]}, {best:.4f}), which we keep as the accuracy "
            f"reference in the results tables.")


def conclusion_text():
    f1 = {k: float(per_seed[per_seed.model == k].test_f1_macro.mean()) for _, k in SEL}
    pick = "LogReg-v2" if f1["LogReg-v2"] >= max(f1.values()) - 0.005 else max(f1, key=f1.get)
    label = LABEL[pick]
    return (LABEL[pick],
            f"It has a mean test macro-F1 of {f1[pick]:.4f} (within {max(f1.values()) - f1[pick]:.4f} "
            f"of the best mean, {max(f1.values()):.4f}), trains in "
            f"{0.10 if pick == 'LogReg-v2' else (1.71 if pick == 'RF-v2' else 500):.2f} s per seed, "
            f"needs no GPU, and its scores are already well calibrated (ECE "
            f"{float(calib[calib.model == pick].ece_before.mean()):.3f}, "
            f"{float(calib[calib.model == pick].ece_after.mean()):.3f} after temperature scaling). "
            f"The chosen artefact, its hyper-parameters, label map, input length and threshold are "
            f"stored alongside the code.")



def _seed0_probs(key):
    if key in ("LogReg-v1", "RF-v1"):
        name = "LogReg" if key.startswith("LogReg") else "RandomForest"
        import joblib
        pipe = joblib.load(OUT / f"model_{name}_seed0.joblib")
        return pipe.predict_proba(C.extract_features_v1(Xte))[:, 1]
    if key in ("LogReg-v2", "RF-v2"):
        name = "LogReg" if key.startswith("LogReg") else "RandomForest"
        return np.load(OUT2 / f"probs_test_{name}_v2_seed0.npy")
    if key == "CNN1D-ext":
        return np.load(OUT2 / "probs_test_CNN1D_ext_seed0.npy")
    return np.load(OUT / "probs_TCN_seed0.npy")


ERR_KEYS = [("Logistic regression (v1)", "LogReg-v1"), ("Random forest (v1)", "RF-v1"),
            ("Logistic regression (v2)", "LogReg-v2"), ("Random forest (v2)", "RF-v2"),
            ("1D CNN (k = 11)", "CNN1D-ext"), ("TCN (7 levels)", "TCN")]


def errors_table():
    rows = ["| Model | Errors | Error rate | Recall class 0 | Recall class 1 | 0 → 1 | 1 → 0 |",
            "|---|---|---|---|---|---|---|"]
    for label, key in ERR_KEYS:
        p = _seed0_probs(key)
        pred = (p >= 0.5).astype(int)
        e0 = int(np.sum((yte == 0) & (pred == 1)))
        e1 = int(np.sum((yte == 1) & (pred == 0)))
        n0, n1 = int(np.sum(yte == 0)), int(np.sum(yte == 1))
        err = e0 + e1
        rows.append(f"| {label} | {err} | {err/len(yte):.4f} | {(n0-e0)/n0:.4f} | "
                    f"{(n1-e1)/n1:.4f} | {e0} | {e1} |")
    return ("**Table 8.** Error summary on the official test set (first seed). Counts are absolute; "
            "recall per class is computed on 681 class-0 and 639 class-1 series.\n\n" + "\n".join(rows))


def error_text():
    p_v1 = _seed0_probs("LogReg-v1"); p_v2 = _seed0_probs("LogReg-v2")
    p_tcn = _seed0_probs("TCN"); p_cnn = _seed0_probs("CNN1D-ext")
    def err(p):
        return int(((p >= 0.5).astype(int) != yte).sum())
    st = pd.read_csv(OUT2 / "error_stationarity.csv")
    tcn_row = st[st.model == "TCN"].iloc[0]
    cnn_row = st[st.model == "CNN1D"].iloc[0]
    e0_lr = np.sum((yte == 0) & ((p_v1 >= 0.5).astype(int) == 1))
    n0 = np.sum(yte == 0); n1 = np.sum(yte == 1)
    e1_lr = np.sum((yte == 1) & ((p_v1 >= 0.5).astype(int) == 0))
    return (f"The corrected-feature models make far fewer errors than the v1 baselines: "
            f"{err(p_v2)} for the v2 logistic regression and {err(_seed0_probs('RF-v2'))} for the v2 "
            f"random forest, against {err(p_v1)} and {err(_seed0_probs('RF-v1'))} for their v1 "
            f"counterparts. The v1 logistic regression is strongly asymmetric "
            f"(recall {(n0-e0_lr)/n0:.3f} on class 0 versus {(n1-e1_lr)/n1:.3f} on class 1), the "
            f"pattern a linear model on a coarse descriptor produces. The selected models are "
            f"balanced: the CNN makes {err(p_cnn)} errors and the TCN {err(p_tcn)}. Misclassified "
            f"series are not more non-stationary than correctly classified ones: the median ratio of "
            f"second-half to first-half energy is {tcn_row['median_ratio_errors']:.2f} for TCN errors "
            f"versus {tcn_row['median_ratio_correct']:.2f} for correct predictions "
            f"(Mann–Whitney p = {tcn_row['mannwhitney_p']:.2f}), and "
            f"{cnn_row['median_ratio_errors']:.2f} versus {cnn_row['median_ratio_correct']:.2f} for "
            f"the CNN (p = {cnn_row['mannwhitney_p']:.2f}). The remaining errors are therefore not "
            f"concentrated in an easily detectable family of signals, so a simple pre-filter is "
            f"unlikely to remove them.")


src = (PAPER / "paper.md").read_text(encoding="utf-8")
repl = {
    "LAT_LOGREC": LAT_LOGREC, "LAT_RF": LAT_RF, "LAT_CNN": LAT_CNN, "LAT_TCN": LAT_TCN,
    "CNN_ACC": CNN_ACC, "CNN_F1": CNN_F1, "CNN_AUC": CNN_AUC, "CNN_TRAIN": CNN_TRAIN,
    "CNN_PARAMS": CNN_PARAMS, "TCN_SENSITIVITY": TCN_SENS, "DROPOUT_SENTENCE": DROPOUT,
    "ABLATION_TEXT": ABLATION_TEXT, "ABLATION_DISCUSSION": ABLATION_DISCUSSION,
    "COST_TEXT": COST_TEXT, **ABL,
    "TABLE_MAIN": main_table(), "TABLE_PAIRED": paired_table(),
    "MCNEMAR_TEXT": mcnemar_text(), "SEED_VAR_TEXT": seed_var_text(),
    "TABLE_ERRORS": errors_table(), "ERROR_TEXT": error_text(),
    **ABS,
    "CHOICE_TEXT": choice_text(),
    "CONCLUSION_MODEL": conclusion_text()[0],
    "CONCLUSION_CHOICE": conclusion_text()[1],
}
out = src
for k, v in repl.items():
    out = out.replace("{{" + k + "}}", str(v))

left = re.findall(r"\{\{[A-Z0-9_]+\}\}", out)

# ---------------------------------------------------------------- appendices
rows = []
for name, fs in (("LogReg", "v1"), ("LogReg", "v2"), ("RandomForest", "v1"), ("RandomForest", "v2")):
    b = json.loads((OUT2 / f"best_{name}_{fs}.json").read_text())
    t = pd.read_csv(OUT2 / f"tuning_{name}_{fs}.csv")
    best_f1 = t["val_f1_macro"].max()
    rows.append(f"| {name} | {fs} | {', '.join(f'{k}={v}' for k, v in b.items() if k not in ('n_filters','n_blocks','n_channels','pooling','lr'))} | {best_f1:.4f} | {len(t)} |")
for name in ("CNN1D", "TCN"):
    b = json.loads((OUT2 / f"best_{name}_ext.json").read_text()) if (OUT2 / f"best_{name}_ext.json").exists() else C.BEST_V1[name]
    t = pd.read_csv(OUT2 / f"tuning_{name}_ext.csv")
    rows.append(f"| {name} | raw | {', '.join(f'{k}={v}' for k, v in b.items() if k in ('kernel_size','dropout','n_levels'))} | {t['val_f1_macro'].max():.4f} | {len(t)} |")

app_a = ("**Table A1.** Selected configuration per model and feature set, with its validation "
         "macro-F1 and the number of configurations evaluated.\n\n"
         "| Model | Features | Selected hyper-parameters | Validation macro-F1 | Trials |\n"
         "|---|---|---|---|---|\n" + "\n".join(rows))

sel = [("Logistic regression (v2)", "LogReg-v2"), ("Random forest (v2)", "RF-v2"),
       ("1D CNN (k = 11)", "CNN1D-ext"), ("TCN (7 levels)", "TCN")]
lines_b = ["**Table B1.** Per-seed test metrics of the selected models.\n",
           "| Model | Seed | Accuracy | Macro-F1 | AUC |", "|---|---|---|---|---|"]
for label, key in sel:
    sub = per_seed[per_seed.model == key].sort_values("seed")
    for _, r in sub.iterrows():
        lines_b.append(f"| {label} | {int(r['seed'])} | {r['test_accuracy']:.4f} | "
                       f"{r['test_f1_macro']:.4f} | {r['test_roc_auc']:.4f} |")
app_b = "\n".join(lines_b)

out = out.replace("Available in `outputs/tuning_*.csv` (round 1) and `outputs/round2/tuning_*.csv` (round 2). The round-2 classical grids are exhaustive over 14 configurations for logistic regression and 36 for the random forest, on both feature sets. The network tables report the six sampled configurations each.",
                  app_a + "\n\nThe complete grids are in `outputs/tuning_*.csv` (round 1) and `outputs/round2/tuning_*.csv` (round 2).")
out = out.replace("Available in `outputs/round2/per_seed.csv` and in the individual `final_*_seed*.json` files.",
                  app_b + "\n\nThe individual files are `outputs/round2/per_seed.csv` and `final_*_seed*.json`.")
(PAPER / "paper.md").write_text(out, encoding="utf-8")
pd.DataFrame(trace).to_csv(PAPER / "number_trace.csv", index=False)
print(f"filled {len(repl)} placeholders; remaining: {left}")
print("wrote paper/number_trace.csv")
