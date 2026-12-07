"""Prepare the three datasets: Wafer .tsv, CWRU hash check, dataset facts."""
import hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
DATA = ROOT / "data"
OUT = ROOT / "outputs"

# ---------------------------------------------------------------- Wafer -> tsv
for split in ("TRAIN", "TEST"):
    src = DATA / "Wafer" / f"Wafer_{split}.txt"
    dst = DATA / "Wafer" / f"Wafer_{split}.tsv"
    a = np.loadtxt(src)
    labels = a[:, 0].astype(int)
    X = a[:, 1:]
    df = pd.DataFrame(np.column_stack([labels, X]))
    df.to_csv(dst, sep="\t", header=False, index=False, float_format="%.7g")
    print(f"Wafer {split}: {X.shape[0]} x {X.shape[1]} -> {dst.name} "
          f"(class -1: {(labels == -1).sum()}, +1: {(labels == 1).sum()})")

# --------------------------------------------------------------- CWRU hashes
readme = DATA / "CWRU" / "README_cwru.txt"
rows = []
for line in readme.read_text(encoding="utf-8").splitlines():
    parts = line.split("\t")
    if len(parts) == 5 and parts[0].endswith(".mat"):
        rows.append(dict(file=parts[0], cls=parts[1], size=parts[2], load=int(parts[3]),
                         sha256=parts[4]))
bad = []
for r in rows:
    p = DATA / "CWRU" / "raw" / r["file"]
    if not p.exists():
        bad.append((r["file"], "missing")); continue
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != r["sha256"]:
        bad.append((r["file"], "hash mismatch"))
print(f"CWRU: {len(rows)} files listed, {len(bad)} problems: {bad}")

# ------------------------------------------------------------- CWRU contents
import scipy.io as sio
meta = []
for r in rows:
    m = sio.loadmat(DATA / "CWRU" / "raw" / r["file"])
    key = next((k for k in m if k.endswith("_DE_time")), None)
    x = np.asarray(m[key]).ravel().astype(np.float32)
    rpm_key = next((k for k in m if k.upper().endswith("RPM")), None)
    rpm = int(np.asarray(m[rpm_key]).ravel()[0]) if rpm_key else None
    meta.append(dict(file=r["file"], cls=r["cls"], size=r["size"], load=r["load"],
                     rpm=rpm, n=len(x), key=key))
cw = pd.DataFrame(meta)
print("\nCWRU files:", len(cw), "| total samples:", int(cw.n.sum()))
print(cw.groupby("cls").agg(files=("file", "count"), samples=("n", "sum")).to_string())
print("\nRPM per load:")
print(cw.groupby("load").rpm.agg(["min", "max", "count"]).to_string())
print("\nsignal lengths (min/median/max):", int(cw.n.min()), int(cw.n.median()), int(cw.n.max()))
cw.to_csv(OUT / "CWRU" / "files_meta.csv", index=False)

# --------------------------------------------------------------------- facts
facts = {
    "FordA": dict(train=3601, test=1320, length=500, classes=2),
    "Wafer": dict(train=1000, test=6164, length=152, classes=2,
                  train_class_counts={"-1": 97, "1": 903},
                  test_class_counts={"-1": 665, "1": 5499},
                  minority_share_train=round(97 / 1000, 4),
                  minority_share_test=round(665 / 6164, 4)),
    "CWRU": dict(files=len(cw), classes=4,
                 class_files=cw.groupby("cls").size().to_dict(),
                 total_samples=int(cw.n.sum()),
                 rpm_by_load=cw.groupby("load").rpm.first().to_dict()),
}
(OUT / "cross_dataset" / "dataset_facts.json").write_text(json.dumps(facts, indent=2))
print("\nwrote", OUT / "cross_dataset" / "dataset_facts.json")
