# Pre-registration: notebook 33, nonlinear redundancy and independent planted sets

Committed before notebook 33 runs. The authors know the results of notebooks 29-32.
In notebook 32 (non-security planted benchmark, 3 datasets) A1-A5 and A8 held at the
cell level, A7 (FSL-Net over domain-SHAP on dependency drift) missed narrowly (Holm
0.051), and with seeds averaged most tests could not reach significance (6 or 3 units).
Part B of notebook 32 could never reach Holm 0.05 (8 units, 8 tests).

## 1. Question

How does nonlinear feature redundancy affect the reliability of drift-localization
scoring, and the relative performance of statistical and explanation-based localizers?
Group precision so far counts a feature as redundant with a planted one only when
|Spearman| >= 0.90; a non-monotone function of a planted feature drifts with it but is
scored as a miss.

## 2. Design

- Datasets (16): UNSW-NB15, CICIDS2017, CSE-CIC-IDS2018 (loaders of notebooks 29-31B);
  HIGGS (OpenML 23512), MiniBooNE (OpenML 41150), Gas Sensor Array Drift (UCI 224), as
  cached by notebook 32; and ten OpenML tables with at least 21 usable numeric features
  and 6,000 rows, chosen before any result and checked only for size and feature counts:
  bank32nh (558), puma32H (308), Ailerons (296), satimage (182),
  GesturePhaseSegmentationProcessed (4538), numerai28.6 (23517), eye_movements (1044),
  superconduct (44148), jannis (41168), creditcard (1597). Target, ignore and row-id
  attributes are dropped.
- Pool: up to 40,000 rows (seed 42), numeric non-constant columns, exact duplicates
  removed before and after float32 z-scoring (counts logged). Features whose modal value
  exceeds 90% are never planted.
- Conditions (12, four per drift type): covariate_add (q = 0.10, 0.50; shift 1.0 sd),
  covariate_quantile (q = 0.10, 0.50; tau = 0.30), dependency (q = 0.10, 0.25, 0.50, 0.75),
  concept with label flip rate 0, 0.05, 0.10, 0.20. |S| = 10, K = 10, window 2,000 per
  side, seeds 42 and 1: 384 cells.
- Independent planted sets: seed = 100000*(dataset+1) + 1000*condition + replicate, so
  each cell has its own S, twin parents and random baseline.
- Nonlinear twins: after drift is planted, 20 columns are appended: one twin for each
  planted feature and one for each of 10 random non-planted features. A twin is a
  non-monotone function of the parent's rank u in the reference pool, |2u - 1| or
  cos(2 pi u) (chosen at random), plus N(0, 0.05) noise, standardized on the pool. Its
  rank correlation with the parent is near zero; it drifts only if its parent drifts.
- Scoring: strict precision@10 counts only S. Spearman groups: |Spearman| >= 0.90, average
  linkage. Nonlinear (NL) groups: union of Spearman groups and groups from average linkage
  on 1 - NMI, NMI = I / sqrt(H1 H2) on 20 quantile bins, cut at NMI >= 0.50; computed on
  5,000 pool rows with twins added. Logged per cell: share of planted twins grouped with
  their parent under each grouping, and the largest NL group.
- Localizers as in notebook 32 (KS, conditional KS, FSL-Net, random; domain-SHAP,
  permutation, aux-SHAP, dual, SHAP-profile shift, explanation shift for RF, XGBoost and
  MLP; MLP SHAP seeded).

## 3. Unit of analysis, floor and power (simulation done before this commit)

- Cells from the same dataset share its pool and are not independent. A simulation with
  a random dataset effect (6 or 12 datasets x 12 cells, differences rounded to precision
  steps, Wilcoxon at alpha 0.05/3) gave a false-positive rate for a cell-level Wilcoxon
  test of 9.8%, 24.5% and 34% at intraclass correlations 0.1, 0.3 and 0.5 (nominal 1.7%);
  a test on one mean per dataset stayed at 1.3-1.5%. Intraclass correlations of the
  comparable notebook-32 differences ranged from 0.02 to 0.57.
- Therefore the **primary unit is the dataset**: each test uses one mean difference per
  dataset (16 units), exact two-sided Wilcoxon signed-rank, Holm over the 3 primary tests.
  The notebook stops if the smallest reachable Holm p is not below 0.01 (it is
  2/2^16 x 3 = 9e-5; 2/2^15 x 3 = 1.8e-4 when one dataset is left out).
- Power of this test (simulation, 800-1,000 runs, 8 cells per dataset and drift type):
  16 datasets give 80% power for dz >= 0.5 at intraclass correlation 0.1, dz >= 0.65 at
  0.3 and dz >= 0.8 at 0.5 (dz = mean cell difference / total sd). Effects of dz 0.3
  cannot be detected with a practical run; that is the design's stated limit. With 6
  datasets the test could never reach significance, which is why datasets were added
  rather than seeds.
- Results hold for these 16 datasets; more repetitions within a dataset do not establish
  generalization to unseen datasets.

## 4. Tests

Primary metric: NL-group precision. A primary prediction holds if delta > 0 and Holm
p < 0.05 at the dataset level. delta = first minus second.

Primary (confirmatory, Holm over 3):
- P1 covariate drift: KS > domain-SHAP (tree models)
- P2 dependency drift: domain-SHAP > KS
- P3 covariate drift, KS: NL-group precision > Spearman-group precision (Spearman
  grouping misses nonlinear twins)

Robustness reported for every primary test: leave-one-dataset-out (16 reruns, Holm
over 3 within each), number of datasets with the predicted direction, strict and
Spearman-group precision, and a cell-level test labelled as assuming independent cells
(anticonservative per the simulation; never used to claim a result).

Exploratory (Holm over 5, dataset level, same tables):
- S1 dependency: FSL-Net > KS
- S2 concept: aux-SHAP > KS
- S3 concept: aux-SHAP > dual
- S4 covariate: KS > explanation shift
- S5 dependency: FSL-Net > domain-SHAP (FSL-Net won in notebook 29; missed narrowly in 32)

Descriptive: twin share and null-twin share of each localizer's top 10; twins grouped
under each grouping, and the largest NL group, per dataset.

## 5. Reporting

All tests reported whatever they show, with n_units, nonzero units and the floor.
Failed predictions are reported as failed. Resuming after a disconnect is not a
deviation; any other change after this commit is logged in the notebook and the paper.
