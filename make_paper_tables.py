"""Generate the LaTeX tables for the CWRU and cross-dataset sections from the CSVs."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
OUT = ROOT / "outputs"
PAPER = ROOT / "paper"

ROTS = ["0_007", "0_014", "0_021"]
MODELS = ["LogReg[generic]", "RF[generic]", "LogReg[designed]", "RF[designed]",
          "CNN1D", "TCN"]
NICE = {"LogReg[generic]": "LogReg[generic]", "RF[generic]": "RF[generic]",
        "LogReg[designed]": "LogReg[designed]", "RF[designed]": "RF[designed]",
        "CNN1D": "1D CNN", "TCN": "TCN"}

tabs = []

# ---------------------------------------------------------------- CWRU table
tabs_rot = {}
for r in ROTS:
    p = OUT / "CWRU" / r / "final_table.csv"
    if p.exists():
        tabs_rot[r] = pd.read_csv(p).set_index("model")
if len(tabs_rot) == 3:
    rows = []
    for m in MODELS:
        if not all(m in t.index for t in tabs_rot.values()):
            continue
        per = [tabs_rot[r].loc[m, "f1_mean"] for r in ROTS]
        mean = float(np.mean(per))
        sd = float(np.std(per, ddof=1))
        rec = [np.mean([tabs_rot[r].loc[m, f"recall_c{c}"] if f"recall_c{c}" in tabs_rot[r].columns
                        else np.nan for r in ROTS]) for c in range(4)]
        faults = np.mean([tabs_rot[r].loc[m, "f1_faults"] if "f1_faults" in tabs_rot[r].columns
                          else np.nan for r in ROTS])
        tr = np.mean([tabs_rot[r].loc[m, "train_s"] for r in ROTS])
        rows.append(f"{NICE[m]} & {mean:.4f} $\\pm$ {sd:.4f} & "
                    + " & ".join(f"{v:.4f}" for v in per)
                    + f" & {faults:.4f} & {rec[0]:.3f} & {rec[1]:.3f} & {rec[2]:.3f} & {rec[3]:.3f}"
                    + f" & {tr:.1f} \\\\")
    tabs.append(r"""\begin{table*}[t]
\centering
\caption{CWRU, leave-one-fault-size-out protocol. Macro-F1 per rotation and mean
$\pm$ standard deviation over the three rotations; faults-only macro-F1 uses IR, B and
OR only; per-class recall is the mean over rotations.}
\label{tab:cwru}
\small
\begin{tabular}{@{}lcccccccccc@{}}
\toprule
Model & Mean macro-F1 & 0.007 & 0.014 & 0.021 & Faults-only F1 & Rec.\ Normal & Rec.\ IR & Rec.\ B & Rec.\ OR & Train (s) \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table*}""")

# --------------------------------------------------------------- leaky table
leak = OUT / "CWRU" / "leaky" / "final_table.csv"
if leak.exists() and len(tabs_rot) == 3:
    lt = pd.read_csv(leak).set_index("model")
    rows = []
    for m in MODELS:
        if m not in lt.index:
            continue
        clean = float(np.mean([tabs_rot[r].loc[m, "f1_mean"] for r in ROTS]))
        leaky = float(lt.loc[m, "f1_mean"])
        rows.append(f"{NICE[m]} & {clean:.4f} & {leaky:.4f} & {leaky - clean:+.4f} \\\\")
    tabs.append(r"""\begin{table}[t]
\centering
\caption{CWRU: recording-level protocol versus the \textbf{LEAKY} random-window split
(same configurations, test evaluated once). The last column is the inflation caused by
splitting windows from one recording across train and test.}
\label{tab:leaky}
\footnotesize
\begin{tabular}{@{}lccc@{}}
\toprule
Model & Recording-level & \textbf{LEAKY} & Inflation \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table}""")

# --------------------------------------------------------- cross-dataset table
cross = OUT / "cross_dataset" / "cross_dataset_f1.csv"
if cross.exists():
    c = pd.read_csv(cross).set_index("model")
    order = [m for m in MODELS if m in c.index]
    rows = []
    for m in order:
        vals = [f"{c.loc[m, d]:.4f}" if d in c.columns else "--" for d in ("FordA", "Wafer", "CWRU")]
        rows.append(f"{NICE[m]} & " + " & ".join(vals) + " \\\\")
    tabs.append(r"""\begin{table*}[t]
\centering
\caption{Cross-dataset test macro-F1. FordA and Wafer are official splits; CWRU is the
mean over the three leave-one-fault-size-out rotations.}
\label{tab:cross}
\small
\begin{tabular}{@{}lccc@{}}
\toprule
Model & FordA & Wafer & CWRU \\
\midrule
""" + "\n".join(rows) + r"""
\bottomrule
\end{tabular}
\end{table*}""")

(PAPER / "tables_multidataset.tex").write_text("\n\n".join(tabs), encoding="utf-8")
print(f"wrote {PAPER / 'tables_multidataset.tex'} with {len(tabs)} tables")
