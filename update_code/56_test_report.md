# Notebook 56: test report

Generated 2026-12-29 15:36 UTC, before notebook 55's results were read (55 was still running). Covers the audit code in this folder (`audit56.py`, `audit56_lib.py`) and its tests (`test_audit56.py`); code SHA-256 `b346580bfe6fdca6` (the value `M.code_hash()` prints in the Colab notebook). The changes since commit f1651e6 answer Sandesh's review of 29 Dec (three safeguards) and are listed in `reports/advisor_notes/PLAN_56_implementation.md`, section 9.

All inputs below are the real saved results of notebooks 29-34 and 51-54 (tables), except notebook 55, which is a dry run of 55's committed code on synthetic data (reduced pool size), and the 54 score vectors and markers, which are only on Drive (checked in the Colab run).

## How to rerun

```
python3 test_audit56.py                                   # engine tests (about 10 s)
python3 test_audit56.py --faults DRY_ROOT                 # fault injection on a dry-run results root
python3 test_audit56.py --replay-fault RESULTS_55 NB55 SHARED CODE "POOL_N = 1500"   # value-level fault
```

## Summary

| test set | result |
|---|---|
| 1. engine tests (12 test functions) | all pass |
| 2. fault injection (28 faults) | all caught |
| 3. value-level fault (donors crossing halves) | caught |
| 4. full synthetic run with value replay (830 checks) | PASS 809, REPORT 0, CORRECT 13, UNAVAILABLE 8, BLOCK 0 |
| 5. run with 384 markers and one export missing (266 checks) | 55 held as PENDING; no 55 section, ledger row or replay ran |

## 1. Engine tests

| test | what it covers |
|---|---|
| test_plan_fixtures | PLAN_56 section 5 engine fixtures: exact tie, equal absolute ranks, all-zero sample, a reference that always ties. |
| test_large_exact | Safeguard 3 (Sandesh's review, 29 Dec): p is exact at every n, and the interval search is re-checked exactly. |
| test_affected_boundary | Safeguard 2 (Sandesh's review, 29 Dec): membership at \|Spearman\| 0.5 / 0.3 from float32 copies. |
| test_ci_shape | Page 14: shape of the accepted set. 31B C5 (precision, family level): exact arithmetic gives one interval; rounding the differences to 1e-10, as analysis 34 did, splits it, which is why 34 counted it as non-contiguous. |
| test_resume_guard | A run folder resumes only with unchanged code and inputs; a changed input hash or changed code stops the run (BLOCK). |
| test_fractions | Saved floats converted to exact fractions (0.1 + 0.2 = 3/10); values that are not short fractions are refused. |
| test_p_enumeration | Exact p against full enumeration of all 2^n sign patterns, 400 random samples with ties and zeros. |
| test_float_recursion | Float recursion against exact integer counts, 60 random samples up to n = 60. |
| test_scipy_exact | Exact p against SciPy exact mode, 100 samples without ties. |
| test_ci_grid | Intervals against a 1/400 grid (40 random samples) and two hand-worked cases with ties and zeros. |
| test_holm | Holm adjustment and Holm floors against direct search. |
| test_ranking | Stable top-k ranking, hits, group hits, refusal of NaN scores. |

Output:

```
ok test_plan_fixtures
ok test_large_exact
ok test_affected_boundary
ok test_ci_shape
ok test_resume_guard
ok test_fractions
ok test_p_enumeration
ok test_float_recursion
ok test_scipy_exact
ok test_ci_grid
ok test_holm
ok test_ranking
all engine tests passed
exit 0
```

## 2. Fault injection (dry-run results root)

Each fault is injected into a copy of the dry-run outputs, the affected sections are rerun, and the fault must be caught (or, for the 55 export faults, held as PENDING; for the float32 boundary, marked undecided). Faults 20-26 test safeguard 1 (each on a folder with all 384 markers) and fault 27 safeguard 2. A further check confirms that while 55 is pending its failed checks are labelled pending export, never errors.

1. caught dropped row
2. caught duplicated row
3. caught changed hit count
4. caught swapped top-10 feature
5. caught planted feature outside the plantable set
6. caught overlapping parts
7. caught cycle with a fixed point
8. caught cycle order not the pre-registered draw
9. caught float residue
10. caught 54 changed group hit
11. caught 31B evaluation window shares a row with oracle training
12. caught missing key (55_vs_reference row dropped)
13. caught extra key (55_vs_reference row with an unknown localizer)
14. caught duplicated checkpoint (a marker for a cell that has no rows)
15. caught duplicated checkpoint rows (one cell written twice)
16. no false alarm reordered CSV columns
17. caught reordered feature columns in a score file
18. caught planted-set mismatch between 55_cells.csv and the score file
19. reported empty stability filter
20. pending final export missing
21. pending run metadata missing (the last file)
22. pending run metadata half written
23. pending stale 55_tests.csv from an older analysis run
24. pending a cell finished after the run metadata was written
25. pending an export older than the last marker (not yet synchronised)
26. pending a marker outside the expected key grid
27. undecided affected-set boundary
28. caught changed input file

Last lines of the output: `all fault-injection tests passed`, `exit 0`

## 3. Value-level fault

```
16 datasets x 12 conditions x 2 replicates = 384 cells
                analysis  n_units    min_p  min_p_holm
    primary, 16 datasets       16 0.000031    0.000122
   leave one dataset out       15 0.000061    0.000244
   only 12 nonzero units       12 0.000488    0.001953
exploratory, Holm over 8       16 0.000031    0.000244
design capacity check passed: primary floor 1.22e-04 < 0.01
functions ready
  caught donor crossing halves
value-level fault test passed
exit 0
```

## 4. Full synthetic run (all sections, value replay of all 16 pools)

| decision | checks |
|---|---|
| PASS | 809 |
| REPORT | 0 |
| CORRECT | 13 |
| UNAVAILABLE | 8 |
| BLOCK | 0 |

Every check that is not PASS:

- UNAVAILABLE (unavailable evidence): expected count: 54 scores/*.npz. Expected 36, observed nan.
- UNAVAILABLE (unavailable evidence): expected count: 54 row_ids/*.npz. Expected 18, observed nan.
- UNAVAILABLE (unavailable evidence): 51: run metadata file present. Expected 51_run_meta.json, observed missing.
- UNAVAILABLE (unavailable evidence): 54: 18 block markers. Expected 18, observed 0.
- UNAVAILABLE (unavailable evidence): 31B row-index folder present. Expected folder, observed missing.
- CORRECT (direction count): 52 B3: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 0/1/15 (+/tie/-). Expected (0, 15), observed (0, 16).
- CORRECT (direction count): 52 B4: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 (+/tie/-). Expected (10, 5), observed (10, 6).
- CORRECT (direction count): 52 B5: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 (+/tie/-). Expected (10, 5), observed (10, 6).
- CORRECT (direction count): 52 B8: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 (+/tie/-). Expected (10, 5), observed (10, 6).
- CORRECT (direction count): 53 T2: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 15/1/0 (+/tie/-). Expected (15, 0), observed (16, 0).
- CORRECT (direction count): 53 U1: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 6/2/8 (+/tie/-). Expected (6, 8), observed (7, 8).
- CORRECT (direction count): 53 U2: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/2/4 (+/tie/-). Expected (10, 4), observed (10, 5).
- CORRECT (direction count): 53 U3: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 12/1/3 (+/tie/-). Expected (12, 3), observed (12, 4).
- CORRECT (direction count): 53 U7: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 9/1/6 (+/tie/-). Expected (9, 6), observed (9, 7).
- CORRECT (direction count): 53 U9: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 11/2/3 (+/tie/-). Expected (11, 3), observed (12, 4).
- CORRECT (manuscript): [page 14] 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger (34 flagged 9). Expected 9, observed 7.
- CORRECT (manuscript): [page 14] 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests. Expected 0, observed 4.
- UNAVAILABLE (unavailable evidence): 54 score folder present. Expected scores/, observed missing.
- UNAVAILABLE (unavailable evidence): FSL-Net training-data documentation table present. Expected audit56_fslnet_training.csv, observed missing.
- UNAVAILABLE (unavailable evidence): claims register present. Expected register file, observed missing.
- CORRECT (numerical difference): ledger row 33 P2 [nl_group_precision | dataset (pre-registered)] equals the original (34 ledger (33)). Expected original values, observed differs: ci_hi.

The UNAVAILABLE items are files that exist only on Drive (54 score vectors and markers, the 51 run metadata, 31B row indices) or are written later (FSL-Net table, claims register).

**Safeguard 3 on the real ledger.** 99 ledger rows have more than 60 nonzero units (42 in the 34 ledger, with up to 150 units; up to 177 units in the other ledgers). Their p values now come from integer counts; the largest difference from the original p is 1.1e-16, every row matches, and no verdict changes. Interval search: float decisions 8119, rechecked exactly 433, full exact reruns 0.

### Corrections (CORRECT), kept apart from verdict changes

#### direction count (10)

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

#### manuscript (2)

- [C] [page 14] 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger (34 flagged 9): expected 9, observed 7
- [C] [page 14] 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests: expected 0, observed 4

#### numerical difference (1)

- [C] ledger row 33 P2 [nl_group_precision | dataset (pre-registered)] equals the original (34 ledger (33)): expected original values, observed differs: ci_hi

### Verdict changes (recomputed verdict differs from the original)

- none

### Confidence-set shapes and the zero rule (manuscript page 14), from the corrected ledger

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

## 5. Pending run (safeguard 1, end to end)

Results root identical to run 4 except that `55_reliability_tables.csv` was removed (384 markers and all other files present). Decisions: PASS 244, CORRECT 13, UNAVAILABLE 9. Ledger rows from 55: 0. RESULTS_56.md opens with:

> **Notebook 55: PENDING.** Its final exports are incomplete or not yet synchronised, so no 55 result is certified or interpreted; rerun after 55 has written every export and its run metadata:
> 
> - 55 completion: every final export and the run metadata (the last file written) present and non-empty: expected all, observed ['55_reliability_tables.csv']

## Not covered here

- Real 55 outputs (55 is still running) and the real 54 score vectors (on Drive): both are first checked in the Colab run.
- The one-minute stability check of `results/55` in the Colab cell (two calls of `snapshot_hashes`).
- Real Drive synchronisation delays: simulated by missing, stale, half-written and out-of-order files.

