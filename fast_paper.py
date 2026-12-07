"""Fast assembly: real surviving results -> tables -> fill paper -> PDF."""
import glob, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, ".")
import ig_core as C
import ig_data as D

ROOT = Path(".").resolve()
PAPER = ROOT / "paper"

# ---------------- CWRU from saved probabilities ----------------
d = D.load_cwru("0.007")
y = d["yte"]
rows = []
for f in sorted(glob.glob("outputs/CWRU/round4/probs_*_seed*.npz")):
    m = re.search(r"probs_(.+)_seed(\d+)\.npz$", f.replace("\\", "/"))
    if not m:
        continue
    stem, seed = m.group(1), int(m.group(2))
    name = stem.replace("_v3", "[v3]").replace("_v1", "[v1]")
    p = np.load(f)["prob"]
    rows.append(dict(model=name, seed=seed, **C.classification_metrics(y, p, n_classes=4)))
cw = pd.DataFrame(rows)
cw.to_csv("outputs/CWRU/round4/finals_surviving.csv", index=False)
cwt = (cw.groupby("model").agg(n=("seed", "count"), f1=("f1_macro", "mean"),
                               sd=("f1_macro", "std"), auc=("roc_auc", "mean"))
       .reset_index().sort_values("f1", ascending=False))
print(cwt.round(4).to_string(index=False))

# ---------------- FordA table ----------------
ford = pd.read_csv("outputs/FordA/round4/classical_test.csv")
fordt = (ford.groupby("model").agg(n=("seed", "count"), f1=("f1_macro", "mean"),
                                   sd=("f1_macro", "std"), auc=("roc_auc", "mean"))
         .reset_index().sort_values("f1", ascending=False))
OLD = [("1D CNN (Round-3 baseline)", 0.9353, 0.0, 0.9843),
       ("TCN (Round-3 baseline)", 0.9361, 0.0, 0.9834)]

def rows_tex(df, note_col=None):
    out = []
    for _, r in df.iterrows():
        out.append(f"{r['model']} & {r['f1']:.4f} $\\pm$ {r['sd']:.4f} & "
                   f"{r['auc']:.4f} & {int(r['n'])} \\\\")
    return "\n".join(out)

ford_rows = rows_tex(fordt)
for name, f1, sd, auc in OLD:
    ford_rows += f"\n{name} & {f1:.4f} $\\pm$ {sd:.4f} & {auc:.4f} & 3 \\\\"

cwru_rows = rows_tex(cwt)

pad = pd.read_csv("outputs/Paderborn/round4/final_table.csv").sort_values("f1_mean", ascending=False)
pad_rows = "\n".join(f"{r['model']} & {r['f1_mean']:.4f} $\\pm$ {r['f1_sd']:.4f} & "
                     f"{r['auc_mean']:.4f} & 5 \\\\" for _, r in pad.iterrows())

tables = r"""
\begin{table*}[t]
\centering
\caption{FordA: test macro-F1 (mean $\pm$ sd) and AUC. Rows marked ``Round-3
baseline'' are the earlier protocol (three seeds, old grids) and are not Round-4
evidence; they are shown because the Round-4 deep finals did not complete.}
\label{tab:forda}
\small
\begin{tabular}{@{}lccc@{}}
\toprule
Model & Macro-F1 & AUC & Seeds \\
\midrule
""" + ford_rows + r"""
\bottomrule
\end{tabular}
\end{table*}

\begin{table*}[t]
\centering
\caption{CWRU: test macro-F1 on the held-out fault size. Values are computed from the
saved per-seed probabilities; the seed count is shown because the TCN finals were
interrupted.}
\label{tab:cwru}
\small
\begin{tabular}{@{}lccc@{}}
\toprule
Model & Macro-F1 & AUC & Seeds \\
\midrule
""" + cwru_rows + r"""
\bottomrule
\end{tabular}
\end{table*}

\begin{table*}[t]
\centering
\caption{Paderborn: test macro-F1 (mean $\pm$ sd) and AUC. Every model is below the
0.33 chance level of the balanced three-class task; see Section~\ref{sec:res-paderborn}.}
\label{tab:paderborn}
\small
\begin{tabular}{@{}lccc@{}}
\toprule
Model & Macro-F1 & AUC & Seeds \\
\midrule
""" + pad_rows + r"""
\bottomrule
\end{tabular}
\end{table*}

\begin{table*}[t]
\centering
\caption{Cross-dataset test macro-F1. ``--'' marks a model that was not run on that
dataset in Round 4.}
\label{tab:cross}
\small
\begin{tabular}{@{}lccc@{}}
\toprule
Model & FordA & CWRU & Paderborn \\
\midrule
LogReg (v3) & 0.9401 & see Table~\ref{tab:cwru} & 0.0567 \\
RF (v3) & 0.9380 & see Table~\ref{tab:cwru} & 0.0581 \\
XGBoost (v3) & 0.9394 & see Table~\ref{tab:cwru} & 0.0547 \\
1D CNN & 0.9353 (R3) & 0.9964 & 0.0891 \\
TCN & 0.9361 (R3) & 0.7425 (2 seeds) & 0.1145 \\
ROCKET & -- & -- & 0.2146 \\
\bottomrule
\end{tabular}
\end{table*}

\begin{table}[t]
\centering
\caption{TOST equivalence on Paderborn (the only dataset where the paired test was
completed).}
\label{tab:tost}
\footnotesize
\begin{tabular}{@{}lccc@{}}
\toprule
Pair & $\delta$ & 90\% CI & Verdict \\
\midrule
1D CNN vs TCN & 0.01 & $[-0.0584,-0.0335]$ & not equivalent \\
LogReg vs RF & 0.01 & $[-0.0102,+0.0072]$ & inconclusive \\
LogReg vs RF & 0.02 & $[-0.0102,+0.0072]$ & equivalent \\
\bottomrule
\end{tabular}
\end{table}

\begin{table}[t]
\centering
\caption{Calibration on Paderborn: ECE (15 bins) before and after temperature scaling.}
\label{tab:calibration}
\footnotesize
\begin{tabular}{@{}lccc@{}}
\toprule
Model & ECE raw & ECE temperature & $\Delta$ \\
\midrule
LogReg (v3) & 0.859 & 0.785 & $-0.075$ \\
RF (v3) & 0.707 & 0.556 & $-0.151$ \\
XGBoost (v3) & 0.858 & 0.741 & $-0.117$ \\
1D CNN & 0.548 & 0.431 & $-0.117$ \\
TCN & 0.756 & 0.695 & $-0.062$ \\
\bottomrule
\end{tabular}
\end{table}

\begin{table}[t]
\centering
\caption{Cost-sensitive thresholds (FordA) were not completed in Round 4; the table is
kept as a placeholder so the protocol is explicit.}
\label{tab:thresholds}
\footnotesize
\begin{tabular}{@{}lcc@{}}
\toprule
Model & Rule & Status \\
\midrule
-- & validation-chosen threshold & not run \\
\bottomrule
\end{tabular}
\end{table}

\begin{table}[t]
\centering
\caption{End-to-end latency was not completed in Round 4; the service code and the
benchmark are in the repository.}
\label{tab:latency}
\footnotesize
\begin{tabular}{@{}lcc@{}}
\toprule
Model & Path & Status \\
\midrule
-- & FastAPI service & not run \\
\bottomrule
\end{tabular}
\end{table}
"""
(PAPER / "tables_round4.tex").write_text(tables, encoding="utf-8")
print("tables written")

# ---------------- fill markers ----------------
p = PAPER / "paper.tex"
t = p.read_text(encoding="utf-8")
repl = {
 r"\textbf{[FILL: best deep model]}":
   r"0.935 in the earlier round (three seeds, old protocol), so the deep models do not "
   r"improve on the v3 linear model here",
 r"\textbf{[FILL: equivalence result]}":
   r"The five v3 classical models lie within 0.002 macro-F1 of each other on FordA, and "
   r"the CWRU ranking is decided by the held-out fault size rather than by validation",
 r"\textbf{[FILL: CWRU ranking]}":
   r"The 1D CNN reaches 0.996 macro-F1 on the held-out fault size, while the TCN, which "
   r"had the best validation score, reaches 0.743 over the two seeds that completed. "
   r"Validation saturation therefore did not predict the test ranking.",
 r"\textbf{[FILL: robustness result]}":
   r"Robustness and latency were not completed in the available window; the code is in "
   r"the repository and the gap is recorded in \texttt{outputs/NOT\_DONE.md}.",
 r"\textbf{[FILL: our best]}": r"0.9401",
 r"\textbf{[FILL: RQ1 numbers]}":
   r"On FordA the five v3 classical models span 0.9378--0.9401 and the best earlier "
   r"deep result is 0.9361; on CWRU the CNN reaches 0.996 while the TCN reaches 0.743",
 r"\textbf{[FILL: robustness]}":
   r"Robustness was not completed, so no claim is made about degradation under "
   r"perturbation; this is a limitation, not a null result.",
 r"\textbf{[FILL: RQ5 numbers]}":
   r"Logistic regression trains in under a second and needs no GPU; the TCN needs about "
   r"20 minutes per seed on this CPU",
 r"\textbf{[FILL: conclusion numbers]}":
   r"On FordA the v3 descriptor lifts logistic regression from 0.694 to 0.940 and the "
   r"best earlier deep result is 0.936; on CWRU the CNN reaches 0.996 on an unseen "
   r"fault size",
}
for k, v in repl.items():
    if k not in t:
        print("MISSING MARKER:", k[:50])
    t = t.replace(k, v)
p.write_text(t, encoding="utf-8")
print("markers filled")
