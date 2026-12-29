# Notebook 55 implementation choices (29 Dec 2026)

**Committed with the notebook 55 code on 29 Dec 2026, before any notebook 55 study samples were drawn.** Before this
commit the notebook was run only on synthetic data, to test it (section "Tests before this commit" below).
PREREG_55 is unchanged: the joint freeze remains commit `f7153717512b012fbc9c3b6e0510debbbef50b11`. This note lists
the points that the frozen plan leaves open and how `update_code/55_reference_accuracy.ipynb` settles them. None of
them uses any result of notebooks 52-55. Notebook 55 records the freeze hash and the implementation commit in its run
metadata. Drafted with AI assistance; Sandesh reviewed it before the commit and asked for the correction in point 2. Blinding: on 29 Dec 2026 at 06:46 UTC, Sandesh confirmed that they had not read any result of notebooks 52 or 53 (53 had finished, 52 was still running) and would not until notebooks 54 and 55 were committed; the code here was also written and tested without opening those results.

## Data and parts

1. **Pool.** Notebook 33's loaders and `load_pool` steps, unchanged up to the sampled pool (finite numeric columns,
   exact duplicates removed, up to 40,000 rows with seed 42, columns constant in the pool dropped). Then the 10%
   reserve: floor(0.10 x pool rows) rows drawn with `default_rng(2055)`.
2. **Columns constant in the reserve.** A constant reserve gives no positive scale estimate for that feature, so such
   columns are excluded before scaling, and their names and counts are logged (the pool log gives the counts for
   every dataset; `55_reserve_constant_columns.csv` lists each excluded column and is created at the first exclusion). Constancy in the reserve alone does not determine planting eligibility in the full pool: a column can be
   constant in the random 10% reserve and vary in the other 90%. For each excluded column the notebook therefore
   reports its modal share in the whole sampled pool before removal, with numerator and denominator, and flags it
   when 10 x modal count <= 9 x pool rows (share at most 90%, compared exactly in integers). The pre-removal share is a
   diagnostic (deduplication can change the denominator); the planting rule uses the final deduplicated pool of
   retained features. Flagged exclusions are reported as a preprocessing limitation, and the same reserve draw is
   kept. Constancy is tested exactly (largest value equals smallest), because a floating-point standard deviation of
   identical values such as 0.1 can be a tiny positive number instead of zero. The diagnostic draws no random numbers
   and changes no retained column.
3. **Order for the second deduplication.** Reserve rows are placed first before the duplicates created by float32
   scaling are removed, so a repeated scaled vector keeps its reserve copy and the reserve is never reduced in favour
   of a sampled row. Rows removed at this step are counted.
4. **Plantable features.** Notebook 33's rule (modal value at most 90%), computed on the whole deduplicated pool as in
   notebook 33.
5. **Groups and affected set.** Notebook 33's NL groups (Spearman |rho| >= 0.90 united with NMI >= 0.50 on 20
   quantile bins) and the affected-set Spearman correlations are computed on all reserve rows. A constant column
   would become its own group (notebook 51's handling); after point 2 none can occur.
6. **Random streams.** `SeedSequence(plant seed).spawn(5)` gives five independent streams, in this order: S, row
   allocation, reference-post, holdout-post and evaluation-post interventions. Within a post part the hit mask is
   drawn first, then (dependency only) the cycle order.
7. **Parts.** One permutation of the non-reserve rows is cut, in order, into reference pre and post, holdout pre and
   post, evaluation pre and post. Each part is then sorted by row index; that sorted order is the "fixed row order"
   used by the hit mask, the half split and the saved row indices.
8. **Concept cells.** No feature changes and no labels (no reference or localizer uses labels). The four flip rates
   are recorded; they differ only through the plant seed.

## References, localizers and stability

9. **References.** Each domain classifier is trained on all reference rows (pre vs post; the holdout parts are
   separate, so no internal split), with notebook 29-33 settings (RF from `phase1_06_metadata.json`, XGBoost from
   `dmkd_lib.make_model`) and the replicate's seed (42 or 1). R_SHAP = mean |TreeSHAP| on all holdout rows; R_PI =
   `sklearn.inspection.permutation_importance` on the holdout rows, ROC AUC, 10 repeats, `random_state` = the
   replicate's seed, not clipped. R_COND = `dmkd_lib.cond_ks_scores` with the replicate's seed. No speed
   changes: every model, explainer and permutation runs serially with the library code (`dmkd_lib.shap_matrix`,
   scikit-learn defaults), as in notebooks 29-33.
10. **Localizers.** `dmkd_lib.label_free` (KS, conditional KS, random, FSL-Net) and the domain-classifier part of
    `dmkd_lib.model_based`, line for line, with notebook 33's settings (500 SHAP rows, 1,200 permutation rows,
    3 repeats); the task models are not run.
11. **Half-sample split.** Each of the four reference and holdout samples is split by positions in its fixed row
    order, with a fresh `default_rng(55)` permutation per sample; the first ceil(n/2) positions form half A.
    Covariate and concept halves are the manipulated sample restricted to the half (the interventions act row by
    row). Dependency halves re-apply the cycle within the half to the originally selected hits, in their original
    cycle order; a half with fewer than two hits is left unchanged and counted. The marginal assertion runs on every
    half as well.

## Scoring and analysis

12. **Ties.** All verdicts use integer hit counts. Against a reference, a localizer's hits are the overlap of the
    two top-10 sets; the group version counts the localizer's top-10 features that share an NL group with a feature
    of the reference's top 10. Equal scores keep the original column order (stable sort).
13. **"Holds".** A directional test holds if Holm p < 0.05 and the Hodges-Lehmann estimate has the predicted sign (as
    in notebook 54); a significant opposite estimate is reported as the reverse ordering.
14. **Negative control outcomes.** Passes if the exact 95% interval lies within [-0.10, +0.10]; fails if it lies
    entirely outside; otherwise inconclusive. Both non-passing outcomes are flagged wherever that reference's results
    are reported. Localizers' excesses are shown descriptively.
15. **Robustness families.** Holm is applied within each robustness variant over the tests it contains (group
    precision: P1-P4; ties counted as wrong: P3-P4; chance adjustment and recall@20: P1-P2). Leave-one-dataset-out
    reruns use Holm over 4 within each rerun. The cell-level test reports the exact p only (no interval) and is
    labelled as assuming independent cells.
16. **Versions and resuming.** Runtime-provided versions with notebook 33's install steps, recorded before anything
    is fitted; imported versions must equal installed ones; a resumed session with other versions stops. A resumed
    run also checks each dataset's pool, reserve and groups against the fingerprint saved at its first build.

## Tests before this commit (synthetic data only)

All 384 cells were run three times on synthetic versions of the 16 datasets. The last run used exactly the code
committed here (serial throughout, with the reserve diagnostic of point 2); it matched the first run in every result
row and in all 21,248 saved arrays (largest difference 0.0); the pool log only gained its new count column. Every saved precision and every overlap with a reference or between split halves was
recomputed from the saved score vectors, and P1 and P4 were recomputed separately from the raw files. Resume tests:
interrupted cells rebuilt with identical rows; a finished marker without rows runs that cell again; a resumed session
with other package versions stops; a pool that differs from its first build stops. A dependency intervention that
changes a marginal is stopped by the fixed assertion, its diagnostics are saved and the cell is not marked finished.
The reserve rule of point 2 has its own test: a column constant in a ten-row reserve with a full-pool modal share of
exactly 90% is excluded and flagged; at 91% it is excluded without a flag; a constant value of 0.1 is excluded; and the
reserve, sampled rows, retained columns and plantable set equal those of the same pool without that column; the table of excluded columns and its printed
report were checked with one flagged and one unflagged column. The exact
signed-rank test, Hodges-Lehmann estimate, exact-inversion interval and Holm adjustment were checked against SciPy,
full enumeration and a fine inversion grid. Every model, explainer and permutation runs serially with the library code.
