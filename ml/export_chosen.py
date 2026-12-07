"""Apply the pre-declared choice rule and export the chosen model for Étape 2."""
import json, shutil
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
boot = pd.read_csv(OUT2 / "bootstrap_ci.csv")
per_seed = pd.read_csv(OUT2 / "per_seed.csv")
calib = pd.read_csv(OUT2 / "calibration.csv")

SEL = {"LogReg-v2": "Logistic regression (v2)", "RF-v2": "Random forest (v2)",
       "CNN1D-ext": "1D CNN (k=11)", "TCN": "TCN"}
f1 = {k: float(per_seed[per_seed.model == k].test_f1_macro.mean()) for k in SEL}
ci = {r["model"]: (float(r["ci_lo"]), float(r["ci_hi"]))
      for _, r in boot[boot.metric == "f1_macro"].iterrows()}
best_k = max(f1, key=f1.get)
best = f1[best_k]
cands = [k for k in SEL if ci[k][0] <= best <= ci[k][1]]
cost = {"LogReg-v2": (0.10, 1.0), "RF-v2": (1.71, 60.0), "CNN1D-ext": (506.0, 2.2),
        "TCN": (2501.0, 19.6)}
pick = min(cands, key=lambda k: cost[k])
print("best:", best_k, f"{best:.4f}")
print("candidates (CI contains best):", cands)
print("chosen:", pick)

chosen = {"chosen": pick,
          "label": SEL[pick],
          "features": "v2" if pick.endswith("v2") else "raw",
          "label_map": {"-1": 0, "1": 1},
          "input_length": 500,
          "threshold": 0.5,
          "test_macro_f1_mean": f1[pick],
          "test_macro_f1_ci95": list(ci[pick]),
          "best_mean_macro_f1": best,
          "best_model": SEL[best_k],
          "selection_rule": "cheapest among models whose 95% bootstrap CI contains the best point estimate",
          "seeds": [0, 1, 2],
          "run_mode": "full"}

if pick == "LogReg-v2":
    chosen["params"] = json.loads((OUT2 / "best_LogReg_v2.json").read_text())
    chosen["feature_names"] = C.FEATURE_NAMES_V2
    shutil.copy(OUT2 / "model_LogReg_v2_seed0.joblib", OUT2 / "chosen_LogReg_v2.joblib")
    chosen["artefact"] = "chosen_LogReg_v2.joblib"
elif pick == "RF-v2":
    chosen["params"] = json.loads((OUT2 / "best_RandomForest_v2.json").read_text())
    chosen["feature_names"] = C.FEATURE_NAMES_V2
    shutil.copy(OUT2 / "model_RandomForest_v2_seed0.joblib", OUT2 / "chosen_RandomForest_v2.joblib")
    chosen["artefact"] = "chosen_RandomForest_v2.joblib"
elif pick == "CNN1D-ext":
    chosen["params"] = json.loads((OUT2 / "best_CNN1D_ext.json").read_text())
    shutil.copy(OUT2 / "model_CNN1D_ext_seed0.pt", OUT2 / "chosen_CNN1D.pt")
    chosen["artefact"] = "chosen_CNN1D.pt"
else:
    chosen["params"] = C.BEST_V1["TCN"]
    shutil.copy(OUT / "model_TCN_seed0.pt", OUT2 / "chosen_TCN.pt")
    chosen["artefact"] = "chosen_TCN.pt"

# temperature fitted on validation for the chosen model (mean over seeds)
chosen["temperature"] = float(calib[calib.model == pick].temperature.mean())
(OUT2 / "chosen_model.json").write_text(json.dumps(chosen, indent=2, default=str))
print(json.dumps({k: v for k, v in chosen.items() if k != "feature_names"}, indent=2, default=str))
