# Notebook 57: cross-model SHAP references on natural drift

Follow-up to notebook 51, on the same 15 datasets, 19 drift events and rows. It was designed after the
results of notebooks 29 to 34 and 51 to 56B were known, so it is not an independent replication.

- Notebook: [`57_cross_model_references.ipynb`](../../57_cross_model_references.ipynb)
- Pre-registration: [`PREREG_57_cross_model_references.md`](../../../reports/advisor_notes/PREREG_57_cross_model_references.md)
  and [`57_feature_classes.csv`](../../../reports/advisor_notes/57_feature_classes.csv), frozen in commit
  `22c87d8` before any cross-model score was computed (`57_freeze.json`)
- Notebook 51 was reproduced first: 798 of 798 records and 1,596 of 1,596 hit counts equal (`57_replay.json`)
- Deviations from the pre-registration: none

## Primary tests
Exact two-sided signed-rank tests on 15 dataset values, Holm-adjusted over the two tests. The intervals belong
to the Hodges-Lehmann estimates.

| Test | Mean | Hodges-Lehmann | 95% confidence interval | + / - / 0 | Holm p |
|---|---|---|---|---|---|
| H1: lead of domain-SHAP over KS under the other tree model's SHAP reference | +0.118 | +0.113 | [0.051, 0.181] | 11 / 3 / 1 | 0.0016 |
| H2: extra agreement of domain-SHAP with a reference of its own model class | +0.100 | +0.092 | [0.042, 0.146] | 14 / 0 / 1 | 0.0002 |

## Limits
- Both references are tree models explained with SHAP. The tests measure agreement with a reference, not accuracy.
- Notebook 54 (nine attack families) gave the opposite sign for the same H1 quantity: -0.062, KS ahead in 6 of 9.
- The H1 estimate on the original rows (+0.118) is above all ten redraws of the reference rows
  (+0.091 to +0.117, mean +0.101).
- By localizer, the cross-model lead is +0.151 (random forest) and +0.084 (XGBoost).
- Without category codes, H1 on the 12 datasets averaged is +0.076, against +0.124 with all features.

## Files
| File | Contents |
|---|---|
| `RESULTS_57.md` | report written by the notebook |
| `57_tests.csv`, `57_dataset_values.csv` | primary tests and the 15 dataset values |
| `57_raw.csv` | strict and grouped hit counts for every localizer, reference, draw and block |
| `57_descriptive.csv`, `57_leave_one_dataset_out.csv`, `57_redraws.csv` | descriptive analyses |
| `57_category_analysis.csv`, `57_category_coverage.csv`, `57_category_diagnostics.csv` | analysis without category codes |
| `57_reference_stability.csv`, `57_model_quality.csv`, `57_ties_at_cutoff.csv` | stability of references, model quality, ties |
| `57_replay_records.csv`, `57_replay.json`, `57_feature_order.csv` | reproduction of notebook 51 and feature order |
| `57_freeze.json`, `57_implementation.json`, `57_versions.json`, `SHA256SUMS` | freeze record, code fingerprints, versions, checksums |

Row indices, per-feature score vectors and run logs are not included.
