# Notebook 56: implementation plan (29 Dec 2026, committed before notebook 55's results were read)

Final statistical and reproducibility audit for Paper 1. It implements Sandesh's `PLAN_56.md` and
`56_expected_counts.csv` (received 29 Dec, 14:30 UTC), the 13:59 UTC notebook-56 message, the 14:28 UTC wording rules
for notebook 54, and the audit clauses of the frozen plans (PREREG_54 section 7, PREREG_55 section 8). Where this
plan and `PLAN_56.md` differ, `PLAN_56.md` wins; section 8 lists every difference and every conflict found.
Sandesh's plan files are kept privately; their SHA-256 values fix the version this implementation follows:
`PLAN_56.md` e1c31b5580eef4781f431d838b65166eeaf495bc7f00eb1a0953bf25cb5e0be7, `56_expected_counts.csv` 9cf800dc2d40009e0dc4e61fb97bb2bd73ecf7d86431872d90ebd308db30b6f2.

## 0. Status of the inputs (29 Dec, 15:00 UTC)

| Notebook | State | What 56 uses |
|---|---|---|
| 29-33, 31B, 32B | closed; 34 ledger (292 rows) | raw files and original test tables, 34 ledger |
| 51, 52, 53 | closed | raw, tests, leave-one-dataset-out, direction files, agreement (52), run metadata |
| 54 | complete; gate passed (Tier 1 288/288, Tier 2 900 records and 1,800 values, no mismatch) | raw, tests, LOFO, stability, reversals, reproduction report, versions, 36 score files, 18 row-index files |
| 55 | **running, results unopened** (about 129 of 384 cells at 14:45 UTC; completion counted from file names only) | tested only on the synthetic dry-run output, which has the same file formats |

Notebook 54's wording follows Sandesh's 14:28 UTC rules: A1 and A2 are pre-registered primary follow-up tests; E1-E6
are exploratory; E6 is inconclusive; 54 reuses 31B's datasets and windows, so it is additional controlled evidence,
not an independent replication; A2 always appears with its limits (4 of 9 winners reversed, grouped Holm p 0.0625,
0 of 18 settings pass the joint stability threshold); no claim that A2's gap exceeds A1's.

## 1. Rules

1. Read-only. Inputs are never edited. Outputs go to `results/56/<run-id>/`; the code refuses an output folder inside
   `results/54` or `results/55`, and the 55 pool code runs in a private namespace whose only file output goes to a
   scratch folder.
2. No change to any hypothesis, threshold, unit, model, condition or Holm family. No model is fitted. No new ranking
   or hypothesis test is added. A single Holm correction is never applied across the combined ledger.
3. Every recomputed number sits next to the original, with the difference and tolerance (exact for counts, hits,
   indices and verdicts; 1e-12 for means of exact fractions; the saved float precision for stored statistics).
4. Signs, ties and thresholds are decided on integer hits or exact fractions, never on floats; positive + negative =
   nonzero and positive + tie + negative = units is asserted for every test.
5. The statistics engine (`audit56_lib.py`) is new and imports none of `dmkd_lib`, `dmkd_lib_ext` or notebook 34.
6. Decisions follow PLAN_56 section 4: PASS, REPORT, CORRECT, UNAVAILABLE, BLOCK (section 4 below).
7. Resume: a run folder holds a state file with the SHA-256 of the audit code and of the input manifest. A run is
   resumed only if both are unchanged; otherwise it stops and a new run-id starts. Partial check tables are saved after
   every step (the core sections, then one step per dataset of the 55 value replay).
8. Blinding: code, tests and this plan (with the hashes of PLAN_56) are committed before anyone reads notebook 55's results. Afterwards the
   code changes only to fix a bug, logged with date, reason and effect in `56_deviations.md`. Sections that do not
   depend on 55 (the FSL-Net table, the claims register) are added after the commit and are not code changes.

## 2. Code layout

- `update_code/audit56_lib.py`: exact signed-rank distribution over doubled mid-ranks (exact integers up to 60
  nonzero units), Hodges-Lehmann, exact-inversion interval with contiguity flag, Holm and family-aware Holm floors,
  stable ranking, top-k, hits, group hits, exact-fraction helpers.
- `update_code/audit56.py`: sections 56A-56I, the driver `main()` and a command line.
- `update_code/test_audit56.py`: engine tests, PLAN_56 section 5 fixtures, the resume guard, fault injection on the
  dry-run outputs, and a value-level fault (donors crossing halves).
- `update_code/56_final_audit.ipynb`: Colab CPU notebook. It clones the repository at the pinned audit commit, stops
  unless 55 has all 384 completion markers, runs the engine tests, then the audit, and resumes an unfinished run.

## 3. Sections (PLAN_56 letters in brackets)

**56A Integrity [A, B].** Every count of `56_expected_counts.csv` from parsed records (not newline characters),
SHA-256 manifest of every input, recheck of every hash at the end, committed copies (29-34) against the Drive copies,
executed code cells of 51-55 against the committed notebooks (outputs and metadata ignored), run metadata naming
2bec45d (51-53), f715371 and ed6ed8d and fa40695 (54), f715371 and fa40695 (55), resume history of 54 and 55 (same
package versions in every session). Key grids, duplicates, invalid precision values, seed formulas (52, 53, 55),
51's event-specific K (one K per event), completion markers against rows of every 55 table, strict <= Spearman-group
<= NL-group precision in every row of 33, 52 and 53 (fixed ranking, so grouping cannot remove a credited hit),
compute time counted once per model and cell (52, 53). Leakage: 31B and 54 role, oracle, holdout and window row
indices disjoint (row identifiers); 55 parts disjoint by row and by feature vector.

**56B Two paths for 54 and 55 [C].** Path 1: saved tables to unit differences to tests. Path 2: saved score vectors to
56's own stable ranking (equal scores keep the original column order) to top 10 to hits, group hits, stability and
agreement to the same tests. Path 2 never borrows a stored top-10 list; it only compares with them. Every mismatch is
listed in `56_score_differences.csv`.

**56C Statistical ledger [F].** 566 test rows (292 + 72 + 68 + 84 + 24 + 22 + 4) and 325 leave-one-out reruns
(45 + 64 + 80 + 72 + 64), each recomputed from raw values: units, nonzero units, exact +/0/- counts, mean, HL,
interval and contiguity, exact p, Holm within the registered family, raw floor, first-step Holm bound and the
test-specific Holm floor, dz, verdict. Key: experiment, test, scoring, unit, pairing, variant, omitted unit. Each
row carries three labels: standing (historical 29-34, superseded 30 and 31, new 51-55), role (primary, pre-registered
primary follow-up test for 54 A1/A2, exploratory, sensitivity, descriptive cell-level, leave-one-out) and scoring
(primary or secondary rule of that pre-registration). Post hoc analyses and the concept control are kept apart in
`56_sensitivity.csv` and `56_controls.csv`. The original 29-33 test tables are checked against the recomputed means.
The direction files of 51-53 are recomputed from unrounded differences (the ten known errors in 52 and 53 included).

**56D Real drift [D].** 31B gap +0.294, reversals 7/9 strict and 3/9 group; Gas non-replication; 51 gap +0.356,
reversals 12/15 and 9/15 with the three margins below 0.011; 54 A1, A2, E1, E6 and every value of Sandesh's 14:28
rules; 54 reversals and margins from exact hit sums; dependence reporting; stability filter with the same retained
settings for both model pairings (1 setting for A1, 0 for A2 and E6); absolute KS precision under every reference next
to the gaps.

**56E Notebook 55 [E].** Structural checks in all 384 cells: plant seed, localizer seed, S replayed and plantable,
same S in 55_cells.csv and the score file, part rows replayed, six parts disjoint, part rows mapped through
main_pool_positions never reaching a reserve row, half positions replayed, hit rows and dependency cycles replayed (no
fixed point, donors are the hit rows, fewer than two hits leave a part unchanged), concept cells untouched, KS localizer
equal to the saved evaluation KS vector, random localizer replayed, column order and groups equal to the pool file.
Value-level replay (when the data are reachable): pools rebuilt with 55's committed pool code, fingerprints, reserve
and main positions, pool log, excluded columns with modal counts and 90% flags, plantable set by exact integers with
the 90% boundary inclusive; every intervention re-applied by 56's own code; non-S features unchanged; every S marginal
unchanged under dependency drift; every saved pre/post KS value; R_W on the full reference parts and on both half
samples (dependency cycle re-applied inside each half, so a donor crossing halves is detected); changed-row and
collision counts. Then P1-P4, X1-X8, robustness variants, leave-one-dataset-out and cell-level tests (both paths);
reliability tables (three versions), opportunity counts, wrong-winner rates, per-condition means; the concept control
with the registered rule and its flags carried into every table that shows a flagged reference.

**56F Robustness [F]**, **56G FSL-Net [G]** (documentation table from the published Table 2 and Appendix B and the
installed code, plus every FSL-Net conclusion next to the conditional-KS and permutation alternatives), **56H claims
[G]** (register kept outside the public repository), **56I package [3]**: as in PLAN_56.

## 4. Decision statuses

PASS: the check agrees. CORRECT: a rounding, labeling or tie-count issue with a known cause (old and new value
logged; affected tables regenerated). UNAVAILABLE: evidence missing (not certified; named in RESULTS_56.md).
BLOCK: score mismatch, leakage, wrong denominator, changed verdict, missing or duplicated rows, changed input or
any other unresolved failure (the affected conclusion is withheld). REPORT: a valid inconclusive, fragile or
unstable result that stays in the paper with its qualification. Every check row carries its decision and action.

## 5. Tests run before the commit (all pass)

Engine: exact p against full enumeration (400 random cases with ties and zeros), float recursion against exact
counts, SciPy's exact mode, intervals against a 1/400 grid, Holm and floors against direct search, ranking and
fractions. PLAN_56 section 5 fixtures: exact tie, equal absolute ranks, all-zero sample (10 units: interval [0, 0];
5 units: unbounded, because no shift can reach p < 0.05), a reference that always ties (coverage 0, reportable),
resume refused after a changed input hash or changed code. Fault injection on the dry-run outputs, each caught:
dropped row, duplicated row, changed hit count, swapped top-10 feature, S outside the plantable set, overlapping
parts, fixed point in a cycle, cycle not the registered draw, float residue, changed 54 group hit, 31B window sharing
a row with oracle training, missing key, extra key, completion marker without rows, a cell written twice, reordered
feature columns, planted-set mismatch, changed input file; reordered CSV columns raise no false alarm; an empty
stability filter is reported without an error. Value level: donors crossing halves are caught and nothing else fails.
Regression: 291 of 292 rows of the 34 ledger, all of 51 (72 + 45), 52 (68 + 64), 53 (84 + 80) and 54 (24 + 72) equal
the originals; 55 path 1 and path 2 equal the dry-run notebook in every test, LODO row, table and control.

## 6. Runtime

A complete synthetic run, including the value replay of all 16 pools (reduced pool size), takes under 3 minutes here.
In Colab the full-size pools take longer to load and group; an estimate of 30-90 minutes on CPU, measured in the run.

## 7. Limits stated in the report

31B and 54 leakage is checked on row identifiers. Identical feature vectors across their roles are excluded by 31B's
deduplication before roles are drawn (and 54 Tier 1 rebuilt those pools); 56 does not rebuild 31B's pools again.
31B saved no R_W draws (checked indirectly through 54 Tier 1). Real 54 score vectors are checked for the first time
in the Colab run (the files could not be copied here in bulk; path 2 was tested on dry-run files from the same
code). Family-level tests in 54 assume independent signs across families of one dataset. Ledger rows are result
rows, not independent hypotheses.

## 8. Reconciliation with PLAN_56.md

**Expected counts.** Every count for 29-54 in `56_expected_counts.csv` equals the saved files (parsed records):
34 ledger 292; 51 tests 72, LODO 45, raw 9,120; 52 tests 68, LODO 64, raw 3,584, agreement 5,120; 53 tests 84,
LODO 80, raw 3,072; 54 tests 24, LOFO 72, raw 5,400, stability 738, reversals 72, Tier 1 checks 288, gate 900
records and 1,800 values. The 55 counts equal what 55's committed code writes (checked on the dry run): cells 384,
raw 5,376, vs_reference 18,432, agreement 5,760, stability 2,304, manipulation log 1,664, tests 22, cell-level 4,
negative control 14, LODO 64, scores 384, pools 16, markers 384. Nothing conflicts.

**Tier 1 of 54.** The 288 checks are not 231 + 90 + 18: 31B saved 231 convergence overlaps in 18 settings, and each
of the 18 setting-level checks covers all overlaps of its setting; 90 checks are the KS-versus-R_W records; the rest
are roles, oracle rows, windows, sizes, pools and families. The audit checks this breakdown.

**Differences from the frozen plans or saved files found so far (none changes a verdict):**
1. 33 P2 (NL-group, dataset level): the interval's upper end is 3/32 = 0.0938 and the interval is contiguous;
   33 and 34 report 0.0958 as the hull of a non-contiguous set. Cause: rounding of unit values to 1e-10 broke an exact
   tie at |1/120|; confirmed by brute-force enumeration. p (0.040), Holm and the verdict are unchanged. Decision:
   CORRECT; the printed interval is corrected when the manuscript is updated.
2. The ten tie misclassifications in the direction files of 52 (B3, B4, B5, B8) and 53 (T2, U1, U2, U3, U7, U9):
   CORRECT; exact counts from the test rows.
3. Wording: v1 of this plan called 54 "confirmatory"; replaced by "pre-registered primary follow-up tests" (rule 3
   of Sandesh's 14:28 message).
4. (Found after the commit, section 9.) 31B C5 (strict precision, family level): 34 flagged its accepted set as
   non-contiguous; in exact arithmetic it is one interval, [-7/300, 3/50], the same ends 34 printed. Cause: the same
   1e-10 rounding as item 1 (the audit reproduces 34's shape from the rounded differences). With item 1, the number
   of non-contiguous sets among the 292 tests is 7, not 9: four have an isolated accepted point (32A A8, 30 C3,
   31 C3-xgb, 31B C3) and three consist of two separate intervals (31B C1, 31B C3-mlp, 33 S3). CORRECT.
5. (Found after the commit.) In 4 of the 292 tests p < 0.05 but the interval's lower end is exactly zero (zero is a
   Walsh average and is rejected; every shift just above it is accepted): 32A A7 (strict, cell level), 31B C4
   (group, family level), 31B C1-xgb (group, family x prevalence) and 32B B1 (strict, post batch). 34 printed the
   same ends; none is significant after Holm, so no verdict changes. Any statement that the interval excludes zero
   exactly when p < 0.05 in all 292 tests needs these four exceptions, as for A3, T4 and U3 of 52/53. CORRECT.

**PLAN_56 items carried out differently or later:**
- Caching "by archive checksum" is implemented as resumable steps keyed by the code and manifest hashes (the core
  sections take about 2 minutes, so finer caching adds risk without saving time).
- Identical feature vectors versus reused row IDs: done at value level for 55; for 31B and 54 row identifiers only
  (section 7).
- 56G FSL-Net table and 56H claims register: written after the commit (they do not depend on 55); the register stays
  outside the public repository and is rerun on the final manuscript.
- Licensing and private-data review of the release package: a manual step before release, not part of the code.

## 9. Changes after commit f1651e6 (Sandesh's review, 29 Dec 15:07 UTC; still before 55's results were read)

Sandesh approved the plan with three safeguards. All three are implemented and tested; the tests and their output
are in `update_code/56_test_report.md`. The run writes the same list to `56_deviations.md`.

1. **Completion of 55 (safeguard 1).** The 384th marker is written before 55's final analyses, so markers alone
   prove nothing. `completion_55` also requires a score archive for every key, every final export (tests, LODO,
   opportunity counts, per-condition and cell-level tables, dataset values, negative control, reliability tables,
   levels, agreement, wrong-winner rates) and, last, `55_run_meta.json`; the metadata must be readable, record 384
   cells and the pre-registration and implementation commits, be generated after the last marker and match
   `55_versions.json`; the primary rows of `55_tests.csv` must equal the metadata; file times must lie between the
   last marker and the metadata. Otherwise every 55 section is skipped and the decision is UNAVAILABLE (pending
   export). The Colab cell also requires every file under `results/55` to be unchanged over one minute. Tested on a
   synthetic folder with 384 markers and each of: a missing export, missing metadata, half-written metadata, a stale
   `55_tests.csv`, a marker newer than the metadata, an export older than the last marker, a marker outside the key
   grid.
2. **Affected sets (safeguard 2).** 55 decided membership at |Spearman| >= 0.5 and >= 0.3 on float64 values and
   stored float32 copies. Float32 rounding is monotone, so only a stored value equal to float32(threshold) can be on
   either side; those features are undecided, never guessed. The value replay recomputes the float64 correlations
   from the reserve rows (and checks that the stored copy equals their float32 rounding) and resolves them; without
   the replay, only the affected comparisons are UNAVAILABLE. Thresholds unchanged. Tested at both thresholds with
   values one float64 step below the threshold, and end to end with a stored 0.5 for a top-10 feature.
3. **Exact statistics above 60 nonzero units (safeguard 3).** Every reported p value now comes from integer counts
   at any n (the generating polynomial held as one Python integer; n = 150 in 0.05 s). The interval search may use
   the float recursion above 60; every float decision next to a switch, or within 1e-6 of alpha, is rechecked with
   integer counts, and a disagreement reruns the search exactly (counts in `56_deviations.md`). Tested against the
   list recursion up to n = 64, at n = 75 and 150, on a sample with 25 zeros (same interval as a fully exact search),
   and with a deliberately wrong float recursion (detected, rerun).
4. **Page 14.** The shape of every accepted set is recorded (`56_ci_shape.csv`) and the counts of non-contiguous and
   empty sets and the zero rule are regenerated from the corrected ledger (section 8, items 4 and 5).
5. **Decisions.** Each ledger row that differs from its original gets its own decision; the ten direction-file tie
   errors are decided CORRECT and listed apart from verdict changes (there are none).

