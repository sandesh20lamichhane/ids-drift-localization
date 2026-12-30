# Notebook 56: deviations and findings

Run: 2026-12-29T23:39:41+00:00; code commit 59400c66c420b578036e3210fdf670272969b1ab

## Deviations from the implementation plan

- none

## Code changes after commit f1651e6 (before 55's results were read)

- Safeguard 1: 55 counts as complete only when, besides the 384 markers with the expected keys and a score archive for each, every final export and 55_run_meta.json are present and belong to the same finished run (metadata after the last marker, primary rows of 55_tests.csv equal to the metadata, file times in order); otherwise every 55 section is skipped and the decision is UNAVAILABLE (pending export), never a failed prediction. The Colab cell also requires the files under results/55 to be unchanged over one minute.
- Safeguard 2: membership of the |Spearman| >= 0.5 / 0.3 affected sets is decided from the stored float32 copy only where float32 rounding cannot change it (a stored value equal to float32(threshold) is undecided); undecided rows are recomputed at float64 from the reserve rows in the value replay, or marked UNAVAILABLE for those rows only. Thresholds unchanged.
- Safeguard 3: every reported p value is exact at any number of nonzero units (integer counts by Kronecker substitution; before: float recursion above 60). The interval search may use the float recursion above 60, but every float decision next to a switch between accepted and rejected shifts, or within 1e-6 of alpha, is rechecked with integer counts, and any disagreement reruns the whole search exactly.
- Interval shapes: the shape of every accepted set is recorded (56_ci_shape.csv), and the number of non-contiguous sets, empty sets and the zero rule are regenerated from the corrected ledger (page 14 of the draft).
- Every ledger row that differs from its original now gets its own decision (before: listed, not decided); the ten known direction-file tie errors of 52/53 are decided CORRECT (before: PASS as "differs as logged").
- Counts print as integers in RESULTS_56.md.

## Notes

- 54 versions: python 3.13.18, numpy 2.4.6, scipy 1.16.3, pandas 2.2.3, scikit-learn 1.6.1, xgboost 3.4.1, shap 0.54.1, joblib 1.6.0, threadpoolctl 3.8.0, torch 2.14.1+cpu, fslnet 0.0.0, imported {"joblib": "1.6.0", "numpy": "2.4.6", "pandas": "2.2.3", "scikit-learn": "1.6.1", "scipy": "1.16.3", "shap": "0.54.1", "threadpoolctl": "3.8.0", "torch": "2.14.1+cpu", "xgboost": "3.4.1"}
- 55 versions: python 3.13.18, numpy 2.4.6, scipy 1.16.3, pandas 2.2.3, scikit-learn 1.6.1, xgboost 3.4.1, shap 0.54.1, joblib 1.6.0, threadpoolctl 3.8.0, torch 2.14.1+cpu, fslnet 0.0.0, imported {"joblib": "1.6.0", "numpy": "2.4.6", "pandas": "2.2.3", "scikit-learn": "1.6.1", "scipy": "1.16.3", "shap": "0.54.1", "threadpoolctl": "3.8.0", "torch": "2.14.1+cpu", "xgboost": "3.4.1"}
- exact-test re-checks of the interval search: float_decisions 8119, rechecked_exactly 433, full_exact_reruns 0
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.04e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells
- 55 value-level replay: largest |KS difference| 1.11e-16 over all features, parts and cells

## Failed checks, by category and action

### changed input files (1): compare with the committed copies; investigate
- [A] notebook source 51_natural_drift.ipynb: executed code cells equal the committed notebook: expected 11, observed 11 cells, differing cells [3] 

### direction count (10): use exact counts in every table and text
- [C] 52 B3: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 0/1/15 (+/tie/-): expected (0, 15), observed (0, 16) 
- [C] 52 B4: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 (+/tie/-): expected (10, 5), observed (10, 6) 
- [C] 52 B5: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 (+/tie/-): expected (10, 5), observed (10, 6) 
- [C] 52 B8: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 (+/tie/-): expected (10, 5), observed (10, 6) 
- [C] 53 T2: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 15/1/0 (+/tie/-): expected (15, 0), observed (16, 0) 
- [C] 53 U1: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 6/2/8 (+/tie/-): expected (6, 8), observed (7, 8) 
- [C] 53 U2: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/2/4 (+/tie/-): expected (10, 4), observed (10, 5) 
- [C] 53 U3: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 12/1/3 (+/tie/-): expected (12, 3), observed (12, 4) 
- [C] 53 U7: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 9/1/6 (+/tie/-): expected (9, 6), observed (9, 7) 
- [C] 53 U9: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 11/2/3 (+/tie/-): expected (11, 3), observed (12, 4) 

### manuscript (2): correct the manuscript
- [C] [page 14] 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger (34 flagged 9): expected 9, observed 7 shapes: (32A) A8 precision [dataset x condition (pre-registered sensitivity)] point+interval; (30) C3 group_precision [family (sensitivity)] point+interval; (31) C3-xgb group_precision [family (pre-registered)] point+interval; (31B) C3 precision [family x prevalence (sensitivity)] interval+point; (31B) C1 group_precision [family x prevalence (sensitivity)] interval+interval; (31B) C3-mlp group_precision [family x prevalence (sensitivity)] interval+interval; (33) S3 precision [dataset (pre-regist
- [C] [page 14] 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests: expected 0, observed 4 p < 0.05 but an interval end is exactly zero (zero rejected, shifts next to it accepted): (32A) A7 precision [cell (pre-registered)] p=0.025238 [0, 0.116667]; (31B) C4 group_precision [family (pre-registered)] p=0.042969 [0, 0.34]; (31B) C1-xgb group_precision [family x prevalence (sensitivity)] p=0.038788 [0, 0.25]; (32B) B1 precision [post batch (pre-registered)] p=0.046875 [0, 0.24]

### numerical difference (1): locate the cause; correct the reported value; report
- [C] ledger row 33 P2 [nl_group_precision | dataset (pre-registered)] equals the original (34 ledger (33)): expected original values, observed differs: ci_hi verdict holds -> holds

### unavailable evidence (2): obtain the file or state the limitation
- [G] FSL-Net training-data documentation table present: expected audit56_fslnet_training.csv, observed missing 
- [H] claims register present: expected register file, observed missing the register is written after 51, 54 and 55 are in the manuscript

## Ledger rows that differ from the original

- 34 ledger (33) P2 [nl_group_precision | dataset (pre-registered)]: differs: ci_hi (numerical difference)
