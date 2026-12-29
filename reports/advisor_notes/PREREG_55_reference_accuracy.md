# Pre-registration: notebook 55, which reference ranking recovers planted drift (follow-up)

**Frozen pre-registration, version 3.2, approved by Sandesh on 29 Dec 2026 (03:39 UTC) and
committed on 29 Dec 2026 together with PREREG_54_independent_references.md in one commit. That commit's hash is the
pre-registration reference for notebooks 54 and 55. Any later change is a logged deviation.**

**Follow-up experiment.** Notebooks 54 and 55 were designed after the original findings
of notebooks 29-34 had been observed, in response to a review of the manuscript. They are
reported as follow-up experiments, not as part of the original design. They add no
dataset, no model architecture and no attribution method.

## 0. What the author knew, and when the design changed

### 0.1 Prior knowledge

- Planted benchmark, notebook 33 (16 datasets, dataset as the unit, tree models): on
  covariate drift KS beat domain-SHAP (strict +0.18, 16/16 datasets); on dependency drift
  domain-SHAP beat KS only weakly (NL-group +0.06, 12/16; strict +0.074, 10/16 ahead, 4/16 behind, 2 tied on integer hit counts (HIGGS and Gesture Phase); fragile in
  analysis 34), while permutation importance (+0.18 strict) and conditional KS (+0.20)
  beat KS more clearly; under dependency drift KS scored 0.147, below the nominal chance
  of 0.163.
- While designing the negative control the author looked at notebook 33's concept-drift
  levels and saw domain-SHAP at 0.084, below the nominal chance of 0.163 (twin columns,
  which can never be planted, attract SHAP credit). The ranking-specific chance in
  section 4 was defined for that reason, and 55 appends no twin columns.
- Real drift (31B) and the saved-score check described in PREREG_54 section 0: the
  reference-switching gap is large for domain-SHAP against its own model's SHAP reference
  and small or reversed for other localizers.
- **Notebook 51's results were read on 29 Dec 2026, before this pre-registration was frozen.** Notebook 51
  (natural drift in 15 non-security datasets, 19 events, dataset as the unit, frozen
  pre-registration 2bec45d) finished on 28 Dec 2026, and its results were read on 29 Dec.
  What was read:
  - N1 reference-switching gap +0.356 under strict precision (15/15 datasets positive, Holm
    p 0.00018) and +0.300 under group precision (15/15 positive). N2: domain-SHAP beat KS
    under R_SHAP by +0.217 (14/15, one tie; Holm p 0.00024). N3: KS beat domain-SHAP under
    R_W by +0.139 (13/15; Holm p 0.0020). All three also held under group precision. The
    winner reversed in 12/15 datasets under strict precision (in three of them KS's lead
    under R_W was below 0.011) and in 9/15 under group precision.
  - Leaving one dataset out kept the gap between +0.319 and +0.375. Exploratory gaps per
    model class: random forest +0.237, XGBoost +0.476, MLP +0.354 (each Holm p < 0.001).
    Conditional KS vs KS, R_COND minus R_W: +0.472; IG (MLP) +0.355; conditional SHAP
    (XGBoost) +0.353. FSL-Net vs KS under R_W: -0.020 (not significant). Gap by shift type
    (descriptive): temporal +0.346, spatial +0.316, population +0.458 (2 datasets). Post
    hoc, without settings whose R_W top-K stability was below 0.80: 13 datasets, mean gap
    +0.342, 12 positive.
  - In 51 the model-based localizers were scored against R_W, R_COND and their
    own model class's R_SHAP. The reference matrix did not include another model's
    SHAP for these localizers or a permutation-importance reference. There was no
    planted truth. Notebook 51 therefore leaves the questions in 54 and 55 open.

- **Notebooks 52 and 53** started on 29 Dec 2026 (52 at about 02:50 UTC, 53 at about 03:19 UTC)
  and were still running when this pre-registration was frozen. Their results had not been
  examined at the freeze (Sandesh, 29 Dec 2026, 03:39 UTC: "I have not examined their
  experimental results"); they are examined only after the commit that freezes this file
  and PREREG_54. Notebook 54 has not run.

### 0.2 Drafting history (all times UTC)

- **v1, 28 Dec 2026, about 17:10.** Full design (sections 1-8). Written before notebook 51
  finished (51 ran 19:22-20:03 the same day).
- **v2, 29 Dec 2026, about 01:56.** Section 0 only: disclosure of 51's results.
- **v3, 29 Dec 2026, about 03:30.** Changes requested by Sandesh at 03:22 on 29 Dec, after
  51's results and v2 had been read:
  1. Dependency drift is planted by exchanging whole S blocks among the hit rows of each
     post part, so every S feature's marginal distribution in the part is exactly
     unchanged; v1 copied S blocks from donor rows, which kept marginals only in
     expectation. A marginal check is added (section 2).
  2. Wrong winners are split into those favouring domain-SHAP and those favouring KS;
     exploratory tests X7 and X8 added; the exploratory Holm family grows from 6 to 8
     (sections 3 and 6).
  3. Truth ties, reference ties and decision coverage are defined and reported (section 3).
  4. Chance adjustment: each ranking's own chance level j/P replaces the fixed c = 10/P
     (section 3).
  5. Stopping: the only stopping check is fixed by the design and runs before any data are
     drawn; no result can stop, extend or change the run, and a failed negative control no
     longer triggers a check of the planting code (sections 4 and 5).
  6. A reference reliability table, separately for covariate and dependency drift, built
     from the same results (section 3).
  7. Complete per-feature score vectors of every reference and localizer saved (section 2).
  Unchanged: datasets, conditions, the 384 cells, references, localizers, unit, metric, and
  the primary tests P1-P4 (definition, direction, Holm over 4). None of the changes uses
  51's data.
- **v3.1, 29 Dec 2026, about 03:33.** Wording of section 7 only, no test or design change
  (raised in review before freezing): P3 and P4 count wrong winners in both directions, so
  the readings of P3, P4 and "P1-P4 hold" no longer say that a reference favours the
  localizer of its own modality; that direction is read from X7 and X8, as exploratory
  evidence.

- **v3.2, 29 Dec 2026, frozen version.** Sandesh's final review (03:39 UTC), written with the
  earlier 31B, 33 and 51 materials only and before any result of 52-55 was examined; adopted
  in full. Changes from v3.1:
  1. Prior-knowledge correction: on dependency drift in notebook 33, domain-SHAP led KS in
     10/16 datasets, trailed in 4 and tied in 2 (HIGGS, Gesture Phase) on integer hit
     counts; v1-v3.1 said 11/16 because a floating-point residue (HIGGS, +1.6e-17) was
     counted as a win (recomputed from 33_raw.csv before the commit; mean +0.0738).
  2. Intervals: exact-inversion intervals are attached to Hodges-Lehmann estimates, and
     arithmetic means are reported separately (reliability tables, negative control).
  3. X7 and X8 are read only as comparisons of directional error rates between references,
     with opportunity counts; zero-denominator rules; paired eligible cases.
  4. Robustness measures assigned to the tests they fit (chance adjustment and recall@20 to
     P1/P2 only).
  5. Implementation details: quantile map fitted on the reserved rows; row counts rounded
     down; S drawn uniformly once per cell with separate random streams; Bernoulli(q) hit
     mask per post part, parts with fewer than two hits left unchanged; half-sample
     stability split (seed 55) with dependency cycles replayed within each half; saved
     donor maps and column order.
  6. Interpretation (section 7) rewritten as comparative claims; no null result is read as
     equivalence.
  Unchanged: datasets, conditions, the 384 cells, references, localizers, unit, metric, and
  P1-P4 (definition, direction, Holm over 4).

## 1. Question

On data where the drifted features are known, which reference ranking recovers them:
Wasserstein distance, domain-SHAP, held-out permutation importance or conditional KS? And
when a reference is used to compare domain-SHAP with KS, how often does it pick the wrong
winner?

## 2. Design

- **Datasets: the 16 of notebook 33**, loaded and cleaned with notebook 33's code (pool of
  up to 40,000 rows, seed 42; numeric non-constant columns; exact duplicates removed
  before and after float32 z-scoring; features whose modal value exceeds 90% are never
  planted). Change from notebook 33: a random 10% of each pool (seed 2055) is reserved to
  fit the z-score, the redundancy groups and the fixed empirical CDFs used for the quantile intervention. These rows enter no training, holdout or evaluation sample (the CDF provision is new in v3.2).
  No twin columns are appended.
- **Conditions: the 12 of notebook 33**, four per drift type: covariate_add (q = 0.10,
  0.50; shift 1.0 sd), covariate_quantile (q = 0.10, 0.50; tau = 0.30), dependency
  (q = 0.10, 0.25, 0.50, 0.75), concept (flip rate 0, 0.05, 0.10, 0.20). |S| = 10, K = 10.
  Two replicates per condition: 16 x 12 x 2 = 384 cells.
- **New planted sets:** plant seed = 5,500,000 + 100,000 x dataset index + 1,000 x
  condition + replicate. Use zero-based indices in notebook 33 code order and
  replicate 0 or 1. Draw S once per cell, uniformly without replacement from eligible
  features, independently of row sampling, and reuse it in all three post parts.
  Different seeds allow coincident sets. Log repeats without redrawing. Use separate
  deterministic random streams for S, row allocation and each post-part manipulation.
  Localizer and oracle seeds:
  42 for replicate 0, 1 for replicate 1.
- **Disjoint parts per cell**, drawn without replacement from the non-reserved rows of the
  pool (N rows): reference pre and post (n_ref each), holdout pre and post (n_ho each),
  evaluation pre and post (W each), with W = min(2,000, N/6), n_ho = min(500, N/12),
  n_ref = min(4,000, (N - 2W - 2n_ho)/2). Smallest case, satimage: W = 964, n_ho = 482,
  n_ref = 1,447; 9 of the 16 datasets get n_ref = 4,000 and W = 2,000. Round all row counts down at each step, including the 10% reserve. Log actual sizes.
  The same S and intervention parameters apply within each post part. Use the quantile map from the reserve, with no fitting on any of the six sampled parts.
  Assert disjoint row identities and feature vectors across the six original parts.
  Log any new vector collisions after manipulation without redrawing samples.
  Use a stable original-column order for equal feature scores and save that order,
  group IDs and the donor map alongside the complete rankings.
- **Dependency drift preserves the marginals exactly.** In each post part the hit rows
  (share q) are put in random order, and each takes the whole S block of the next hit row
  in that order (a cyclic shift, so no hit row keeps its own source index).
  Use an independent Bernoulli(q) mask per post part as in notebook 33. With fewer
  than two hits leave that part unchanged, record the count and retain the cell.
  Identical blocks can leave values unchanged. Log the number effectively changed. Every S feature keeps
  exactly the values it had in the part, and the joint distribution of the S features is
  unchanged; only the relation between S and the other features changes, which is the
  drift Proposition 1 describes. (Notebook 33 copied S blocks from donor rows of the whole
  pool, which keeps the marginals only in expectation.) Check: for every post part and
  every feature of S, the notebook asserts that the sorted values before and after the
  manipulation are identical, and it logs the KS statistic between the pre and post parts
  of every S and non-S feature (descriptive).
- **Saved outputs:** raw precision table; complete per-feature score vectors, with feature
  names, of every reference (and its stability rebuilds) and every localizer in every cell,
  so that every precision can be recomputed; the planted set S, the hit rows and the part
  row indices of every cell; sizes, library versions and run metadata with the
  pre-registration commit hash.
- **References** share reference samples. The learned references also use the disjoint holdout rows as specified below.
  - R_W: per-feature Wasserstein distance, reference pre vs post.
  - R_COND: conditional KS (ridge residuals, `dmkd_lib.cond_ks_scores`), reference pre vs post.
  - R_SHAP_m, m in {rf, xgb}: mean abs SHAP of a domain classifier trained on reference pre
    vs post, computed on the holdout parts.
  - R_PI_m, m in {rf, xgb}: held-out permutation importance of the same classifier on the
    holdout parts (mean drop in ROC AUC, 10 permutations, not clipped).
- **Localizers** (on the evaluation parts, `dmkd_lib` code): KS, conditional KS, FSL-Net,
  random; for rf and xgb, domain-SHAP and permutation importance of the domain classifier.
  No MLP and no task-model localizers (the references are label-free, so labels are not used).

## 3. Measures

**Reference accuracy against the planted set S** (per cell and reference):
- strict precision@10 (primary; with |S| = 10 it equals recall@10);
- recall@20; average precision over the full ranking;
- group-adjusted precision@10 with notebook 33's NL groups (Spearman |rho| >= 0.90 united
  with NMI >= 0.50 groups), computed on the reserved rows;
- chance-adjusted precision (precision - c_r) / (1 - c_r), with c_r = j_r / P the
  **ranking-specific chance**: P = number of plantable features (modal value at most 90%),
  j_r = number of plantable features in the ranking's top 10. c_r is the exact expected
  precision of that ranking when S is a random 10-subset of the plantable features, the
  quantity the negative control uses (section 4). v1 used c = 10/P, which is the chance
  level only for a ranking whose whole top 10 is plantable; a uniformly random ranking over
  all d features has expected precision 10/d, which is reported beside c_r. Treat a zero denominator as undefined. This null applies to an independent uniform target S, not automatically to a reference top 10.
- **affected-set precision** (secondary, descriptive): the manipulated set S and the set of
  features whose distribution actually changes can differ. Under dependency drift the
  relation between S and correlated features may change, so a reference can
  rightly flag a correlated feature outside S. Affected set A = S plus every feature with
  |Spearman| >= 0.5 to some member of S on the reserved rows (0.3 as sensitivity).
  A is a correlation-based proxy. Report its precision beside strict precision. S remains the primary target.

**Reference stability:** each reference rebuilt on two disjoint halves of the reference and
holdout parts; top-10 overlap between halves. Agreement: top-10 overlap between every pair
of references. Use overlap = intersection size / 10. Before intervention partition
each pre and post sample in fixed row order with a seed-55 shuffle and the odd
extra row in the first half. Use the same partition across references. For the
stability diagnostic only, apply dependency cycles within each half to the
originally selected hits. Label this a half-sample rebuild. This keeps donor
sources disjoint and leaves the full-sample primary intervention unchanged.

**Wrong-winner rate** (domain-SHAP vs KS; also, descriptively, permutation importance,
conditional KS and FSL-Net vs KS). For each cell and tree model m:
- truth verdict: Delta_S = precision_S(domain-SHAP_m) - precision_S(KS), strict precision
  against S on the evaluation windows;
- reference verdict: Delta_R = precision_R(domain-SHAP_m) - precision_R(KS), strict
  precision against R's top 10.

**Tie rule (fixed now):** the truth has a winner only if Delta_S != 0, i.e. the two
localizers differ by at least one planted feature in their top 10. Verdicts with
Delta_S = 0 are excluded and counted as truth ties. Among the rest, a verdict is wrong if
Delta_R has the opposite sign to Delta_S, correct if the same sign, and a reference tie if
Delta_R = 0. Wrong-winner rate = wrong / verdicts with a truth winner, per dataset and drift
type (16 verdicts per dataset and drift type before exclusions). A dataset with no truth
winner in a drift type drops out of that test (logged). Sensitivity: reference ties counted
as wrong; group precision for both verdicts. The domain-SHAP_m localizer is judged with its
own model's R_SHAP_m, as in the paper; R_SHAP_m' (other model), R_PI_m' and R_COND are also
reported.

**Direction of wrong verdicts.** A wrong verdict **favours domain-SHAP** if the truth says
KS is better (Delta_S < 0) and the reference says domain-SHAP is (Delta_R > 0); it **favours
KS** in the opposite case (Delta_S > 0, Delta_R < 0). Both rates use the same denominator as
the wrong-winner rate (verdicts with a truth winner), so they add up to it.
X7 and X8 use that denominator and the same own-model pairing as P3 and P4.
Also show opportunity counts, namely the number of KS truth wins and the
number of domain-SHAP truth wins, for interpreting each error direction.
Neither directional comparison alone tests within-reference preference.

**Ties and decision coverage** (per reference, dataset and drift type): truth-tie rate =
verdicts with Delta_S = 0 / all verdicts; reference-tie rate = verdicts with a truth winner
and Delta_R = 0 / verdicts with a truth winner; decision coverage = 1 - reference-tie rate,
the share of verdicts with a truth winner on which the reference names a winner;
conditional accuracy = correct / (correct + wrong). If the reference always
ties on truth-decisive cases, coverage is zero and conditional accuracy is
undefined. Any metric with a zero denominator is unavailable, with its count
reported. Use the same eligible truth cases for both references within each
paired contrast. Pool the 16 model-cell verdicts before dividing within a
dataset and drift type. Weight defined datasets equally. Keep every planned
Holm slot, using p = 1 for adjustment only when the entire contrast is
unavailable. Report all-zero contrasts as p = 1. Compute ties from integer
hits and exact fractions before rounding.

**Reference reliability table** (descriptive, from the results above; no extra model
training). One table for covariate drift and one for dependency drift (concept drift is
the negative control, section 4). Rows: R_W, R_SHAP_rf, R_SHAP_xgb, R_PI_rf, R_PI_xgb,
R_COND. Show the arithmetic mean, number of contributing datasets and
denominators for each metric. Any exact-inversion 95% interval is displayed
alongside its own Hodges–Lehmann estimate, separately from the mean.

| Reference | Truth recovery (strict precision@10 vs S) | Correct winner | Wrong winner, favouring domain-SHAP | Wrong winner, favouring KS | Reference ties | Decision coverage | Conditional accuracy | Split-half stability |
|---|---|---|---|---|---|---|---|---|

Winner columns judge domain-SHAP_m vs KS for both tree models m with every reference. A
second version splits the SHAP and permutation-importance references into own-model and
other-model verdicts, and a third uses group precision. The table gives no test; the tests
are those of section 6.

## 4. Negative control: concept drift

Under concept drift the features do not change at all (only the label rule changes, and
no reference uses labels), so no reference can know S. For a ranking whose top 10 contains
j plantable features, the exact expected strict precision when S is a random 10-subset of
the plantable features is j / (number of plantable features): the **ranking-specific
chance**. For every reference, the per-dataset mean of (strict precision - ranking-specific
chance) on concept cells is tested. **The control passes for a reference if the 95% exact
interval for the Hodges–Lehmann shift of the 16 dataset excesses lies
within [-0.10, +0.10].** Apply separately to each of the six references.
A wide interval that crosses a threshold is inconclusive, and remains flagged. A reference that fails is flagged
wherever its covariate and dependency results are reported. The planting is verified by
the fixed assertions of section 2, which run in every cell whatever the results; a failed
control triggers no further check or change, and the failure is reported as it stands.

## 5. Unit, attainable p-values and power (computed before approval)

- **Unit = dataset (16 units)**, one mean per dataset over its cells and tree models; exact
  two-sided Wilcoxon signed-rank (zeros dropped, mid-ranks), interval for the
  Hodges-Lehmann shift by exact inversion, Holm within each test family.
- **Attainable p-values:** 2/2^16 = 3.1e-5; Holm over 4 primary tests 1.2e-4; leaving one
  dataset out 2.4e-4; with only 12 nonzero units 2.0e-3; exploratory Holm over 8 2.4e-4.
- **Stopping.** The design capacity check runs before any data are drawn and uses
  only the design (16 datasets, 4 primary tests): it stops if the primary floor, 1.2e-4, is
  not below 0.01, which cannot happen. No check that depends on scientific outcomes stops, extends,
  repeats or changes the run, and there is no interim analysis. A test that ends up with
  fewer units or nonzero units (for example, datasets without a truth winner in P3/P4) is
  run and reported with its own floor. A failed data-integrity assertion is a technical error. Save diagnostics and halt the affected work pending correction and a dated log.
- **Power** (`power_54_55_v2.py`, normal and t4 unit differences): 80%-power minimum
  detectable effect dz = 0.88-0.97 in the worst Holm position (alpha 0.0125) and
  0.69-0.78 in the best (alpha 0.05), dz = mean / sd of the 16 dataset differences.
  Using notebook 33's localizer differences as stand-ins (references use about twice as
  many rows, so real effects may be larger):
  - P1 (covariate, KS minus domain-SHAP: +0.179, sd 0.074): power about 1.00;
  - P2 (dependency, domain-SHAP minus KS: +0.074, sd 0.138): power 0.26-0.61, minimum
    detectable difference 0.10-0.13. **P2 may be underpowered**; a non-significant P2 means
    "not detected".
  - P3, P4: no stand-in exists; they detect wrong-winner differences of dz 0.7-1.0.

## 6. Tests

Primary metric: strict precision@10; R_SHAP and R_PI pooled over rf and xgb (mean of the
two). A prediction holds if the difference has the predicted sign and Holm p < 0.05.

**Primary (prespecified follow-up, Holm over 4):**
- **P1** covariate drift: precision(R_W) > precision(R_SHAP).
- **P2** dependency drift: precision(R_SHAP) > precision(R_W). (An unchanged population marginal provides no Wasserstein signal. Sampling variation and ties can still yield top-10 hits.)
- **P3** covariate drift: R_SHAP picks the wrong winner of domain-SHAP vs KS more often
  than R_W (each domain-SHAP_m judged with its own model's R_SHAP_m, as in the paper).
- **P4** dependency drift: R_W picks the wrong winner of domain-SHAP vs KS more often than
  R_SHAP (same pairing).

P1–P4 evaluate relative recovery and opposite-winner frequencies for the specified planted interventions. The proposed explanation is one possible interpretation of that pattern.

**Exploratory (Holm over 8):**
- **X1** dependency: R_PI > R_W.
- **X2** dependency: R_COND > R_W.
- **X3** covariate: R_W > R_PI.
- **X4** dependency: R_PI vs R_SHAP (two-sided, no direction).
- **X5** dependency: R_W picks the wrong winner more often than R_PI (cross-model).
- **X6** covariate: wrong-winner rate of R_PI (cross-model) vs R_W (two-sided).
- **X7** covariate: R_SHAP's rate of wrong winners favouring domain-SHAP is higher than R_W's.
- **X8** dependency: R_W's rate of wrong winners favouring KS is higher than R_SHAP's.

**Robustness.** Use grouped precision for P1–P4, recomputing both verdicts for P3 and P4. Use chance adjustment and recall@20 for P1/P2 recovery only. Use the reference-ties-as-wrong sensitivity for P3/P4. For all four, leave
one dataset out (16 reruns, Holm within each); number of datasets with each sign; per
condition (q) means; a cell-level test labelled as assuming independent cells (never used
to claim a result).

**Descriptive:** levels of every reference by drift type and condition; stability and
agreement; affected-set precision; wrong-winner rates (split by direction), correct rates,
truth ties, reference ties and decision coverage for every reference and for the four
localizer pairs; the reference reliability tables; the KS check of the dependency
manipulation; the negative control.

## 7. Interpretation, fixed now

For each primary comparison report the paired estimate, both levels and their
direction. A Holm-significant difference in the predicted direction supports the
stated comparison. A significant opposite difference supports the reverse ordering.
Otherwise report that a difference was not detected. No null result establishes
equivalence.

- P1 compares R_W versus R_SHAP recovery on covariate drift. P2 compares R_SHAP
  versus R_W recovery on dependency drift. Lower relative accuracy does not imply
  zero recovery or performance at chance.
- P3 compares R_SHAP versus R_W opposite-winner rates under covariate drift.
  P4 compares R_W versus R_SHAP under dependency drift. Fewer opposite-winner calls
  can reflect more abstentions. Report coverage, reference ties and conditional
  accuracy alongside these rates.
- If all four predictions hold, report the observed ordering within each drift
  type. This pattern is compatible with the proposed explanation. It establishes
  neither the underlying mechanism nor which ranking is correct on real data.
  For mixed outcomes, identify the supported, reversed and undetected contrasts
  separately.
- X7 and X8 are exploratory comparisons of rates of errors in a specified
  direction between references. Describe only the direction and comparison
  tested. The reliability tables remain descriptive. Identify and flag any
  reference that does not pass the concept control.

## 8. Reporting and deviations

- Results go in the planted-benchmark section, labelled as a follow-up designed after the
  original findings, and in the test ledger with n units, nonzero units, the floor and the
  interval. Failed or null results are reported as such.
- Resuming after a disconnect is not a deviation; any other change after the commit is
  logged in the notebook and the paper.
- Notebook 56 (final statistical and reproducibility audit) recomputes every 55 test from
  the raw file and from the saved score vectors, and adds it to the ledger together with
  51-54.
