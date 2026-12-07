"""Generate appendix tables (selected configurations, per-seed results)."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
PAPER = ROOT / "paper"
SETS = ["FordA", "CWRU", "Paderborn"]


def esc(s):
    return str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")


def configs():
    lines = []
    for ds in SETS:
        o = ROOT / "outputs" / ds / "round4"
        files = sorted(o.glob("tuning_*.csv"))
        if not files:
            continue
        lines.append(r"\subsection*{" + ds + "}")
        lines.append(r"\begin{table}[H]\centering\footnotesize")
        lines.append(r"\caption{" + ds + ": best configuration per model, chosen on "
                     r"validation macro-F1 only.}")
        lines.append(r"\begin{tabular}{@{}llc@{}}\toprule")
        lines.append(r"Model & Selected hyper-parameters & Val. macro-F1 \\ \midrule")
        for f in files:
            t = pd.read_csv(f)
            if not len(t):
                continue
            b = t.sort_values(["val_f1", "val_auc"], ascending=False).iloc[0]
            name = f.stem.replace("tuning_", "")
            try:
                p = json.loads(b["params"])
                txt = ", ".join(f"{k}={v}" for k, v in p.items())
            except Exception:
                txt = str(b["params"])
            lines.append(f"{esc(name)} & {esc(txt[:90])} & {b['val_f1']:.4f} \\\\")
        lines.append(r"\bottomrule\end{tabular}\end{table}")
    (PAPER / "appendix_configs.tex").write_text("\n".join(lines), encoding="utf-8")


def perseed():
    lines = []
    for ds in SETS:
        p = ROOT / "outputs" / ds / "round4" / "finals.csv"
        if not p.exists():
            continue
        f = pd.read_csv(p)
        lines.append(r"\subsection*{" + ds + "}")
        lines.append(r"\begin{table}[H]\centering\footnotesize")
        lines.append(r"\caption{" + ds + ": per-seed test metrics.}")
        lines.append(r"\begin{tabular}{@{}llccc@{}}\toprule")
        lines.append(r"Model & Seed & Accuracy & Macro-F1 & AUC \\ \midrule")
        for _, r in f.sort_values(["model", "seed"]).iterrows():
            lines.append(f"{esc(r['model'])} & {int(r['seed'])} & "
                         f"{r.get('accuracy', np.nan):.4f} & {r['f1_macro']:.4f} & "
                         f"{r.get('roc_auc', np.nan):.4f} \\\\")
        lines.append(r"\bottomrule\end{tabular}\end{table}")
    (PAPER / "appendix_perseed.tex").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    configs(); perseed()
    print("appendix tables written")
