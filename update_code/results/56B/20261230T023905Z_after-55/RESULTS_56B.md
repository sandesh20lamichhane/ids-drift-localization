# RESULTS_56B: dated correction to the audit of notebook 56 (Paper 1)

Run 2026-12-30T02:39:33Z; stage: after-55. Corrects run `20261229T233941Z_b346580b`, which is left unchanged.

**37 of 37 checks passed.** Audit code of notebook 56 used unchanged at commit 59400c6; no rule was edited.

## What happened to the 16 findings of notebook 56

| # | Original finding | Original decision | Disposition | Explanation |
|---|---|---|---|---|
| 1 | notebook source 51_natural_drift.ipynb: executed code cells equal the committed notebook | BLOCK | RESOLVED | Wrong file, not wrong code. Notebook 56 compares by file name, and 51_natural_drift.ipynb on Drive is the first run, which stopped at event 11. It equals the notebook committed at that time. The run that finished, 51_natural_drift_resume.ipynb, equals the committed notebook in all 11 code cells. No result changes. |
| 2 | 52 B3: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 0/1/15 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 3 | 52 B4: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 4 | 52 B5: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 5 | 52 B8: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/1/5 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 6 | 53 T2: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 15/1/0 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 7 | 53 U1: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 6/2/8  | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 8 | 53 U2: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 10/2/4 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 9 | 53 U3: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 12/1/3 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 10 | 53 U7: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 9/1/6  | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 11 | 53 U9: direction file counts equal exact signs (NL-group, dataset level); tie error logged on 29 Dec (tie counted as a direction); exact counts 11/2/3 | CORRECT | CORRECTED | The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file. |
| 12 | [page 14] 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger (34 flagged 9) | CORRECT | CORRECTED | The manuscript now says 7 of the 292, in both places. |
| 13 | [page 14] 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests | CORRECT | CORRECTED | The manuscript now says 288 of the 292 and names the four exceptions. |
| 14 | FSL-Net training-data documentation table present | UNAVAILABLE | SUPPLIED, LIMITATION REMAINS | The table is written from the published paper and the released code. FSL-Net's authors do not publish the list of their 1,032 OpenML training datasets, so overlap with at least 14 of the 16 PB16 datasets cannot be excluded. |
| 15 | claims register present | UNAVAILABLE | SUPPLIED FOR STAGE after-55 | The register covers every number in the text, the four inline tables and all 16 table files. It must be rebuilt after notebooks 57 and 58. |
| 16 | ledger row 33 P2 [nl_group_precision \| dataset (pre-registered)] equals the original (34 ledger (33)) | CORRECT | CORRECTED | Upper end 3/32 = 0.09375, confirmed by two implementations. The analysis had rounded differences to 1e-10, which broke an exact tie. p, Holm p and the verdict are unchanged. |

## Checks that did not pass

- none

## Checks by section

| Section | Checks | Passed |
|---|---|---|
| 0 Original run preserved, same code and inputs | 4 | 4 |
| 1 Notebook 51, both files | 10 | 10 |
| 2 Ledger recomputed | 1 | 1 |
| 3 Direction counts | 7 | 7 |
| 4 Confidence intervals | 8 | 8 |
| 5 FSL-Net documentation | 2 | 2 |
| 6 Claims register | 5 | 5 |

## Claims register

567 numbers in the text and 184 in the four inline tables.

| Decision | Numbers in the text |
|---|---|
| supported | 420 |
| design constant | 94 |
| documented, not recomputed | 40 |
| supported (exact tie in rounding) | 5 |
| supported (stated as a bound) | 5 |
| not recomputable from public files | 3 |

## First pass, before any correction

On the manuscript as it stood before this run, 35 of 37 checks passed. The two that did not:

1. **Numbers in the text supported as printed.** Two were not. Both were real errors in the manuscript and are corrected there (next table).
2. **Old interval [0.008, 0.096] only where the correction is explained.** The manuscript was right and this check, written for 56B, was wrong: it counted every "0.096" in the file, including two unrelated values of +0.096. It now looks for the interval itself. It is not a check of notebook 56.

The first-pass results are kept in `56B_first_pass_checks.csv`.

## Correction to the first release of 56B (30 December 2026)

The first release said that 13 of PB16's 16 datasets have a copy on OpenML, and that none was found for the three intrusion-detection datasets. That was wrong. CIC-IDS-2017 is on OpenML (ID 45277), and a second search reports a copy of UNSW-NB15, whose ID was not confirmed here. The count is therefore given as at least 14. The manuscript also compared FSL-Net's lead on the 13 tables with its lead on the three intrusion-detection datasets. That comparison no longer separates tables that are on OpenML from tables that are not, so it was removed. `56B_fslnet_by_source.csv` is kept as a plain split between the intrusion-detection datasets and the others. No test or conclusion used it.

## Errors the register found in the manuscript, now corrected

| Where | Printed | Recomputed | Now |
|---|---|---|---|
| sec_realdrift.tex, paragraph 9 | -0.013 | -0.0125 | -0.012 |
| sec_redundancy.tex, paragraph 3 | 0.92 | 0.9167 | 0.91 |

## What remains open, and why

1. **FSL-Net's training list is not published.** Overlap with at least 14 of PB16's 16 datasets and with nine ND15 tables cannot be excluded. This cannot be fixed from here; the manuscript states it as a limitation.
2. **3 numbers in the text need the private score vectors of notebook 54** (the check without the time-to-live features). They were checked on 29 December 2026 with check_unsw.py and are not recomputed here.
3. **40 numbers are documented but not recomputed**: power and error-rate simulations, implementation settings, and values printed by the original notebooks before the exact tests.
4. **Checks that need private files are taken from the original run**: score vectors (path 2), row indices, and the value replay of notebook 55. Notebook 56 passed all of them; 56B does not repeat them.
5. **5 printed numbers lie exactly between two roundings** (for example 0.1125 printed as 0.113). Both roundings are correct; listed in the register.
6. **The register is for this stage only.** Notebooks 57 and 58 will change the manuscript, so the register must be extended and this notebook run again.
