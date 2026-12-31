# Notebook 58: attack-family results without artefact and coded features

Descriptive follow-up to notebook 54, on the same nine attack families, rows and seeds. It was designed after the
split of notebook 54 by dataset and localizer was known. It has no significance tests, p-values or intervals.

- Notebook: [`58_feature_removal.ipynb`](../../58_feature_removal.ipynb)
- Pre-registration: [`PREREG_58_feature_removal.md`](../../../reports/advisor_notes/PREREG_58_feature_removal.md)
  and [`58_feature_sets.csv`](../../../reports/advisor_notes/58_feature_sets.csv), frozen in commit `acbdc72`
  before any model was fitted on a reduced feature set (`58_freeze.json`)
- Notebook 54 was reproduced first: 810 of 810 records and 1,620 of 1,620 hit counts equal (`58_replay.json`)
- Deviations from the pre-registration: none

## Main question: UNSW-NB15, lead of domain-SHAP over KS under the other tree model's SHAP reference
Strict precision. *Reduced* removes the three time-to-live features, three coded categories and two TCP sequence numbers.

| | All 42 features | Reduced (34) | Change |
|---|---|---|---|
| Mean of three families | +0.158 | +0.120 | -0.038 |
| Exploits | +0.045 | +0.065 | +0.020 |
| Fuzzers | +0.250 | +0.235 | -0.015 |
| Generic | +0.180 | +0.060 | -0.120 |
| Random forest localizer | +0.247 | +0.217 | -0.030 |
| XGBoost localizer | +0.070 | +0.023 | -0.047 |
| Mean, group precision | +0.117 | +0.060 | -0.057 |

The lead remained positive in all three families after joint removal. For the XGBoost localizer it is negative in two
of the three (Exploits -0.010, Generic -0.080).

## Other results
- Lead under the Wasserstein reference on UNSW-NB15: -0.117 with all features, +0.002 reduced. Most of the change is in
  Fuzzers (-0.335 to -0.005).
- CIC datasets, `protocol`, `icmp_code` and `icmp_type` removed: -0.130 to -0.120 (CICIDS2017) and -0.194 to -0.200
  (CSE-CIC-IDS2018).
- Nine families, all reduced: the matched switching gap is +0.239 (+0.294 with all features) and the matching effect
  +0.213 (+0.218), both positive in all nine families under strict and group precision.
- Nine families, all reduced: the cross-model switching gap is +0.026 (+0.076 with all features), positive in 4 of 9.
  Under group precision it is -0.011 (+0.047).
- Winner reversals between the Wasserstein and the same-model SHAP reference: 7 of 9 families under strict precision, with
  all features and reduced. Under group precision they fall from 3 to 1, and two reduced families are ties. The strict
  reversal of Fuzzers rests on a Wasserstein lead of -0.005.
- Ten fixed random removals of eight other UNSW-NB15 features change the lead by -0.055 to +0.013 (median -0.018).

## Limits
- Several features are removed together, so no change is attributed to one of them.
- The ten random removals describe ten particular subsets. They are not a test.
- After the removal, 2 to 15 distinct feature vectors per UNSW-NB15 setting occur in both reference and evaluation rows.
  These are different rows that became identical, not reused rows.
- All scores are agreement with a reference, not accuracy.

## Files
| File | Contents |
|---|---|
| `RESULTS_58.md` | report written by the notebook |
| `58_raw.csv` | strict and grouped hit counts for every feature set, localizer, reference, seed and setting (5,130 records) |
| `58_family_values.csv`, `58_dataset_values.csv`, `58_nine_families.csv` | leads, gaps and matching effects by family, dataset and over nine families |
| `58_unsw_arms_and_control.csv` | UNSW-NB15 feature sets and the ten random removals |
| `58_winner_reversals.csv` | winners against the Wasserstein reference, and ties |
| `58_chance_levels.csv`, `58_reference_stability.csv` | chance levels and split-half overlap of the references |
| `58_diagnostics.csv`, `58_classifier_diagnostics.csv` | diagnostics by setting, and accuracy and AUC of every classifier and seed |
| `58_replay_records.csv`, `58_replay.json`, `58_feature_order.csv` | reproduction of notebook 54 and feature order |
| `58_freeze.json`, `58_implementation.json`, `58_versions.json`, `SHA256SUMS` | freeze record, code fingerprints, versions, checksums |

Input rows, row indices, per-feature score vectors and run logs are not included.
