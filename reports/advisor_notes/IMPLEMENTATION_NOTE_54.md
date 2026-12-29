# Notebook 54 implementation clarification (29 Dec 2026)

**Dated clarification, committed with the notebook 54 code on 29 Dec 2026, before any notebook 54 model was fitted
on study data.** Before this commit the notebook was run only on synthetic data, to test it (section "Tests before
this commit" below). Provided by Sandesh (29 Dec 2026, 04:01 UTC), drafted with AI assistance. It does not change
the frozen design: the joint freeze of PREREG_54 and PREREG_55 remains commit
`f7153717512b012fbc9c3b6e0510debbbef50b11` and the section 2.5 addendum remains commit
`ed6ed8d68031582c8d5dc3a127447649dcafdd7e`. Notebook 54 records both, and the implementation commit, in its run
metadata. Blinding: on 29 Dec 2026 at 06:46 UTC, Sandesh confirmed that they had not read any result of notebooks 52 or 53 (53 had finished, 52 was still running) and would not until notebooks 54 and 55 were committed; the code here was also written and tested without opening those results.

The joint freeze remains `f715371` and the [section 2.5 addendum](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/ed6ed8d68031582c8d5dc3a127447649dcafdd7e/reports/advisor_notes/PREREG_54_independent_references.md#L190-L228) remains `ed6ed8d`. Record both full commit identifiers and the code commit in the run metadata.

## Environment

The saved warning paths establish Python 3.13. NumPy 2.4.6 and SciPy 1.16.3 are consistent with those warnings and the following day's metadata. The warning locations also match [NumPy 2.4.5](https://github.com/numpy/numpy/blob/v2.4.5/numpy/lib/_function_base_impl.py#L3023-L3024) and [SciPy 1.16.2](https://github.com/scipy/scipy/blob/v1.16.2/scipy/stats/_axis_nan_policy.py#L579). The historical patch versions remain uncertain. Later environment records provide indirect evidence for the other packages. The unpinned installation command does not identify the SHAP or XGBoost versions used in 31B.

For each unresolved version, use the runtime-provided version under addendum point 4. Record the Python version, full pip list, versions actually imported and any installation steps before fitting. Keep one environment throughout. Do not change versions in response to reproduction results.

## Wasserstein reconstruction and decision rules

Check every saved row assignment exactly. Reconstruct the Wasserstein draws from the saved role pools by resetting seed 777 per family and prevalence, iterating through the sorted feasible sizes including n_ref, drawing three times per size and taking the first draw at n_ref. Save the reconstructed indices and feature rankings. The original draw indices and top-ten lists are unavailable for direct comparison. Agreement with recorded diagnostics cannot establish their identity.

The 18 settings in 31B_reference_sizes.csv imply 231 expected overlap rows, excluding the self-comparison in each setting. The original 31B_raw.csv has 90 KS rows against R_W. Check the complete keyed tables, including missing, duplicate and unexpected keys, and compare their values. These counts are expectations for the replay, not a claim that it has passed.

If a Tier 1 record differs, stop before new testing and document the discrepancy. Identify unavailable records explicitly. If Tier 1 passes but any Tier 2 precision cell differs beyond 1e-9, finish the planned comparisons using notebook 54 on both sides and report the entire experiment descriptively. Do not retry with different package versions.

## Checks made before this commit

- The warning lines in 31B's saved output (`numpy/lib/_function_base_impl.py:3023-3024`,
  `scipy/stats/_axis_nan_policy.py:579`) are in byte-identical files in NumPy 2.4.5 and 2.4.6 and in SciPy 1.16.2 and
  1.16.3 (compared from the PyPI wheels). The patch versions therefore stay unresolved, as stated above.
- 31B_reference_sizes.csv has 18 settings; their n_ref values imply 231 convergence-overlap records, and
  31B_rw_convergence.csv has 231 rows. 31B_raw.csv has 90 KS rows against R_W (18 settings x 5 seeds).
- 31B_raw.csv holds the complete Tier 2 set: 900 unique records (18 settings x 5 seeds x 10 comparisons), no missing
  or duplicate keys, each with a strict and a group precision (1,800 values): KS against R_W 90; KS against each of
  R_SHAP_rf, R_SHAP_xgb and R_SHAP_mlp 270; domain-SHAP of RF, XGBoost and MLP against R_W 270; domain-SHAP against
  its own model's R_SHAP 270. Sandesh's independent count of the saved table gives the same numbers.
- Evidence, confirmed versus inferred: Python 3.13 confirmed (31B's warning paths); NumPy 2.4.6 and SciPy 1.16.3
  strong indirect evidence (warning lines; notebook 34's run metadata of 26 Dec 2026); pandas 2.2.3,
  scikit-learn 1.6.1, XGBoost 3.4.1 and SHAP 0.54.1 indirect evidence (environment records of 26-28 Dec 2026 from the
  same Colab account); FSL-Net installed from git without a recorded commit (not part of the reproduction gate).

## Other implementation choices

1. **Versions.** 31B's own install steps (`pip install -q shap xgboost`, FSL-Net from git), then the versions the
   runtime provides. Before any model is fitted the notebook writes the Python version, the full pip list, the install
   output and the versions actually imported, and asserts that the imported versions equal the installed ones. A
   resumed session whose versions differ from the first session's stops.
2. **Tier 1 coverage.** Every keyed 31B record is checked, including missing, duplicate and unexpected keys: all
   saved role, oracle-row and window indices; the 231 convergence overlaps (replayed R_W draws); the 90 KS precisions
   against R_W. Any difference stops the run before new testing.
3. **Tier 2 coverage.** All 900 records above are compared cell by cell, strict and group precision (1,800 values),
   tolerance 1e-9. KS has no model of its own, so its saved cells are compared against R_W and against each of the
   three saved SHAP references. The gate counts as passed only if every record is present exactly once on both sides
   and all 1,800 values agree; a record absent from 31B is reported as unavailable and the gate is not passed.
   Coverage is reported by comparison and metric (`54_tier2_coverage.csv`). The Tier 1 stop rule, the tolerance and
   the descriptive fallback are unchanged.
4. **Oracle references.** R_SHAP_m as in 31B (seed-42 holdout rows, up to 800 per tree model and 300 for the MLP,
   explainer seed 42). R_PI_m (trees) on exactly the same rows: signed mean drop in ROC AUC, 10 repeats, seed 42, not
   clipped; the localizers keep their own accuracy-based, clipped permutation importance, and the outputs name both.
5. **Stability.** Split-half: within each role and arrival stratum, the row ids in ascending order are permuted by a
   fresh `default_rng(54)`, and the first ceil(n/2) form half 1; the same partition serves every reference. Oracle
   seed: R_SHAP_m and R_PI_m refitted with model seed 43 on the same rows. The stability filter keeps a setting only
   when R_W and every reference in the contrast reach a split-half overlap of 0.80.
6. **Winner reversals.** Margins are integer hit sums over prevalences, seeds and both model pairings, so their signs
   are exact; a reversal needs strictly opposite signs, and ties are reported separately. Equal scores keep 31B's
   original column order (stable sort).
7. **Resuming.** Finished family x prevalence blocks are skipped after their Tier 1 checks are repeated; rows of an
   unfinished block are removed before it is rebuilt.

## Tests before this commit (synthetic data only)

31B's own code was run on synthetic data and notebook 54 was then run against its outputs: all Tier 1 checks and the
complete Tier 2 set passed; family gaps were recomputed independently; a rebuilt block gave identical rows. Negative
tests: a changed window index or convergence overlap stops the run at Tier 1; a changed 31B strict precision, a
changed group precision, or a missing and a duplicated 31B record each fail the gate, and the run then finishes
descriptively with section 6 withheld; a resumed session with other package versions stops.
