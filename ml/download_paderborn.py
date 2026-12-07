"""Download and extract the Paderborn subset (4 bearings per class)."""
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
RAW = ROOT / "data" / "Paderborn" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
BASE = "https://groups.uni-paderborn.de/kat/BearingDataCenter/"

BEARINGS = {
    "healthy": ["K001", "K002", "K003", "K004"],
    "IR": ["KI01", "KI03", "KI04", "KI05"],
    "OR": ["KA01", "KA03", "KA04", "KA05"],
}

for cls, codes in BEARINGS.items():
    for code in codes:
        rar = RAW / f"{code}.rar"
        out = RAW / code
        if out.exists() and any(out.rglob("*.mat")):
            print(f"{code}: already extracted", flush=True)
            continue
        if not rar.exists() or rar.stat().st_size < 1_000_000:
            print(f"{code}: downloading", flush=True)
            for attempt in range(3):
                try:
                    urllib.request.urlretrieve(BASE + f"{code}.rar", rar)
                    break
                except Exception as e:
                    print(f"  retry {attempt+1}: {e}", flush=True)
                    time.sleep(5)
        out.mkdir(exist_ok=True)
        print(f"{code}: extracting", flush=True)
        r = subprocess.run(["tar", "-xf", str(rar), "-C", str(out)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(f"  extract failed: {r.stderr[-300:]}", flush=True)
        n = len(list(out.rglob("*.mat")))
        print(f"{code}: {n} .mat files", flush=True)

total = len(list(RAW.rglob("*.mat")))
print(f"TOTAL .mat files: {total}", flush=True)
