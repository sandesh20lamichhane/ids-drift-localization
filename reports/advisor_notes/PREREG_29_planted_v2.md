# Pre-registration: notebook 29, planted-drift benchmark v2

Commit this file to `reports/advisor_notes/` before running any cell after the
hash cell of `29_planted_benchmark_v2.ipynb`, and paste the commit hash there.
Results of notebook 28 are known to the authors; this benchmark adds methods,
drift types and scoring rules, and its predictions are fixed below before any
of the new conditions are run.

## 1. Question

On real flow vectors with a planted drifted set S, which localizer recovers S,
under which drift type? Targets (paper Sec. 3.1): covariate arms plant the
marginal drift set; dependency arms plant a conditional drift set with no
marginal change; concept arms move P(y|x) only.

## 2. Design (fixed)

- Datasets: CICIDS2017 (corrected), UNSW-NB15, CSE-CIC-IDS2018 (corrected); pools of
  40,000 z-scored rows; features with modal share > 0.90 are never planted.
- Windows of 4,000 rows; |S| = 10; precision@10; seeds {42, 1, 7, 13, 99}.
- Arms (14 conditions): covariate_add with +1.0 SD at q in {0.05, 0.10, 0.25, 0.50};
  covariate_quantile (CDF step tau, values stay observed values) with q in
  {0.10, 0.50} x tau in {0.05, 0.15, 0.30}; dependency (S-block copied from donor
  rows) at q in {0.10, 0.25, 0.50}; concept (label rule moves to S).
- Models: random forest (paper hyperparameters), XGBoost (300 trees, depth 6), MLP
  (256-128-64). SHAP sample 800 rows for trees, 300 for the MLP (permutation SHAP).
- Localizers. Label-free, computed once per window pair: KS, conditional KS
  (ridge residuals), FSL-Net (pre-trained, no fine-tuning), random. Model-based,
  per model: domain-SHAP, permutation domain importance, aux-SHAP, dual-SHAP,
  one-model SHAP-profile shift, explanation shift (logistic regression on
  standardized SHAP vectors of the frozen model, scored by |coefficient|).
- Scoring: strict precision@10 (primary) and group precision@10 (secondary):
  redundancy groups = average-linkage clusters at |Spearman| >= 0.90 on 5,000
  pool rows.

## 3. Unit of analysis

One unit = dataset x arm x q x magnitude x seed. Within a unit each method is
averaged over model classes before differencing, so label-free scores enter
once. Paired Wilcoxon signed-rank test; Hodges-Lehmann 95% interval from the
exact Wilcoxon inversion; Holm correction across the ten tests, separately for
each metric. A prediction holds if Holm-adjusted p < 0.05 in the stated
direction.

## 4. Predictions

| ID | Arm | Comparison | Predicted direction |
|---|---|---|---|
| H1 | covariate (both kinds), trees | KS vs domain-SHAP | KS higher |
| H2 | dependency | domain-SHAP vs KS | domain-SHAP higher |
| H3 | dependency | conditional KS vs KS | conditional KS higher |
| H4 | concept | aux-SHAP vs KS | aux-SHAP higher |
| H5 | concept | dual vs aux-SHAP | dual not higher (one-sided: dual lower or equal; holds unless dual is significantly higher) |
| H6 | covariate | FSL-Net vs KS | no prediction of direction; two-sided test reported |
| H7 | dependency | domain-SHAP vs FSL-Net | domain-SHAP higher |
| H8 | covariate | KS vs explanation shift | KS higher |
| H9 | concept | explanation shift vs KS | explanation shift higher |
| H10 | dependency | permutation domain vs domain-SHAP | no difference (holds unless Holm p < 0.05 either way) |

H5 replaces the pooled P5 of notebook 28, which pooled arms where aux-SHAP is
blind by construction; that pooling is reported as a design flaw of the earlier
pre-registration.

## 5. Exploratory (not confirmatory)

Effects of q and tau on each localizer; group-level metrics; per-dataset and
per-model breakdowns; domain-classifier accuracy as a drift-strength covariate.

## 6. Deviations

Any change after the commit is logged in the notebook and the paper with its
reason. Colab disconnects resume from the checkpoint CSV and are not deviations.
