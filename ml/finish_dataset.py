"""Run the post-training analysis for one dataset: stats, calibration, robustness."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ds = sys.argv[1]
models = sys.argv[2] if len(sys.argv) > 2 else "LogReg,RF,CNN1D,TCN"

cmds = [
    [sys.executable, "-m", "ig4.analyze", ds],
    [sys.executable, "-m", "ig4.robustness", "--dataset", ds, "--models", models],
]
for c in cmds:
    print(">>>", " ".join(c), flush=True)
    r = subprocess.run(c, cwd=str(ROOT))
    print("<<< exit", r.returncode, flush=True)
