# Pre-registration: notebook 30, real family-arrival drift and reference rankings

Committed before notebook 30 runs. The authors know the published results on
these datasets (prevalence 0.5, three seeds, Wasserstein anchor of 4,000 flows)
and the results of notebook 29. New here: prevalence 0.10, five seeds, FSL-Net,
explanation shift and SHAP-profile shift on real drift, an explanation reference
from a larger oracle, group scoring, and the convergence check of the marginal
reference.

## 1. Question

On real drift there is no planted truth. Which localizer appears best depends on
the reference ranking. We measure that dependence (modality circularity) in both
directions and check how stable the marginal reference itself is.

## 2. Design (fixed)

- Datasets and families: UNSW-NB15 and CICIDS2017 (three largest attack families with
  at least 3,000 flows, as in notebooks 13 and 14); CSE-CIC-IDS2018 arms DoS, DDoS,
  Infiltration, Bot (as in notebook 25). Pools and z-scoring as in those notebooks.
- Drift: pre = baseline mixture without family H; post = baseline plus H at
  prevalence p in {0.10, 0.50}. Windows of 4,000 flows; seeds {42, 1, 7, 13, 99}.
- Reference rankings, on reserved random streams:
  - R_W: per-feature Wasserstein-1 between standardized marginals on fresh anchor
    windows; primary anchor 4,000 flows (the published size).
  - R_SHAP: mean |SHAP| of a domain oracle (same model class as the localizer) trained
    on 8,000 + 8,000 fresh flows. Label-free localizers are scored against each model's
    R_SHAP and averaged.
- Convergence: R_W recomputed at 1k, 2k, 4k, 8k, 16k flows (sizes the family can
  supply), three replicates each; top-10 overlap with the first replicate at the
  largest feasible size.
- Localizers, models, SHAP sample sizes, k = 10 and group definition (|Spearman| >= 0.90)
  exactly as in notebook 29.

## 3. Unit of analysis

Unit = dataset x family x prevalence x seed. Within a unit each method is averaged
over model classes (and, for label-free methods against R_SHAP, over oracles), so
KS enters once. Wilcoxon signed-rank, Hodges-Lehmann interval from the exact
Wilcoxon inversion, Holm across the six tests per metric. Strict precision is
primary; group precision secondary.

## 4. Predictions

| ID | Reference | Comparison | Predicted |
|---|---|---|---|
| C1 | R_SHAP | domain-SHAP vs KS (tree models) | domain-SHAP higher |
| C2 | R_W | KS vs domain-SHAP (tree models) | KS higher |
| C3 | both | circularity gap: (domain-SHAP minus KS under R_SHAP) minus (same under R_W), trees | positive |
| C4 | R_W | FSL-Net vs KS | no direction predicted; two-sided |
| C5 | R_W | dual vs domain-SHAP | dual not higher (holds unless dual significantly higher) |
| C6 | R_W | KS vs explanation shift | KS higher |
| C7 | - | mean top-10 overlap of R_W at 4,000 flows with the largest anchor | at least 0.80 (descriptive threshold, no test) |

C1 and C2 together are the circularity claim: each reference favours the method of
its own modality. Neither is read as evidence that one method is correct on real
drift; the planted benchmark (notebook 29) answers that.

## 5. Exploratory

Prevalence effects; per-family results; MLP versus tree models; the R_W convergence
curve by dataset; group-level scores.

## 6. Deviations

Logged in the notebook and paper with reasons. Resuming after a Colab disconnect is
not a deviation.
