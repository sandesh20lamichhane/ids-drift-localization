# Pre-registration: notebook 52, gradient and conditional attributions

Committed before notebook 52 runs. The author knows the results of notebooks 29-34. In
notebook 33 (16 datasets, dataset as the unit, NL-group precision) KS beat domain-SHAP
on covariate drift (+0.17, Holm 0.0013, 16 of 16 datasets; MLP alone +0.18) and
domain-SHAP beat KS on dependency drift only narrowly (+0.06, Holm 0.041, 12 of 16, not
robust to leaving one dataset out). A reviewer of the earlier submission noted that only
TreeSHAP and permutation SHAP were tested, not Integrated Gradients or conditional
Shapley values.

## 1. Question

Do the planted-drift conclusions (KS ahead of the domain classifier's attribution on
covariate drift; the attribution ahead of KS on dependency drift) depend on how the
domain classifier is explained? The classifier stays fixed within a cell; only the
attribution method changes.

## 2. Design

- **Datasets, pools, twins and scoring: as in notebook 33** (PREREG_33 section 2): the
  same 16 datasets and pool rules, the same 20 nonlinear twins (10 of planted features,
  10 of non-planted ones), strict, Spearman-group and NL-group precision@10, twin share
  and null-twin share.
- **Conditions (8):** covariate_add (q = 0.10, 0.50; 1.0 sd), covariate_quantile
  (q = 0.10, 0.50; tau = 0.30), dependency (q = 0.10, 0.25, 0.50, 0.75). |S| = 10,
  K = 10, windows of 2,000 rows. Seeds 42 and 1: 256 cells.
- **Independent planted sets:** seed = 300000*(dataset+1) + 1000*condition + seed, so
  every cell has its own planted set, distinct from notebook 33's.
- **Domain classifiers:** XGBoost and the MLP of notebooks 29-33 (`dmkd_lib.make_model`),
  trained on 70% of the 4,000 pooled rows exactly as `dmkd_lib.model_based` does (same
  split, seed and row draws), so domain-SHAP and permutation importance are the
  localizers of notebook 33.
- **Attributions of that one classifier** (each turned into a feature score by the mean
  absolute attribution, then normalized):

  | name | method | model | rows |
  |---|---|---|---|
  | domain_shap | path-dependent TreeSHAP / seeded permutation SHAP (100 background rows) | XGBoost / MLP | 500 / 150 held-out rows |
  | tree_shap_interventional | interventional TreeSHAP, 100 background training rows | XGBoost | the same 500 rows |
  | ig | Integrated Gradients of the class-1 probability, exact float64 copy of the fitted MLP, 256-step midpoint rule, baseline = mean of the pre-window training rows; completeness gap logged | MLP | the same 150 rows |
  | cond_shap | conditional Shapley values, v(S) = E[f(X) given X_S] under a Gaussian copula fitted on the training rows (empirical margins, normal scores, correlation shrunk 5% toward identity; Aas, Jullum and Loland 2021), 8 antithetic permutations, 16 Monte Carlo draws per value | both | 100 held-out rows |
  | perm_domain | permutation importance (accuracy drop), 3 repeats | both | 1,200 held-out rows |
  | cond_perm | conditional permutation importance: x_j redrawn from the same copula given the other features, 3 repeats, negative values set to 0 | both | the same 1,200 rows |

- **Label-free localizers:** KS, conditional KS, FSL-Net, random (as in notebook 33).
- **Agreement** between every pair of attributions of the same classifier (Spearman
  correlation of the scores, top-10 overlap) is saved for description.
- The new methods were checked before this commit (`test_ext.py`): the exact test and CI
  reproduce analysis 34; copula conditional means and variances are correct; conditional
  Shapley values match exact enumeration on a 3-feature Gaussian example and satisfy
  efficiency; the torch copy of the MLP matches scikit-learn to 1e-7; IG completeness
  gap below 0.02.

## 3. Unit of analysis, floor and power (simulation run before this commit)

- **Unit = dataset (16 units):** one mean difference per dataset over its 8 cells of the
  drift type (4 conditions x 2 seeds). Exact two-sided Wilcoxon signed-rank test (exact
  null with tied ranks, zeros dropped), exact-inversion CI, Holm over the 4 primary
  tests. Floor 2/2^16 = 3.1e-5, times 4 = 1.2e-4; leaving one dataset out 2.4e-4. The
  notebook stops if the floor is not below 0.01.
- **Power** (`50_power_simulation.py`, 2,000 runs per setting, within-dataset cell sd
  0.198 from notebook 33's dependency arm, differences on the 1/10 grid): the
  dataset-level test rejects a true null 4-6% of the time at nominal 5%; a cell-level
  test 11-33%. Minimum detectable mean difference at alpha 0.05/4:

  | tau (between-dataset sd) | 80% power | 90% power |
  |---|---|---|
  | 0.06 (notebook 33, covariate) | 0.09 | 0.10 |
  | 0.11 (notebook 33, dependency) | 0.13 | 0.14 |
  | 0.18 | 0.20 | 0.22 |

  A covariate effect the size of notebook 33's (+0.17) is detectable. A dependency
  effect the size of notebook 33's (+0.06) is **below** the detectable size: A3 and A4
  can confirm a larger advantage of gradient or conditional attributions, but a
  non-significant result there means "not detected", not "no advantage".

## 4. Tests

Primary metric: NL-group precision (as in notebook 33). delta = first minus second; a
prediction holds if delta > 0 and Holm p < 0.05 at the dataset level. Where two models
are named, the method's score is averaged over them within a cell first.

Primary (confirmatory, Holm over 4):
- **A1** covariate drift: KS > Integrated Gradients (MLP)
- **A2** covariate drift: KS > conditional SHAP (XGBoost and MLP)
- **A3** dependency drift: Integrated Gradients (MLP) > KS
- **A4** dependency drift: conditional SHAP (XGBoost and MLP) > KS

Exploratory (Holm over 8):
- B1 covariate: KS > conditional permutation importance
- B2 dependency: conditional permutation importance > KS
- B3 covariate: IG vs permutation SHAP (MLP; no direction predicted)
- B4 dependency: IG vs permutation SHAP (MLP; no direction predicted)
- B5 covariate: conditional vs marginal SHAP (no direction predicted)
- B6 dependency: conditional vs marginal SHAP (no direction predicted)
- B7 covariate: interventional vs path-dependent TreeSHAP (XGBoost; no direction predicted)
- B8 covariate: conditional SHAP gains more from NL grouping than marginal SHAP,
  i.e. [NL-group - strict precision] of cond_shap > that of domain_shap (conditional
  values spread credit to dependent features)

For tests without a predicted direction, the two-sided p is reported and no direction is
claimed beyond the sign of the estimate.

Robustness for every primary test: leave one dataset out (16 reruns, Holm within each),
number of datasets with the predicted direction, strict and Spearman-group precision, and
a cell-level test labelled as assuming independent cells (anticonservative per the
simulation; never used to claim a result). Descriptive: mean scores per drift type,
model and method; method agreement; IG completeness gap; domain accuracy.

## 5. Reporting

All tests are reported whatever they show, with n_units, nonzero units, the floor and
the CI. Failed predictions are reported as failed. The manuscript's limitation "only
TreeSHAP and permutation SHAP were evaluated" is replaced by these results. Resuming
after a disconnect is not a deviation; any other change after this commit is logged in
the notebook and the paper.
