# Pre-registration: notebook 53, neural architectures and shift sizes

Committed before notebook 53 runs. The author knows the results of notebooks 29-34. In
notebook 33 KS beat domain-SHAP on covariate drift for every model class (dataset
level, NL-group precision: random forest +0.07 in 14 of 16 datasets, XGBoost +0.28, MLP
+0.18), at one shift size per covariate type (additive 1.0 sd, quantile tau 0.30). A
post hoc table from the planted benchmarks of notebooks 29, 32 and 33 (manuscript
appendix, recomputed by `supplementary_analyses.py`) found KS's lead shrinking at lower
prevalence and reversing at the weakest quantile shift (tau = 0.05, q = 0.10) in
notebook 32. A reviewer of the earlier submission asked for other neural architectures,
drift magnitudes and drift configurations.

## 1. Questions

1. Does KS's advantage over domain-SHAP on covariate drift hold when the domain
   classifier is a different neural architecture (MLP, ResNet, FT-Transformer)?
2. Does it hold at the weakest and at the strongest shifts, and does it change with
   shift size?

## 2. Design

- **Datasets, pools, twins and scoring: as in notebook 33** (PREREG_33 section 2): 16
  datasets, the same pool rules, 20 nonlinear twins, strict, Spearman-group and NL-group
  precision@10, twin and null-twin share.
- **Conditions (16):** covariate_add with shift 0.10, 0.25, 0.50 and 1.00 sd and
  covariate_quantile with tau 0.05 and 0.30, each at prevalence q = 0.10 and 0.50
  (12 covariate conditions); dependency at q = 0.10, 0.25, 0.50, 0.75. |S| = 10,
  K = 10, windows of 2,000 rows, one seed (42): 256 cells. The dataset, not the seed,
  is the unit, so a second seed would add cost without adding units.
- **Weakest tier:** additive 0.10 sd and quantile tau 0.05 (4 cells per dataset).
  **Strongest tier:** additive 1.00 sd and quantile tau 0.30 (4 cells; these are
  notebook 33's covariate conditions).
- **Independent planted sets:** seed = 500000*(dataset+1) + 1000*condition + 42.
- **Domain classifiers**, all trained on 70% of the 4,000 pooled rows with the split of
  `dmkd_lib.model_based`:
  - random forest and XGBoost as in notebooks 29-33; domain-SHAP = path-dependent
    TreeSHAP on 500 held-out rows;
  - MLP as in notebooks 29-33 (scikit-learn, 256-128-64);
  - ResNet (Gorishniy et al. 2021, default configuration: 2 residual blocks, width 192,
    hidden width 384, dropout 0.15 and 0, batch norm; AdamW, learning rate 1e-3, weight
    decay 1e-5);
  - FT-Transformer (Gorishniy et al. 2021, default configuration: 3 blocks, token size
    192, 8 heads, attention dropout 0.2, ReGLU feed-forward of hidden size 256 with
    dropout 0.1, pre-norm, [CLS] token; AdamW, learning rate 1e-4, weight decay 1e-5).
  - ResNet and FT-Transformer: batch 256, at most 100 epochs, early stopping on the
    log-loss of a stratified 20% validation split of the training rows (patience 16,
    best weights restored); half-precision only for predictions on a GPU.
  - For the three neural models: domain-SHAP = seeded permutation SHAP (100 held-out
    rows, 100 background training rows, 2d+1 evaluations), and Integrated Gradients of
    the class-1 probability on the same 100 rows (256-step midpoint rule, baseline =
    mean of the pre-window training rows; completeness gap logged). Notebook 33 used 150
    rows for the MLP; 100 rows for every neural model keeps the three comparable and the
    FT-Transformer affordable.
- **Label-free localizers:** KS, conditional KS, FSL-Net, random.
- Training epochs, domain accuracy and run time are logged per cell. Seeds are fixed,
  but GPU training is not bit-for-bit reproducible, so a rerun can differ slightly in
  the neural rows; a resumed run recomputes only unfinished cells.

## 3. Unit of analysis, floor and power (simulation run before this commit)

- **Unit = dataset (16 units).** Exact two-sided Wilcoxon signed-rank test on dataset
  means (exact null with tied ranks, zeros dropped), exact-inversion CI, Holm over the 5
  primary tests. Floor 2/2^16 = 3.1e-5, times 5 = 1.5e-4; leaving one dataset out
  3.1e-4. The notebook stops if the floor is not below 0.01.
- **Power** (`50_power_simulation.py`, 2,000 runs per setting, within-dataset cell sd
  0.198, differences on the 1/10 grid): the dataset-level test rejects a true null 4-6%
  of the time at nominal 5%; a cell-level test 16-42% (12 cells) and 7-19% (4 cells).
  Minimum detectable mean difference at alpha 0.05/5:

  | tau (between-dataset sd) | T1-T3 (12 cells): 80% | 90% | T4, T5 (4 cells): 80% | 90% |
  |---|---|---|---|---|
  | 0.06 | 0.09 | 0.10 | 0.12 | 0.13 |
  | 0.11 | 0.13 | 0.14 | 0.15 | 0.17 |
  | 0.18 | 0.19 | 0.21 | 0.20 | 0.23 |

  Notebook 33's MLP effect (+0.18, dataset sd about 0.10) is detectable for T1-T3. For
  T4 a lead below about 0.15 may be missed: a non-significant T4 means "not detected",
  and the shift-size curves (section 4) are reported in full either way.

## 4. Tests

Primary metric: NL-group precision. delta = first minus second; a prediction holds if
delta > 0 and Holm p < 0.05 at the dataset level. "Trees" = random forest and XGBoost,
averaged within a cell.

Primary (confirmatory, Holm over 5):
- **T1** covariate drift (12 conditions): KS > domain-SHAP, MLP
- **T2** covariate drift: KS > domain-SHAP, ResNet
- **T3** covariate drift: KS > domain-SHAP, FT-Transformer
- **T4** weakest covariate shifts: KS > domain-SHAP (trees)
- **T5** strongest covariate shifts: KS > domain-SHAP (trees; replicates notebook 33's P1
  with new planted sets)

Exploratory (Holm over 9):
- U1-U3 dependency drift: domain-SHAP > KS, for MLP, ResNet, FT-Transformer
- U4-U6 covariate drift: KS > Integrated Gradients, for MLP, ResNet, FT-Transformer
- U7 dependency drift: domain-SHAP > KS (trees; replicates notebook 33's P2)
- U8 KS's lead over domain-SHAP is larger at the strongest than at the weakest shifts
  (trees; per dataset, strongest-tier mean difference minus weakest-tier mean difference)
- U9 weakest covariate shifts: KS > domain-SHAP (neural models averaged)

Robustness for every primary test: leave one dataset out (16 reruns, Holm within each),
number of datasets with the predicted direction, strict and Spearman-group precision, and
a cell-level test labelled as assuming independent cells. Descriptive: NL-group
precision of KS, FSL-Net, domain-SHAP and IG per condition and model family (shift-size
curves, mean, sd and count over datasets), domain accuracy per model, IG completeness
gap.

## 5. Reporting

All tests are reported whatever they show, with n_units, nonzero units, the floor and
the CI. Failed predictions are reported as failed. If T4 fails or reverses, the
manuscript states that KS's covariate advantage depends on shift size and reports the
curves; if T1-T3 disagree, the manuscript reports the claim per architecture. The
limitations "one MLP architecture" and "one shift size" are replaced by these results.
Resuming after a disconnect is not a deviation; any other change after this commit is
logged in the notebook and the paper.
