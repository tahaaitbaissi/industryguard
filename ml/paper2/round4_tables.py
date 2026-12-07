"""Generate Round-4 LaTeX tables from the CSV artefacts."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "paper"
SETS = [("FordA", "FordA"), ("CWRU", "CWRU"), ("Paderborn", "Paderborn")]
NICE = {"LogReg[v3]": "LogReg (v3)", "RF[v3]": "RF (v3)", "XGBoost[v3]": "XGBoost (v3)",
        "SVM[v3]": "SVM (v3)", "MLP[v3]": "MLP (v3)",
        "LogReg[v1]": "LogReg (v1)", "RF[v1]": "RF (v1)", "XGBoost[v1]": "XGBoost (v1)",
        "SVM[v1]": "SVM (v1)", "MLP[v1]": "MLP (v1)",
        "CNN1D": "1D CNN", "TCN": "TCN", "LSTM": "LSTM", "GRU": "GRU",
        "ResNet1D": "ResNet1D", "Inception1D": "InceptionTime",
        "ROCKET": "ROCKET", "MiniRocket": "MiniRocket"}


def fmt(x, nd=4):
    return "--" if pd.isna(x) else f"{x:.{nd}f}"


def dataset_table(ds, label):
    o = ROOT / "outputs" / ds / "round4"
    ft = o / "final_table.csv"
    if not ft.exists():
        return None
    t = pd.read_csv(ft)
    fn = o / "finals.csv"
    nd = {}
    if fn.exists():
        nd = pd.read_csv(fn).groupby("model")["seed"].count().to_dict()
    ci = o / "stats_ci.csv"
    cid = {}
    if ci.exists():
        for _, r in pd.read_csv(ci).iterrows():
            cid[r["model"]] = (r["f1_lo"], r["f1_hi"])
    rows = []
    for _, r in t.sort_values("f1_mean", ascending=False).iterrows():
        m = r["model"]
        lo, hi = cid.get(m, (np.nan, np.nan))
        n_seeds = int(nd.get(m, 5))
        rows.append(f"{NICE.get(m, m)} & {fmt(r['f1_mean'])} $\\pm$ {fmt(r['f1_sd'])} & "
                    f"[{fmt(lo)}, {fmt(hi)}] & {fmt(r['auc_mean'])} & "
                    f"{fmt(r['train_s'], 1)} & {n_seeds} \\\\")
    return (f"\\begin{{table*}}[t]\n\\centering\n"
            f"\\caption{{{label}: test macro-F1 (mean $\\pm$ sd) with the "
            f"combined seed+test interval, AUC, training time per run, and seed count.}}\n"
            f"\\label{{tab:{ds.lower()}}}\n\\footnotesize\n"
            "\\begin{tabular}{@{}lccccc@{}}\n\\toprule\n"
            "Model & Macro-F1 & 95\\% interval & AUC & Train (s) & Seeds \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table*}")


def tost_table():
    rows = []
    for ds, _ in SETS:
        p = ROOT / "outputs" / ds / "round4" / "tost.csv"
        if not p.exists():
            continue
        t = pd.read_csv(p)
        for _, r in t.iterrows():
            rows.append(f"{ds} & {NICE.get(r['a'], r['a'])} vs {NICE.get(r['b'], r['b'])} & "
                        f"{r['margin']:.2f} & {r['delta']:+.4f} & "
                        f"[{r['lo']:+.4f}, {r['hi']:+.4f}] & {r['verdict']} \\\\")
    if not rows:
        return None
    return ("\\begin{table*}[t]\n\\centering\n"
            "\\caption{TOST equivalence tests (paired bootstrap, 90\\% interval of the "
            "difference). Equivalent when the interval lies inside $(-\\delta,+\\delta)$.}\n"
            "\\label{tab:tost}\n\\small\n"
            "\\begin{tabular}{@{}llcccc@{}}\n\\toprule\n"
            "Dataset & Pair & $\\delta$ & $\\Delta$ & 90\\% CI & Verdict \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table*}")


def calibration_table():
    rows = []
    for ds, _ in SETS:
        p = ROOT / "outputs" / ds / "round4" / "calibration.csv"
        if not p.exists():
            continue
        t = pd.read_csv(p)
        for model in t.model.unique():
            sub = t[t.model == model].set_index("calibrator")
            raw = sub.loc["raw"]
            best = sub.drop(index="raw").sort_values("nll").iloc[0]
            rows.append(f"{ds} & {NICE.get(model, model)} & {raw['nll']:.3f} & "
                        f"{raw['ece15']:.3f} & {best['nll']:.3f} & {best['ece15']:.3f} & "
                        f"{best.name} \\\\")
    if not rows:
        return None
    return ("\\begin{table*}[t]\n\\centering\n"
            "\\caption{Calibration before and after the best validation-fitted "
            "calibrator (temperature, Platt, or isotonic).}\n"
            "\\label{tab:calibration}\n\\small\n"
            "\\begin{tabular}{@{}llcccccc@{}}\n\\toprule\n"
            "Dataset & Model & NLL raw & ECE raw & NLL cal. & ECE cal. & Calibrator \\\\\n"
            "\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table*}")


def cross_table():
    rows = []
    for ds, _ in SETS:
        p = ROOT / "outputs" / ds / "round4" / "final_table.csv"
        if not p.exists():
            continue
        t = pd.read_csv(p).set_index("model")
        for m in t.index:
            rows.append((m, ds, float(t.loc[m, "f1_mean"])))
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["model", "dataset", "f1"]).pivot(
        index="model", columns="dataset", values="f1")
    df["mean_rank"] = df.rank(ascending=False).mean(axis=1)
    df = df.sort_values("mean_rank")
    lines = []
    for m, r in df.iterrows():
        vals = " & ".join(fmt(r.get(ds, np.nan)) if ds in df.columns else "--"
                          for ds, _ in SETS)
        lines.append(f"{NICE.get(m, m)} & {vals} & {r['mean_rank']:.1f} \\\\")
    return ("\\begin{table*}[t]\n\\centering\n"
            "\\caption{Cross-dataset test macro-F1 and descriptive average rank (three "
            "datasets are too few for Friedman/Nemenyi).}\n"
            "\\label{tab:cross}\n\\small\n"
            "\\begin{tabular}{@{}lcccc@{}}\n\\toprule\n"
            "Model & FordA & CWRU & Paderborn & Avg rank \\\\\n\\midrule\n"
            + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n\\end{table*}")


def threshold_table():
    p = ROOT / "outputs" / "FordA" / "round4" / "thresholds.csv"
    if not p.exists():
        return None
    t = pd.read_csv(p)
    if not len(t):
        return None
    keep = ("LogReg[v3]", "RF[v3]", "CNN1D", "TCN", "Inception1D")
    t = t[t["model"].isin(keep)]
    lines = []
    for _, r in t.iterrows():
        rule = str(r["rule"]).replace("_", r"\_")
        lines.append(f"{NICE.get(r['model'], r['model'])} & {rule} & "
                     f"{r['threshold']:.3f} & {int(r['fn'])} & {int(r['fp'])} \\\\")
    return ("\\begin{table}[t]\n\\centering\n"
            "\\caption{FordA: thresholds chosen on validation only and applied to the "
            "test set, with the resulting false negatives and false positives.}\n"
            "\\label{tab:thresholds}\n\\footnotesize\n"
            "\\begin{tabular}{@{}llccc@{}}\n\\toprule\n"
            "Model & Rule & Threshold & FN & FP \\\\\n\\midrule\n"
            + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}")


def latency_table():
    p = ROOT / "outputs" / "round4" / "latency.csv"
    if not p.exists():
        return None
    t = pd.read_csv(p)
    if not len(t):
        return None
    lines = []
    for _, r in t.iterrows():
        path_s = str(r["path"]).replace("_", r"\_")
        lines.append(f"{NICE.get(r['model'], r['model'])} & {path_s} & "
                     f"{int(r['batch'])} & {r['p50']:.2f} & {r['p95']:.2f} & "
                     f"{r['p99']:.2f} \\\\")
    return ("\\begin{table*}[t]\n\\centering\n"
            "\\caption{End-to-end latency in milliseconds (preprocessing included) for "
            "the in-process path and the FastAPI service.}\n"
            "\\label{tab:latency}\n\\small\n"
            "\\begin{tabular}{@{}llcccc@{}}\n\\toprule\n"
            "Model & Path & Batch & p50 & p95 & p99 \\\\\n\\midrule\n"
            + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n\\end{table*}")


out = []
for ds, label in SETS:
    t = dataset_table(ds, label)
    if t:
        out.append(t)
for f in (tost_table, calibration_table, cross_table, threshold_table, latency_table):
    t = f()
    if t:
        out.append(t)
(PAPER / "tables_round4.tex").write_text("\n\n".join(out), encoding="utf-8")
print(f"wrote {len(out)} tables to paper/tables_round4.tex")
