# Pre-registration: notebook 31, disjoint reference and evaluation rows

Committed before notebook 31 runs. The authors know the results of notebook 30,
including that the reference-ranking reversal is strong for XGBoost, partial for
the MLP and weak for random forest, and that the references and the evaluation
windows of notebook 30 could share rows.

## 1. Question

Does the modality-circularity result of notebook 30 survive when no row used to
build a reference can appear in an evaluated window, both references have the
same size, and the oracle's SHAP values are computed on rows it was not trained on?

## 2. Design (fixed)

As notebook 30 (datasets, families, prevalences 0.10 and 0.50, seeds
{42, 1, 7, 13, 99}, models, localizers, k = 10, group threshold 0.90), except:

- For each attack family H, the baseline rows (benign plus other families) and the
  H rows are each split once, with seed 2031, into three disjoint thirds: reference
  part (R_W), oracle part (R_SHAP), evaluation part (windows).
- Matched size: N_REF = min(8,000, largest window the reference part can supply,
  largest window the oracle part can supply) flows per window, used by both R_W and
  the oracle. Evaluation windows are 4,000 flows, or fewer if the evaluation part
  cannot supply them at prevalence p (logged in 31_reference_sizes.csv).
- Oracle trained on a random 70% of its rows; SHAP evaluated on the held-out 30%.
- R_W convergence: anchor sizes 500, 1k, 2k, 4k, 8k flows up to N_REF, three
  replicates, overlap with the first replicate at N_REF.

## 3. Unit of analysis

Primary unit: the attack family (10 units: 3 UNSW-NB15, 3 CICIDS2017, 4 CSE-CIC-IDS2018);
each method is averaged over prevalences, seeds and model classes within a family
(label-free methods against R_SHAP averaged over the relevant oracles). Wilcoxon
signed-rank, Hodges-Lehmann interval from the exact Wilcoxon inversion, Holm within
each test family. Sensitivity: the same tests with family x prevalence (20) and
family x prevalence x seed (100) units. Strict precision primary, group secondary.

## 4. Predictions

Pooled over tree models (Holm over C1-C6):

| ID | Reference | Comparison | Predicted |
|---|---|---|---|
| C1 | R_SHAP | domain-SHAP vs KS (trees) | domain-SHAP higher |
| C2 | R_W | KS vs domain-SHAP (trees) | KS higher |
| C3 | both | circularity gap (trees) | positive |
| C4 | R_W | FSL-Net vs KS | no direction; two-sided |
| C5 | R_W | dual vs domain-SHAP | dual not higher |
| C6 | R_W | KS vs explanation shift | KS higher |

Per oracle model (Holm over the nine):

| ID | Predicted |
|---|---|
| C1-xgb, C2-xgb, C3-xgb | as C1-C3 (domain-SHAP higher under R_SHAP; KS higher under R_W; gap positive) |
| C1-mlp, C3-mlp | domain-SHAP higher under R_SHAP; gap positive |
| C2-mlp | no direction predicted (tie in notebook 30) |
| C1-rf | no direction predicted (weak in notebook 30) |
| C2-rf, C3-rf | KS higher under R_W; gap positive |

C7 (descriptive): mean top-10 overlap of R_W at 4,000 flows with R_W at N_REF is
at least 0.80; the number of settings below 0.80 is reported.

## 5. Interpretation rule

If C1-C3 hold here, the circularity claim stands with disjoint rows. If C1 or C3 fails
here but held in notebook 30, the paper reports that the notebook 30 effect was
inflated by shared rows.

## 6. Deviations

Logged in the notebook and the paper. Resuming after a disconnect is not a deviation.
