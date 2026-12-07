# RESUME — state at shutdown (2026-11-13)

## Complete and on disk

| Item | Where |
|---|---|
| FordA (round 2): finals, CIs, calibration, ablation, CV, figures | `outputs/round2/` |
| Wafer: finals, calibration, CV, confusion/ROC/cost figures, errors, McNemar | `outputs/Wafer/` |
| Dataset facts, pilot, hashes | `outputs/cross_dataset/`, `data/CWRU/README_cwru.txt` |
| Paper with dataset section, protocol section, Wafer results | `paper/paper.tex` (15 pages) |
| Deviations log (multi-dataset) | `outputs/DEVIATIONS.md` §13 |

## Interrupted

CWRU rotation 0.007 was in neural-network tuning when the machine was stopped.
`outputs/CWRU/0_007/tuning_classical.csv` is saved. The four CNN and two TCN trials
that had finished were **lost**, because `tuning_nn.csv` used to be written only at the
end of the stage.

**Fixed after the interruption:** `run_dataset.py::tune_nn` now appends every trial to
`tuning_nn.csv` as soon as it finishes and skips configurations already present, so a
shutdown now loses at most one trial (~2 min CNN, ~7 min TCN). This has been checked
for syntax but not yet exercised end to end.

## To resume

```powershell
.\.venv\Scripts\Activate.ps1

# re-runs 0.007 from the start (classical tuning is redone in ~2 min, nets resume
# from the checkpoint file), then 0.014, 0.021 and the leaky demonstration
python run_all_cwru.py

# cross-dataset table + figure once the three rotations exist
python cross_dataset.py

# paper
cd paper
pdflatex paper.tex
pdflatex paper.tex
```

Expected remaining compute: about 4.5–5 h on this laptop (three rotations at
~85 min each plus the leaky run).

## Still to write after the CWRU results exist

1. `paper/paper.tex`: CWRU results subsection, cross-dataset subsection, abstract and
   conclusions updated with the three-dataset numbers.
2. `paper/CHECKLIST_DONE.md`: mark the CWRU items.
3. `outputs/DEVIATIONS.md`: add the CWRU test numbers and any surprise.

## Note on the CWRU validation set

Every configuration reached validation macro-F1 = 1.000 in the trials that completed,
because validation shares bearing identity with training (the protocol says so). The
selection is therefore effectively arbitrary among ties and must be described as such
in the paper: the CWRU hyper-parameters are not meaningfully tuned.
