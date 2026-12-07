"""Run the three CWRU rotations end to end, then the leaky demonstration."""
import subprocess, sys, time
from pathlib import Path

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
PY = sys.executable

for rot in ("0.007", "0.014", "0.021"):
    name = f"CWRU[{rot}]"
    t0 = time.perf_counter()
    print(f"\n===== {name} : tune + final =====", flush=True)
    r = subprocess.run([PY, str(ROOT / "run_dataset.py"), name, "all"], cwd=ROOT)
    if r.returncode != 0:
        print(f"{name} FAILED", flush=True); sys.exit(1)
    print(f"===== {name} : analysis =====", flush=True)
    r = subprocess.run([PY, str(ROOT / "analyze_dataset.py"), name], cwd=ROOT)
    if r.returncode != 0:
        print(f"{name} analysis FAILED", flush=True); sys.exit(1)
    print(f"{name} done in {(time.perf_counter()-t0)/60:.1f} min", flush=True)

print("\n===== CWRU leaky demonstration =====", flush=True)
subprocess.run([PY, str(ROOT / "run_leaky.py")], cwd=ROOT)
subprocess.run([PY, str(ROOT / "analyze_dataset.py"), "CWRU[leaky]"], cwd=ROOT)
print("\nALL CWRU RUNS DONE", flush=True)
