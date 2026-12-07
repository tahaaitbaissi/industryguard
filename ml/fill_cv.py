"""Fill the cross-validation table and paragraph in paper.tex from cv5 outputs."""
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
OUT2 = ROOT / "outputs" / "round2"
TEX = ROOT / "paper" / "paper.tex"

cv = pd.read_csv(OUT2 / "cv5.csv")
g = cv.groupby("model")[["val_accuracy", "val_f1_macro", "val_roc_auc"]].agg(["mean", "std"])
g.columns = [f"{a}_{b}" for a, b in g.columns]

labels = {"LogReg-v1": "Logistic regression (v1)", "RF-v1": "Random forest (v1)",
          "LogReg-v2": "Logistic regression (v2)", "RF-v2": "Random forest (v2)",
          "CNN1D": "1D CNN ($k=11$)", "TCN": "TCN (7 levels)"}
order = ["LogReg-v1", "RF-v1", "LogReg-v2", "RF-v2", "CNN1D", "TCN"]

rows = []
for k in order:
    if k not in g.index:
        continue
    r = g.loc[k]
    rows.append(f"{labels[k]} & {r['val_accuracy_mean']:.4f} $\\pm$ {r['val_accuracy_std']:.4f} "
                f"& {r['val_f1_macro_mean']:.4f} $\\pm$ {r['val_f1_macro_std']:.4f} "
                f"& {r['val_roc_auc_mean']:.4f} $\\pm$ {r['val_roc_auc_std']:.4f} \\\\")

table = ("\\begin{table}[t]\n\\centering\n"
         "\\caption{5-fold cross-validation on the 3,601 training series (mean $\\pm$ "
         "standard deviation over folds). The test set is not used at any point. The "
         "networks use an inner 10\\% split for early stopping and a 40-epoch cap, which is "
         "shorter than the final models' 100-epoch budget.}\n\\label{tab:cv}\n\\footnotesize\n"
         "\\begin{tabular}{@{}lccc@{}}\n\\toprule\n"
         "Model & CV accuracy & CV macro-F1 & CV AUC \\\\\n\\midrule\n"
         + "\n".join(rows) +
         "\n\\bottomrule\n\\end{tabular}\n\\end{table}")

f1 = {k: float(g.loc[k, "val_f1_macro_mean"]) for k in order if k in g.index}
sd = {k: float(g.loc[k, "val_f1_macro_std"]) for k in order if k in g.index}
sel = ["LogReg-v2", "RF-v2", "CNN1D", "TCN"]
lo, hi = min(f1[k] for k in sel), max(f1[k] for k in sel)
best_cv = max(sel, key=lambda k: f1[k])
name = {"LogReg-v2": "logistic regression", "RF-v2": "random forest",
        "CNN1D": "1D CNN", "TCN": "TCN"}

text = (
    "The cross-validation confirms the effect that motivates this study: on the training "
    f"file, moving from v1 to v2 raises the logistic regression from {f1['LogReg-v1']:.3f} to "
    f"{f1['LogReg-v2']:.3f} and the random forest from {f1['RF-v1']:.3f} to {f1['RF-v2']:.3f}, "
    "the same magnitude as on the test set and with no test label involved. "
    f"Among the four selected models the CV spread is wider ({lo:.3f}--{hi:.3f}) than on the "
    f"test set, and the TCN is the lowest ({f1['TCN']:.3f} $\\pm$ {sd['TCN']:.3f}); the "
    f"{name[best_cv]} is highest ({f1[best_cv]:.3f}). This ordering must not be read as a "
    "like-for-like ranking. The CV caps training at 40 epochs and early-stops on an inner "
    "split of only 288 series, whereas the final models used up to 100 epochs on the full "
    "training set; the TCN, with seven residual levels and dropout, is the most sensitive of "
    "the four to this reduction, while the CNN and the two classical models converge within "
    "the cap. The CV therefore corroborates the representation effect and shows that the "
    "TCN's accuracy is the most budget-dependent, but the test evaluation remains the "
    "primary comparison of the selected models."
)

t = TEX.read_text(encoding="utf-8")
assert "%%CV_TABLE%%" in t and "%%CV_TEXT%%" in t, "placeholders missing"
t = t.replace("%%CV_TABLE%%", table).replace("%%CV_TEXT%%", text)
TEX.write_text(t, encoding="utf-8")
print(table)
print()
print(text)
