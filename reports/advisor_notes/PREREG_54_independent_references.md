# Pre-registration: notebook 54, reference switching with references the localizer does not share (follow-up)

**Frozen pre-registration, version 3.2, approved by Sandesh on 29 Dec 2026 (03:39 UTC) and
committed on 29 Dec 2026 together with PREREG_55_reference_accuracy.md in one commit. That commit's hash is the
pre-registration reference for notebooks 54 and 55. Any later change is a logged deviation.**

**Addendum, 29 Dec 2026 (about 03:47 UTC), made after the freeze commit
f7153717512b012fbc9c3b6e0510debbbef50b11.** It adds Sandesh's clarification of the
reproduction rule (written 03:43 UTC, before any result of notebooks 52-55 had been seen;
52 and 53 were still running and unopened) to section 2.5, and records it in section 0.2.
Nothing else changed. f715371 remains the joint freeze of PREREG_54 and PREREG_55, and its
text stays visible in the repository history. Notebook 54 records both that hash and the
hash of the addendum commit.

**Follow-up experiment.** Notebooks 54 and 55 were designed after the original findings
of notebooks 29-34 had been observed, in response to a review of the manuscript. They are
reported as follow-up experiments, not as part of the original design. They add no
dataset, no model architecture and no attribution method.

## 0. What the author knew, and when the design changed

### 0.1 Prior knowledge

- Notebook 31B (9 attack families in 3 intrusion-detection datasets, family as the unit):
  reference-switching gap Gamma = +0.294 under strict precision (9/9 families positive,
  winner reversed in 7/9, Hodges–Lehmann shift +0.245 with reported 95% interval 0.168 to 0.473)
  and +0.225 under group precision (9/9 positive, 3/9 reversals); Holm p 0.023 pooled
  over tree models; per model only XGBoost significant (+0.48; random forest +0.11, MLP
  +0.29). Dataset means of the strict gap: CIC-IDS2017 +0.26 (2 families), CSE-CIC-IDS2018
  +0.235 (4), UNSW-NB15 +0.39 (3).
- **A post hoc check of the saved 31B scores was seen before this design.** Switching from
  R_W to the localizer's own R_SHAP moved the comparison with KS by +0.294 for domain-SHAP,
  +0.073 for permutation importance of the same domain classifier, +0.003 for conditional
  KS and -0.384 for FSL-Net (FSL-Net beat KS under R_W and lost under R_SHAP in 8/9
  families). KS precision was 0.656 against R_SHAP_rf, 0.336 against R_SHAP_xgb, 0.293
  against R_SHAP_mlp and 0.446 against R_W. These numbers suggest that much of the gap
  comes from agreement between a SHAP localizer and a SHAP reference built on the same
  model class. Notebook 54 is designed to test that reading; the reading came from the
  data, so 54 is not an independent test of an idea held beforehand.
- In 31B each model-based localizer was scored only against R_W and its own model's
  R_SHAP, and per-feature rankings were not saved, so the comparisons below cannot be
  computed from saved files. The role and window row indices of 31B were saved.
- **Notebook 51's results were read on 29 Dec 2026, before this pre-registration was
  frozen.** Notebook 51 (natural drift in 15 non-security datasets, 19 events, dataset as
  the unit, frozen pre-registration 2bec45d) finished on 28 Dec 2026. What was read:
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
  and PREREG_55.

### 0.2 Drafting history (all times UTC)

- **v1, 28 Dec 2026, about 17:10.** Full design (sections 1-7). Written before notebook 51
  finished (51 ran 19:22-20:03 the same day).
- **v2, 29 Dec 2026, about 01:56.** Section 0 only: disclosure of 51's results.
- **v3, 29 Dec 2026, about 03:30.** Changes requested by Sandesh at 03:22 on 29 Dec, after
  51's results and v2 had been read:
  1. Exploratory test E6 added: direct comparison of the cross-model SHAP gap with the
     permutation-importance gap (section 5); the exploratory Holm family grows from 5 to 6.
  2. Dependence between families of the same dataset: dataset-weighted estimate,
     per-dataset signs, a consistency rule and a statement of what the family-level test
     can and cannot show (section 4.3).
  3. Reproduction of 31B made a gate that must pass before any new comparison is
     interpreted (section 2.5).
  4. Complete per-feature score vectors of every reference and localizer saved (section 2.6).
  5. Reference-stability sensitivity analysis added to the robustness checks (section 5).
  6. Interpretation: a non-significant gap is called "small" only if its interval rules out
     half the 31B gap; otherwise it is "not detected" (section 6).
  Unchanged: data, windows, references, localizers, unit, metric, and the primary tests A1
  and A2 (definition, two-sided, Holm over 2). None of the changes uses 51's data.
- **v3.1, 29 Dec 2026, about 03:33.** Wording of section 6 only, no test or design change
  (raised in review before freezing): in the row "A1 significant, A2 not", the claim that
  the effect is tied to SHAP-type references now requires E6 (exploratory); without it the
  manuscript says only that shared architecture alone cannot explain the effect and that
  the permutation-importance gap was not detected or is small.

- **v3.2, 29 Dec 2026, frozen version.** Sandesh's final review (03:39 UTC), written with the
  earlier 31B, 33 and 51 materials only and before any result of 52-55 was examined; adopted
  in full. Changes from v3.1:
  1. Reproduction gate made feasible (section 2.5): 31B saved no R_W feature list, so the
     R_W draws are replayed (seed 777, sorted anchor sizes, three repetitions each, first
     draw at n_ref) and checked against every saved convergence overlap and KS precision;
     the top 10 is called reconstructed.
  2. Reproduction requires cellwise agreement of the checked model scores. If they differ,
     all new comparisons are reported descriptively and section 6 is withheld; the v3.1
     interval-and-sign rule is kept only as a descriptive similarity check.
  3. Winner reversals require strictly opposite margins (product below zero); ties are
     reported separately (section 3).
  4. "Small" requires the whole exact 95% interval of the Hodges-Lehmann shift inside
     (-0.147, +0.147); the simulation statement for the old one-sided rule is removed
     (section 6).
  5. Dependence: family-level inference is stated as conditional on independent signs
     (section 4.3).
  6. Implementation details: oracle SHAP rows as in 31B (seed 42, up to 800 per tree model,
     300 for the MLP), permutation importance on the same rows, stability split (seed 54)
     and the stability-filter rule (sections 2.2 and 3).
  7. Prior-knowledge corrections: 51 also scored against R_COND; near-tie cutoff "below
     0.011"; CSE-CIC-IDS2018 dataset mean +0.235.
  Checked against code and saved data before the commit: the 31B replay order, saved
  indices and SHAP row limits match the 31B notebook, and the dataset means match analysis
  34. Unchanged: data, windows, references, localizers, unit, metric, and A1 and A2
  (definition, two-sided, Holm over 2).

- **Addendum, 29 Dec 2026, about 03:47, after the freeze commit f715371.** Sandesh's
  clarification of the reproduction rule, written at 03:43 UTC before any result of
  52-55 had been seen: (1) exact agreement for the deterministic data assignments, and
  agreement of the original precision scores within the stated numerical tolerance;
  (2) all library versions recorded before execution; (3) if model-based reproduction
  fails, the complete experiment is kept and reported descriptively; (4) no search across
  library versions for a favourable match. Added to section 2.5 as a separate bullet in a
  second commit. No hypothesis, test, dataset, threshold or interpretation rule changed.

## 1. Question

Does reference switching still change the verdict between domain-SHAP and KS when the
reference and the evaluated localizer no longer share the same model architecture, or
share neither the architecture nor the attribution method?

## 2. Design

### 2.1 Data and windows: exactly those of notebook 31B

Same three datasets, nine families (CIC-IDS2017: DoS Hulk, DDoS; CSE-CIC-IDS2018: DoS,
DDoS, Infiltration, Bot; UNSW-NB15: Exploits, Fuzzers, Generic), prevalences p = 0.10 and
0.50, seeds 42, 1, 7, 13, 99, deduplication, reserved scaler rows, role split (seed 2032)
and window sizes. The notebook rebuilds the pools with 31B's code and asserts that every
saved role and sampled window index equals its 31B counterpart. This applies to
the role pools, realized oracle training and holdout rows, and evaluation windows.
Reference and evaluation rows are disjoint within each family and setting. Section
2.5 specifies how to replay Wasserstein draws for which only role pools were saved.

### 2.2 References (per family and prevalence; built once, used for all five seeds)

| Name | What it is | Rows |
|---|---|---|
| R_W | per-feature Wasserstein distance, as 31B | R_W roles (n_ref per side) |
| R_SHAP_m, m in {rf, xgb, mlp} | mean abs SHAP of an oracle domain classifier of class m, as 31B | trained on oracle-train roles, SHAP on oracle-holdout roles |
| R_PI_m, m in {rf, xgb} | held-out permutation importance of the same oracle classifier: mean drop in ROC AUC over 10 permutations (seed 42), not clipped at 0 | oracle-holdout roles (the SHAP rows) |

Oracle references share training rows and a holdout pool. Preserve 31B's seed-42
holdout sampling, with up to 800 rows for each tree and 300 for the MLP. For each
tree use exactly its SHAP rows for PI, keeping row labels aligned. Hold the rows,
permutation sequences and background choices fixed when changing the model seed.
PI references use signed AUC drops. Retain the original localizer's own PI scoring
and clipping conventions and identify the two definitions in the output.

### 2.3 Localizers (on the 31B windows)

KS, conditional KS, FSL-Net, random; for each model class (rf, xgb, mlp) domain-SHAP and
permutation importance of the domain classifier. They are computed with 31B's code and
random draws, so they reproduce 31B's scores. Task-model localizers (aux-SHAP, dual,
SHAP-profile shift, explanation shift) are not needed and are not run.

### 2.4 Scoring

Every localizer is scored against every reference (precision@10 against the reference's
top 10; group precision with 31B's Spearman groups, secondary). Within each comparison both
competing localizers are scored against the same reference.

The comparisons, in the terms of the review of 29 Dec:

| Evaluated localizer | Reference | Purpose | Enters |
|---|---|---|---|
| RF domain-SHAP | R_SHAP_rf | original comparison (31B) | Gamma_same (agreement check) |
| RF domain-SHAP | R_SHAP_xgb | removes the shared architecture | A1, E2 |
| XGBoost domain-SHAP | R_SHAP_rf | reverse direction | A1, E3 |
| RF domain-SHAP | R_PI_xgb | removes shared architecture and attribution method | A2 |
| XGBoost domain-SHAP | R_PI_rf | reverse direction | A2 |
| every localizer | R_W | common baseline | every gap |

### 2.5 Reproduction gate (must pass before any new comparison is interpreted)

The analysis cell runs the gate first and prints its result before it computes A1, A2 or
E1-E6. The gate depends only on agreement with 31B, never on a new comparison.

- **Tier 1, deterministic checks.** Match every saved index in section 2.1. The
  original 31B code saved the R_W role pools and overlap diagnostics. For each
  family and prevalence replay the seed-777 generator, sorted feasible anchor sizes
  and three repetitions per size in the original order. Use the first draw at
  n_ref. Check the full saved convergence overlap table and every KS precision
  against R_W. Save the reconstructed indices and top 10. Direct identity of the
  original top 10 is unverified where 31B saved no feature list. If a check against
  an available original record differs, stop before new testing, log the mismatch
  and reconcile it transparently. Missing required files are reported as unavailable.
- **Tier 2, model agreement.** Compare the original KS and domain-SHAP precision
  cells against R_W and their model-matched R_SHAP, with tolerance 1e-9 for
  floating-point serialization. Publish counts, differences and package versions.
  Only cellwise agreement qualifies as reproduction of the checked scores.
- **If model scores differ**, report the mismatch and use 54 values on both sides
  of each new contrast. Retain the v3.1 fallback as a descriptive check on
  similarity of the finding. Report whether the mean is between 0.168 and 0.473
  and at least eight family gaps are positive. The earlier interval estimates the
  Hodges–Lehmann shift. It is not a reproducibility tolerance for the mean.
  Neither the interval nor the sign count upgrades a mismatch to a reproduction.
  If agreement fails, retain the planned comparisons as descriptive and withhold
  section 6's inferential interpretations. No result-dependent tuning is permitted.
- **Sandesh's clarification (addendum after the freeze, 29 Dec 2026; see section 0.2).**
  1. Reproduction requires exact agreement of the deterministic data assignments (every
     saved index and the replayed R_W draws) and agreement of the original precision
     scores within the stated numerical tolerance (1e-9).
  2. Before any model is fitted, notebook 54 writes the Python version and the version of
     every installed package (the full pip list) to its output folder.
  3. If the model-based check (Tier 2) fails, the complete experiment is still run and
     reported in full, descriptively, as stated above.
  4. No search across library versions. One set of versions is fixed before the run,
     chosen only from dated evidence of what Colab provided when 31B ran (25 Dec 2026);
     where that evidence does not settle a version, the notebook uses the version the
     runtime provides and says so. Notebook 54 runs once with that set and is not rerun
     with other versions to improve agreement with 31B.

### 2.6 Saved outputs

- Raw precision table (every localizer x reference x cell, strict and group).
- **Complete per-feature score vectors**, with feature names: every reference for every
  family and prevalence (R_W, R_SHAP_rf/xgb/mlp, R_PI_rf/xgb, and the stability rebuilds of
  section 3), and every localizer for every cell. Every precision in the raw table can be
  recomputed from these files.
- Private row-index files, exact reference selections, stable feature order, group assignments, library versions, the reproduction report and run metadata
  with the pre-registration commit hash.

## 3. Quantities

With Delta_m(R) = precision(domain-SHAP_m, R) - precision(KS, R), averaged over
prevalences and seeds within a family, and m' the other tree model:

- **Same-model gap** Gamma_same = mean over m in {rf, xgb} of Delta_m(R_SHAP_m) - Delta_m(R_W).
  This is 31B's gap on 31B's windows: a reproduction, not new evidence, and not tested.
- **Cross-model gap** Gamma_cross = mean over m of Delta_m(R_SHAP_m') - Delta_m(R_W)
  (random-forest localizer against the XGBoost reference and vice versa).
- **Permutation-importance gap** Gamma_PI = mean over m of Delta_m(R_PI_m') - Delta_m(R_W):
  a reference of another architecture and another attribution method.
- **Direct comparison** Gamma_cross - Gamma_PI = mean over m of Delta_m(R_SHAP_m') -
  Delta_m(R_PI_m'): the same localizers, both references of the other architecture,
  different attribution method.
- **Winner reversals.** Compute each paired family margin by averaging over
  both prevalences and all five seeds and, for pooled results, the two specified
  model pairings. Count a reversal only when the two margins have strictly
  opposite signs (product below zero). Report ties on either side separately.
  Use exact hit counts and rational averages. Break feature-score ties using
  31B's stable original column order. Report both margins, strict and grouped.
  A change in margin alone need not change the winner.

- **Reference stability:** (a) split-half: each reference rebuilt on two disjoint halves of
  its rows (half size), top-10 overlap between the halves; (b) oracle seed: R_SHAP_m and
  R_PI_m rebuilt with model seed 43 on the same rows, top-10 overlap with seed 42;
  (c) agreement: top-10 overlap between every pair of references.
  Overlap is intersection size divided by 10. Split pre and post rows separately
  within roles and arrival strata by a seed-54 permutation of each ordered stratum,
  placing an odd extra row in the first half. Reuse the partition across methods.
  In a stability-filtered paired estimate retain a setting only when R_W and all
  references entering that contrast reach 0.80. Retain both model pairings together.
  Average retained settings within each family, report empty families and undefined
  estimates, and report all exclusions. The full sample remains primary.

## 4. Unit, attainable p-values, power and dependence (computed before approval)

### 4.1 Unit and tests

**Unit = attack family (9 units; 2, 4 and 3 families in the three datasets).** Exact
two-sided Wilcoxon signed-rank test (zeros dropped, mid-ranks for ties), interval for the
Hodges-Lehmann shift by exact inversion, Holm within each family of tests.

### 4.2 Attainable p-values and power

- Smallest two-sided p with 9 units: 2/512 = 0.0039; Holm over the 2 primary tests: 0.0078;
  leaving one family out (8 units): 0.016; exploratory Holm over 6: 0.023. With nine untied nonzero effects the smaller rank sum must be at most 3 at alpha 0.025. Recompute the distribution with ties and zeros. With the dataset as the unit (3 units) the
  smallest p is 0.25, so this exact test cannot reject at 0.05.
- Power (`power_54_55_v2.py`, normal and heavy-tailed t4 unit effects, share of variance
  between datasets 0, 0.3 and 0.5, total sd 0.183 = sd of the nine 31B family gaps):

  | Holm position | 80%-power minimum detectable gap | as share of 31B's +0.294 | power if gap = +0.294 | power if gap = +0.147 |
  |---|---|---|---|---|
  | first (alpha 0.025) | 0.23-0.25 (dz 1.26-1.35) | 0.78-0.84 | 0.90-0.93 | 0.36-0.53 |
  | second (alpha 0.05) | 0.20-0.22 (dz 1.09-1.20) | 0.68-0.74 | 0.93-0.97 | 0.49-0.62 |

  54 can detect a cross-model or permutation-importance gap about as large as the
  same-model gap. A gap half as large would often be missed: a non-significant result
  means "not detected", not "absent" or "small" (see the rule in section 6).

### 4.3 Dependence between families of the same dataset

Families of one dataset share features, preprocessing and benign traffic, so their gaps
may be correlated. What 54 can and cannot show about this:

- **Can show:** whether the gap holds across these nine families' windows (the family-level
  test), and whether it points the same way in each of the three datasets (descriptive).
- **Cannot show:** whether it holds in intrusion-detection datasets beyond these three. The two-sided exact signed-rank test with three datasets cannot reach 0.05, and three dataset means say little about the spread
  between datasets.
- **Cost of dependence, simulated** (`power_54_55_v2.py`, 40,000 runs, true mean gap 0 across
  datasets, family gaps sharing a dataset effect): the family-level test's false-positive
  rate at the first Holm level (0.025) is 1.9% with no dataset effect, 6.3% when 30% of the
  variance lies between datasets, 10.5% at 50% and 15.7% at 70% (at 0.05: 3.9%, 10.4%,
  15.7%, 22.2%). These are marginal rejection rates at fixed thresholds.
  Independent symmetric signs under the null are required for the usual exact
  calibration. Dependence can invalidate nominal p-values and interval coverage
  even for the family-level analysis. Equal dataset weighting and sign checks
  describe consistency without restoring calibration. Report all family-level
  inferences conditional on the sign assumption.

- **Pre-registered reporting for A1, A2 and E6:** (i) the family-level test as above;
  (ii) a dataset-weighted estimate, the mean of the three dataset means; (iii) each
  dataset's mean and sign, and the number of families with each sign per dataset;
  (iv) leaving one dataset out, descriptive only (5-7 families remain).
- **Consistency rule:** a significant A1 or A2 is described as consistent across datasets
  only if its dataset mean has the same sign in all three datasets. Otherwise the manuscript
  names the dataset or datasets that carry it and does not generalize beyond them.

## 5. Tests

Primary metric: strict precision@10. Pooled over the two tree models, as in 31B.

**Primary (prespecified follow-up, Holm over 2), two-sided, no direction predicted:**
- **A1** cross-model gap Gamma_cross differs from 0.
- **A2** permutation-importance gap Gamma_PI differs from 0.

No direction is predicted because two readings compete: if the 31B gap is mostly
agreement between a localizer and a reference of the same model class (as the saved-score
check suggests), A1 and A2 are near 0; if reference switching is more general, they are
positive.

**Exploratory (Holm over 6):**
- **E1** same-model minus cross-model difference: Gamma_same - Gamma_cross > 0 (predicted positive from the
  saved-score check, tested two-sided).
- **E2** cross-model gap for the random-forest localizer (against R_SHAP_xgb).
- **E3** cross-model gap for the XGBoost localizer (against R_SHAP_rf).
- **E4** MLP localizer against tree SHAP references: mean over R_SHAP_rf and R_SHAP_xgb of
  Delta_mlp(R) - Delta_mlp(R_W).
- **E5** same-architecture permutation-importance gap: mean over m of Delta_m(R_PI_m) - Delta_m(R_W).
- **E6** direct comparison of the two new references: Gamma_cross - Gamma_PI differs from 0
  (two-sided). Positive means a SHAP reference of the other architecture moves the verdict
  toward domain-SHAP more than a permutation-importance reference of that architecture.

**Robustness for A1, A2 and E6:** group precision; family x prevalence as unit (18 units,
labelled as assuming independence); leave one family out (9 reruns, Holm within each);
the dependence reporting of section 4.3; **reference-stability sensitivity:** the
stability-filtered paired estimates defined in section 3 (a setting is kept only when R_W
and every reference entering the contrast reach a split-half overlap of 0.80, both model
pairings together; descriptive; every exclusion is reported; the full sample remains
primary).

**Descriptive:** per-family table of all gaps; every localizer (domain-SHAP, permutation
importance, conditional KS, FSL-Net, random) minus KS under every reference, which extends
the saved-score table; KS precision under every reference; winner reversals per reference
(strict and group together); the three stability measures.

## 6. Interpretation, fixed now

Section 6 applies only when the checks in section 2.5 pass. A1 and A2 use
Holm over two. E6 uses Holm over six exploratory tests. In both cases the cutoff
is 0.05. Always state the sign independence assumption in section 4.3.

A positive gap means a movement toward domain-SHAP and a negative gap toward
KS. Describe winner reversals separately under section 3. For a nonsignificant
gap use “not detected” and report both endpoints. Only describe a **small
Hodges–Lehmann shift** if its entire 95% interval lies strictly within
(−0.147, +0.147). This is a descriptive comparison with half the prior mean
gap. An upper endpoint below +0.147 alone only rules out a positive shift that
large under the interval assumptions. No simulation probability for the old
one-sided rule carries over to this definition.

| Primary outcomes | Interpretation |
|---|---|
| Both positive and significant | Both changes in reference moved the relative score toward domain-SHAP. A shared model class alone cannot account for both shifts. |
| Only A1 positive and significant, A2 inconclusive | The cross-model SHAP shift was detected. The PI shift was not detected. Evidence of a larger SHAP shift requires positive, Holm-significant E6 and remains exploratory. |
| Only A2 positive and significant, A1 inconclusive | A change in score survives a change of both model and attribution method. There is no conclusion about which component explains the 31B gap. |
| Neither significant | Report both intervals. If both shifts meet the two-sided smallness rule, same-model agreement is one plausible explanation. Otherwise discuss effects still compatible with the intervals. |
| Opposite significant directions | The two reference choices move the relative score in opposite directions. Report both. |
| One or both negative and significant, no positive significant result | For each negative result report a shift toward KS. Describe any undetected contrast separately. |

In every case retain 31B, apply the dataset consistency rule and describe E6 as a
paired exploratory contrast between these particular attribution methods. Neither
agreement nor a difference between references establishes ground truth.

## 7. Reporting and deviations

- Results go in the real-drift section beside 31B, labelled as a follow-up designed after
  the original findings, and in the test ledger with n units, nonzero units, the floor and
  the interval. Failed or null results are reported as such.
- Resuming after a disconnect is not a deviation; any other change after the commit is
  logged in the notebook and the paper.
- Notebook 56 (final statistical and reproducibility audit) recomputes every 54 test from
  the raw file and from the saved score vectors, and adds it to the ledger together with
  51-53 and 55.
