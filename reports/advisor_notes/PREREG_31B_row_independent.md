# Pre-registration: notebook 31B, row-level independence everywhere

Committed before notebook 31B runs. The authors know the results of notebooks 30
and 31: the circularity gap was +0.33 (notebook 30) and +0.27 (notebook 31, Holm
p = 0.016 at family level); C2 (KS ahead under the Wasserstein reference) failed at
family level in notebook 31; the random forest gap was not significant after Holm
(0.068); under group precision C1 was not significant (0.25) while C3 was (0.035).

## 1. Why a third version

Notebook 31 kept the reference, oracle and evaluation parts apart, but within a part
the same original record could enter both the oracle's training rows and its SHAP
holdout, or both the pre and the post window; and the z-score was fitted on the whole
pool, evaluation rows included. 31B closes these paths.

## 2. Design changes against notebook 31 (everything else identical)

- Exact duplicate feature vectors are collapsed to their first occurrence before any
  other step (counts and label conflicts logged).
- A random 10% of rows (seed 2032) is reserved for fitting the z-score and used for
  nothing else, except the redundancy groups (computed on those rows only).
- Per family, the remaining baseline rows are split into eight roles and the attack rows
  into four: R_W-pre, R_W-post, oracle-train-pre, oracle-train-post, oracle-holdout-pre,
  oracle-holdout-post, eval-pre, eval-post (baseline); R_W, oracle-train,
  oracle-holdout, eval (attack). Every sample draws only from its own role. Assertions
  check that no row index and no identical vector appears in two roles, and that the
  pre and post side of every window share no row.
- The oracle is trained on all of its training-role sample (N_REF pre + N_REF post) and
  its SHAP is computed on a separate holdout sample (up to 800 rows).
- Row indices of every role and every sampled window are saved.

## 3. Tests

Identical to PREREG_31 (C1-C6 pooled over tree models, per-model C1-C3, C7 descriptive;
family as the primary unit, family x prevalence and family x prevalence x seed as
sensitivity; strict precision primary, group precision secondary). Predicted
directions are unchanged from PREREG_31, including "no direction" for C1-rf and
C2-mlp. C2 keeps its predicted direction (KS higher) even though it failed in
notebook 31.

## 4. How the three versions are reported, whatever 31B shows

- 31B is the primary real-drift analysis in the paper, because it is the only version
  with row-level independence.
- Notebooks 30 and 31 are reported in a table beside 31B (same tests, same units) as
  earlier versions with weaker separation, with the reason each was superseded.
- If an effect holds in 30 or 31 but not in 31B, the paper says the earlier result was
  not robust to row-level separation and does not claim it.
- If 31B is stronger than 31, the paper still reports 31's weaker numbers in that table.

## 5. Deviations

Logged in the notebook and the paper. Resuming after a disconnect is not a deviation.
