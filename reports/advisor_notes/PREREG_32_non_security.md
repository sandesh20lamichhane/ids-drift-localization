# Pre-registration: notebook 32, three non-security datasets

Committed before notebook 32 runs. The authors know the results of notebooks 29
(planted benchmark on the three IDS datasets), 30, 31 and 31B (real family-arrival
drift). In 31B (row-level independence, 9 families) C1, C2, C3, C4 and C6 held at
family level; the circularity gap was significant for XGBoost only; C5 was not
significant. In 29, FSL-Net beat domain-SHAP on dependency drift (H7 failed in reverse)
and explanation shift did not beat KS on concept drift (H9 failed).

## 1. Purpose

Show that the findings are not specific to intrusion detection: the same planted
benchmark and the same reference-ranking design on public tabular data from other
fields.

## 2. Data

- HIGGS (OpenML 23512), MiniBooNE (OpenML 41150), Gas Sensor Array Drift (UCI 224,
  10 batches over 36 months, 128 features, 6 gases).
- Non-numeric and constant columns dropped; rows with missing values dropped; exact
  duplicate feature vectors collapsed to their first occurrence (counts logged).

## 3. Part A: planted benchmark (design of notebook 29, smaller grid)

- Pool: up to 40,000 rows per dataset (seed 42), z-scored on the pool. Features whose
  modal value exceeds 90% are never planted.
- 9 conditions: covariate_add (q = 0.10, 0.50; shift 1.0 sd), covariate_quantile
  (q = 0.10, 0.50; tau = 0.05, 0.30), dependency (q = 0.10, 0.50), concept. |S| = 10,
  K = 10, window 4,000 per side; 5 seeds (42, 1, 7, 13, 99).
- New: the planted set S comes from a seed that combines dataset, condition and
  replicate (100000*(dataset+1) + 1000*condition + seed), so every cell has its own S
  and its own random baseline. Pre and post windows share no row.
- Localizers as in notebook 29 (KS, conditional KS, FSL-Net, random; domain-SHAP,
  permutation domain importance, aux-SHAP, dual, SHAP-profile shift, explanation shift,
  for RF, XGBoost and MLP). MLP SHAP (permutation explainer) is seeded.
- Unit: dataset x condition x seed (135). Sensitivity: dataset x condition (27, seeds
  averaged). Holm over A1-A8 within each metric. Strict precision@10 primary, group
  precision (|Spearman| >= 0.90 groups) secondary.

Predictions (delta = first minus second; holds if delta > 0 and Holm p < 0.05):
- A1 covariate: KS > domain-SHAP (tree models)
- A2 dependency: domain-SHAP > KS
- A3 dependency: FSL-Net > KS
- A4 concept: aux-SHAP > KS
- A5 concept: dual vs aux-SHAP, predicted dual lower (reported as aux-SHAP minus dual)
- A6 covariate: FSL-Net vs KS, no direction predicted
- A7 dependency: FSL-Net > domain-SHAP (direction taken from notebook 29)
- A8 covariate: KS > explanation shift

## 4. Part B: real sensor drift (Gas Sensor Array Drift), 31B-style row independence

- Pre = batches 1-2; post = each of batches 3-10 (8 scenarios). Task label for aux and
  dual: gases 1-3 vs 4-6.
- 10% of pre rows (seed 2032) reserved for the z-score and the redundancy groups only.
- The other pre rows, and each post batch, are split into three disjoint parts:
  R_W, oracle, evaluation. Each oracle part is split again into training (70%) and SHAP
  holdout (30%). Assertions: no row index and no identical vector in two roles.
- R_W: Wasserstein distance per feature between R_W-pre and R_W-post samples of n_ref
  rows. R_SHAP_m: domain oracle of model m trained on oracle-train rows (n_ref per side),
  mean |SHAP| on oracle-holdout rows. n_ref = min(1,500, sizes of the four parts used);
  evaluation window = min(1,500, eval parts). Small batches (4, 5, 8) give windows under
  100 rows; they are kept and the window size is reported.
- Unit: post batch (8). Holm over B1-B5 and per-model gaps within each metric.

Predictions:
- B1 R_SHAP: domain-SHAP > KS (tree models)
- B2 R_W: KS > domain-SHAP (tree models)
- B3 circularity gap (trees) > 0; per-model gaps reported (predicted > 0)
- B4 R_W: FSL-Net vs KS, no direction predicted
- B5 R_W: dual vs domain-SHAP, no direction predicted
- B6 descriptive: R_W top-10 overlap between repeat samples at the largest n_ref

## 5. Reporting

Every test is reported whatever it shows. A failed prediction is reported as failed. If
the non-security results disagree with the IDS results, the paper says so and narrows
its claims. Resuming after a disconnect is not a deviation; any other change after this
commit is logged in the notebook and the paper.
