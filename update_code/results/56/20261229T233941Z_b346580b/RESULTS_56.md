# RESULTS_56: final statistical and reproducibility audit (Paper 1)

Generated 2026-12-29T23:39:41+00:00 from results root `/content/drive/MyDrive/PhD_IDS_research/paper1_drift_localization/results`; 56 code commit 59400c66c420b578036e3210fdf670272969b1ab.

## Checks

969 of 985 checks passed.

| decision | checks |
|---|---|
| PASS | 969 |
| REPORT | 0 |
| CORRECT | 13 |
| UNAVAILABLE | 2 |
| BLOCK | 1 |

## Blocking findings (affected conclusions withheld until resolved)

- [A] notebook source 51_natural_drift.ipynb: executed code cells equal the committed notebook: expected 11, observed 11 cells, differing cells [3]

## Unavailable evidence (not certified)

- [G] FSL-Net training-data documentation table present
- [H] claims register present

## Expected-count reconciliation (56_expected_counts.csv)

| Source | File or record group | Expected | Observed in audit run | Status |
|---|---|---|---|---|
| 29-34 | 34_ledger.csv | 292 | 292 | PASS |
| 51 | 51_tests.csv | 72 | 72 | PASS |
| 51 | 51_leave_one_dataset_out.csv | 45 | 45 | PASS |
| 52 | 52_tests.csv | 68 | 68 | PASS |
| 52 | 52_leave_one_dataset_out.csv | 64 | 64 | PASS |
| 53 | 53_tests.csv | 84 | 84 | PASS |
| 53 | 53_leave_one_dataset_out.csv | 80 | 80 | PASS |
| 54 | 54_tests.csv | 24 | 24 | PASS |
| 54 | 54_lofo.csv | 72 | 72 | PASS |
| 51 | 51_raw.csv | 9120 | 9120 | PASS |
| 52 | 52_raw.csv | 3584 | 3584 | PASS |
| 52 | 52_agreement.csv | 5120 | 5120 | PASS |
| 53 | 53_raw.csv | 3072 | 3072 | PASS |
| 54 | 54_raw.csv | 5400 | 5400 | PASS |
| 54 | 54_stability.csv | 738 | 738 | PASS |
| 54 | 54_winner_reversals.csv | 72 | 72 | PASS |
| 54 | 54_tier1_checks.csv | 288 | 288 | PASS |
| 55 | 55_cells.csv | 384 | 384 | PASS |
| 55 | 55_raw.csv | 5376 | 5376 | PASS |
| 55 | 55_vs_reference.csv | 18432 | 18432 | PASS |
| 55 | 55_agreement.csv | 5760 | 5760 | PASS |
| 55 | 55_stability.csv | 2304 | 2304 | PASS |
| 55 | 55_manipulation_log.csv | 1664 | 1664 | PASS |
| 55 | 55_tests.csv | 22 | 22 | PASS |
| 55 | 55_cell_level_tests.csv | 4 | 4 | PASS |
| 55 | 55_negative_control.csv | 14 | 14 | PASS |
| 55 | 55_leave_one_dataset_out.csv | 64 | 64 | PASS |
| 54 | scores/*.npz | 36 | 36 | PASS |
| 54 | row_ids/*.npz | 18 | 18 | PASS |
| 55 | scores/*.npz | 384 | 384 | PASS |
| 55 | pools/*.npz | 16 | 16 | PASS |
| 55 | done/*.json | 384 | 384 | PASS |
| 54 | gate records | 900 | 900 | PASS |
| 54 | gate values | 1800 | 1800 | PASS |
| 54 | Tier 1 convergence overlap records | 231 | 231 | PASS |
| 54 | Tier 1 KS-vs-R_W records | 90 | 90 | PASS |

| category | failed | action |
|---|---|---|
| changed input files | 1 | compare with the committed copies; investigate |
| direction count | 10 | use exact counts in every table and text |
| manuscript | 2 | correct the manuscript |
| numerical difference | 1 | locate the cause; correct the reported value; report |
| unavailable evidence | 2 | obtain the file or state the limitation |

## Statistical ledger

| source | rows | equal to the original | differ |
|---|---|---|---|
| 34 ledger (29) | 40 | 40 | 0 |
| 34 ledger (32A) | 48 | 48 | 0 |
| 34 ledger (30) | 24 | 24 | 0 |
| 34 ledger (31) | 60 | 60 | 0 |
| 34 ledger (31B) | 60 | 60 | 0 |
| 34 ledger (32B) | 16 | 16 | 0 |
| 34 ledger (33) | 44 | 43 | 1 |
| 51 | 72 | 72 | 0 |
| 51 LODO | 45 | 45 | 0 |
| 52 | 68 | 68 | 0 |
| 52 LODO | 64 | 64 | 0 |
| 53 | 84 | 84 | 0 |
| 53 LODO | 80 | 80 | 0 |
| 54 (path 1) | 24 | 24 | 0 |
| 54 LOFO (path 1) | 72 | 72 | 0 |
| 54 (path 2) | 24 | 24 | 0 |
| 54 LOFO (path 2) | 72 | 72 | 0 |
| 55 (path 1) | 22 | 22 | 0 |
| 55 LODO (path 1) | 64 | 64 | 0 |
| 55 cell level (path 1) | 4 | 4 | 0 |
| 55 (path 2) | 22 | 22 | 0 |
| 55 LODO (path 2) | 64 | 64 | 0 |
| 55 cell level (path 2) | 4 | 4 | 0 |

Test rows (path 1, excluding leave-one-out reruns and cell-level descriptives): 562; leave-one-out reruns: 325.

## Corrections (CORRECT), kept apart from verdict changes

### direction count (10)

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

### manuscript (2)

- [C] [page 14] 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger (34 flagged 9): expected 9, observed 7
- [C] [page 14] 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests: expected 0, observed 4

### numerical difference (1)

- [C] ledger row 33 P2 [nl_group_precision | dataset (pre-registered)] equals the original (34 ledger (33)): expected original values, observed differs: ci_hi

## Verdict changes (recomputed verdict differs from the original)

- none

## Confidence-set shapes and the zero rule (manuscript page 14), from the corrected ledger

| decision | check | expected | observed | detail |
|---|---|---|---|---|
| CORRECT | 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger (34 flagged 9) | 9 | 7 | shapes: (32A) A8 precision [dataset x condition (pre-registered sensitivity)] point+interval; (30) C3 group_precision [family (sensitivity)] point+interval; (31) C3-xgb group_precision [family (pre-registered)] point+interval; (31B) C3 precision [family x prevalence (sensitivity)] interval+point; (31B) C1 group_precision [family x prevalence (sensitivity)] interval+interval; (31B) C3-mlp group_precision [family x prevalence (sensitivity)] interval+interval; (33) S3 precision [dataset (pre-regist |
| PASS | 34 ledger: every change of contiguity is reproduced by 34's rounding of differences to 1e-10 | all | 2 of 2 | (31B) C5 precision [family (pre-registered)]: original shape reproduced with differences rounded to 1e-10 as in 34 (interval+interval); exact arithmetic gives interval; (33) P2 nl_group_precision [dataset (pre-registered)]: original shape reproduced with differences rounded to 1e-10 as in 34 (interval+point); exact arithmetic gives interval |
| PASS | 34 ledger: empty accepted sets (two cell-level tests of 29 expected) | 2 | 2 | (29) H6 precision [cell (pre-registered)]; (29) H6 group_precision [cell (pre-registered)] |
| CORRECT | 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests | 0 | 4 | p < 0.05 but an interval end is exactly zero (zero rejected, shifts next to it accepted): (32A) A7 precision [cell (pre-registered)] p=0.025238 [0, 0.116667]; (31B) C4 group_precision [family (pre-registered)] p=0.042969 [0, 0.34]; (31B) C1-xgb group_precision [family x prevalence (sensitivity)] p=0.038788 [0, 0.25]; (32B) B1 precision [post batch (pre-registered)] p=0.046875 [0, 0.24] |
| PASS | 34 ledger: rows with an interval end exactly at zero | reported | 10 | (32A) A6 precision [cell (pre-registered)] p<.05=False; (32A) A7 precision [cell (pre-registered)] p<.05=True; (32A) A3 precision [dataset x condition (pre-registered sensitivity)] p<.05=False; (32A) A6 group_precision [cell (pre-registered)] p<.05=False; (32A) A7 group_precision [cell (pre-registered)] p<.05=False; (31) C1-xgb group_precision [family x prevalence (sensitivity)] p<.05=False; (31B) C4 group_precision [family (pre-registered)] p<.05=True; (31B) C1-xgb group_precision [family x pre |
| PASS | 52/53: dataset-level tests counted on page 14 | 76 | 76 |  |
| PASS | 52/53 dataset level: no non-contiguous accepted set | 0 | 0 |  |
| PASS | 52/53 dataset level: p < 0.05 with an interval end exactly at zero only in A3, T4 and U3 under strict precision | A3, T4, U3 (precision) | A3 precision, T4 precision, U3 precision |  |
| PASS | 52/53 dataset level: otherwise the interval excludes zero exactly when p < 0.05 | 0 | 0 |  |

Per-test shapes: 56_ci_shape.csv.

## Real drift (56D)

- 31B gap (strict, family level): quoted 0.294, recomputed 0.29388888888888887 (pass)
- 31B reversals strict: quoted 7, recomputed 7 (pass)
- 31B reversals group: quoted 3, recomputed 3 (pass)
- 51 gap (strict, dataset level): quoted 0.356, recomputed 0.35646604938271603 (pass)
- 51 reversals strict: quoted 12, recomputed 12 (pass)
- 51 reversals group: quoted 9, recomputed 9 (pass)
- 54 cross-model SHAP gap A1 (strict): quoted 0.076, recomputed 0.07555555555555556 (pass)
- 54 permutation gap A2 (strict): quoted 0.163, recomputed 0.16333333333333333 (pass)
- 54 A1 Holm p (strict): quoted 0.629, recomputed 0.62890625 (pass)
- 54 A2 Holm p (strict): quoted 0.0078, recomputed 0.0078125 (pass)
- 54 A2 Holm p (group): quoted 0.0625, recomputed 0.0625 (pass)
- 54 E1 same minus cross (strict): quoted 0.218, recomputed 0.21833333333333332 (pass)
- 54 E1 Holm p (strict): quoted 0.0234, recomputed 0.0234375 (pass)
- 54 E6 cross minus PI (strict): quoted -0.088, recomputed -0.08777777777777777 (pass)
- 54 E6 Holm p (strict): quoted 0.363, recomputed 0.36328125 (pass)
- 54 split-half overlap R_PI_rf: quoted 0.189, recomputed 0.1888888888888889 (pass)
- 54 split-half overlap R_PI_xgb: quoted 0.289, recomputed 0.2888888888888889 (pass)
- 54 PI (other model) reversals strict: quoted 4, recomputed 4 (pass)
- 54 A2 settings passing the joint stability threshold: quoted 0, recomputed 0 (pass)

## Expected counts

- 34: expected 292 test rows, recomputed 292; leave-one-out expected -
- 51: expected 72 test rows, recomputed 72; leave-one-out expected 45
- 52: expected 68 test rows, recomputed 68; leave-one-out expected 64
- 53: expected 84 test rows, recomputed 84; leave-one-out expected 80
- 54: expected 24 test rows, recomputed 24; leave-one-out expected 72
- 55: expected 26 test rows, recomputed 26; leave-one-out expected 64
