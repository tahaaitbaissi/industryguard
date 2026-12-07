# Final QA checklist — three-dataset extension (MULTIDATASET_SPEC §7)

Status legend: [x] done, [~] done with a disclosed limitation, [ ] pending.

## Data
- [x] Folder tree as specified: `data/FordA`, `data/Wafer`, `data/CWRU/raw`,
      `outputs/{FordA,CWRU,Wafer,cross_dataset}`.
- [x] Wafer `.tsv` produced from the archive `.txt` and cross-checked against `.ts`
      (identical signals and labels). Measured counts: 1,000 train (903/97),
      6,164 test (5,499/665).
- [x] CWRU: 40 `.mat` files, SHA-256 recorded and re-verified in
      `data/CWRU/README_cwru.txt` (0 mismatches).
- [x] **98.mat and 99.mat contain the identical DE signal** (same SHA-256); 99 is
      dropped. Normal train/val/test = 97/98/100, the only leakage-free assignment.
- [x] Split audit printed: no recording id in two CWRU splits, asserted in
      `ig_data.load_cwru`.

## Protocol
- [x] FordA and Wafer use the official UCR split; validation = stratified 20% of train,
      seed 42.
- [x] CWRU: recordings split before windowing; leave-one-fault-size-out, three rotations;
      no faulty bearing shared between train and test.
- [x] Same tuning budget logged per model per dataset (`run_dataset.DATASETS`).
- [x] FordA parity check re-run after the multi-class generalisation: identical
      probabilities, identical parameters, identical 3-epoch trajectory.
- [x] Leaky CWRU split run once, labelled LEAKY, never used for selection.
- [~] CWRU validation shares bearing identity with training, so every configuration
      reached validation macro-F1 = 1.000 and the selection is arbitrary among ties.
      Stated in the paper and in `DEVIATIONS.md` §13.

## Results
- [x] FordA: final table, bootstrap CIs, paired bootstrap, McNemar, calibration,
      ablation, 5-fold CV, error analysis.
- [x] Wafer: final table, CIs, McNemar, calibration, 5-fold CV, confusion/ROC/cost
      figures, error analysis.
- [ ] CWRU: three rotations + mean, per-class recall, faults-only macro-F1, CIs,
      calibration, leave-one-load-out CV, confusion matrices.
- [ ] Cross-dataset table, average ranks (descriptive), figure, one-paragraph reading.
- [ ] Leaky-vs-recording-level comparison table.

## Paper
- [x] Title covers three datasets.
- [x] Dataset selection criteria C1–C5 and the dataset table.
- [x] Per-dataset protocol table and the CWRU protocol description.
- [x] Wafer results subsection.
- [ ] CWRU results subsection.
- [ ] Cross-dataset subsection and RQ4 answer.
- [ ] Abstract and conclusions updated with the three-dataset numbers.
- [x] References verified by opening the records (Rosa 2024, Vieira 2026,
      Hendriks 2022, Smith & Randall 2015, Olszewski 2001). Knap 2026 not verified,
      not cited.
- [x] No Friedman/Nemenyi claim: three datasets are too few.

## Honesty
- [x] Wafer saturation stated (accuracy > 0.98 for every model).
- [x] CWRU healthy-bearing leakage stated.
- [x] CWRU capacity adaptation (32 filters / 16 channels) and budgets stated.
- [x] Leaky split labelled in every table and figure it appears in.
- [x] No invented numbers: every value comes from `outputs/**/final_table.csv`,
      `calibration.csv`, `cv5_summary.csv` or `mcnemar.csv`.
