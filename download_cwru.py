"""Download the 40 CWRU files used by MULTIDATASET_SPEC.md into data/CWRU/raw/.

Run from the project root (venv active):
    python download_cwru.py
Safe to re-run: existing valid files are skipped.
Needs: requests (pip install requests), scipy, numpy.
"""
import hashlib
import sys
import time
from pathlib import Path

import requests
from scipy.io import loadmat

BASE = "https://engineering.case.edu/sites/default/files/{}.mat"
OUT = Path("data/CWRU/raw")
LOAD_RPM = {0: 1797, 1: 1772, 2: 1750, 3: 1730}  # from the CWRU tables (approx.)

# (class, size, first_file_number); 4 consecutive numbers = load 0,1,2,3 hp
GROUPS = [
    ("Normal", "-", 97),
    ("IR", "0.007", 105), ("IR", "0.014", 169), ("IR", "0.021", 209),
    ("B", "0.007", 118), ("B", "0.014", 185), ("B", "0.021", 222),
    ("OR@6", "0.007", 130), ("OR@6", "0.014", 197), ("OR@6", "0.021", 234),
]


def check(path, expected_rpm):
    """Return (ok, message). Checks DE_time exists, plausible length, rpm matches load."""
    try:
        m = loadmat(path)
    except Exception as e:  # corrupt / HTML error page saved as .mat
        return False, f"unreadable ({e})"
    de = [k for k in m if k.endswith("_DE_time")]
    if not de:
        return False, "no *_DE_time key"
    n = m[de[0]].size
    rpm_keys = [k for k in m if k.endswith("RPM")]
    rpm = float(m[rpm_keys[0]].ravel()[0]) if rpm_keys else None
    if n < 100_000:
        return False, f"too short ({n} samples)"
    if rpm is not None and abs(rpm - expected_rpm) > 40:
        return False, f"rpm {rpm} != expected ~{expected_rpm} (wrong file number?)"
    return True, f"{n} samples, rpm={rpm}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, bad = [], []
    for cls, size, first in GROUPS:
        for load in range(4):
            num = first + load
            dest = OUT / f"{num}.mat"
            if not dest.exists() or not check(dest, LOAD_RPM[load])[0]:
                r = requests.get(BASE.format(num), timeout=60)
                if r.status_code != 200:
                    print(f"[FAIL] {num}.mat HTTP {r.status_code}")
                    bad.append(num)
                    continue
                dest.write_bytes(r.content)
                time.sleep(0.5)
            ok, msg = check(dest, LOAD_RPM[load])
            print(f"[{'OK' if ok else 'BAD'}] {num}.mat  {cls:6s} size={size:5s} load={load}hp  {msg}")
            if not ok:
                bad.append(num)
            sha = hashlib.sha256(dest.read_bytes()).hexdigest()
            rows.append(f"{num}.mat\t{cls}\t{size}\t{load}\t{sha}")
    readme = Path("data/CWRU/README_cwru.txt")
    readme.write_text(
        "Source: https://engineering.case.edu/bearingdatacenter/download-data-file\n"
        f"Downloaded: {time.strftime('%Y-%m-%d')} via download_cwru.py\n"
        "file\tclass\tsize_in\tload_hp\tsha256\n" + "\n".join(rows) + "\n",
        encoding="utf-8",
    )
    if bad:
        print("\nPROBLEMS with files:", bad)
        print("Compare these numbers with the CWRU website table and fix GROUPS above.")
        sys.exit(1)
    print(f"\nAll {len(rows)} files OK. Wrote {readme}")


if __name__ == "__main__":
    main()
