# RESULTS_57: cross-model references on natural drift

Run 20261230T162135Z. Pre-registration commit `22c87d8a9e9e8b23af498fb539fbb63c4c863c93` (2026-12-30T21:46:18+05:30). Code commit `d86801b8bb82880c4ee1f41e8145d8cd4b60567e`.

**Replay of notebook 51:** reproduced (798 of 798 records equal).

## Primary tests (15 datasets, exact signed-rank, Holm over 2)

| Test | Signed-rank direction | Hodges-Lehmann | 95% confidence set | Mean | Positive / negative / zero | p | Holm p |
|---|---|---|---|---|---|---|---|
| H1 cross-model lead | positive | +0.113 | [+0.051, +0.181] | +0.118 | 11 / 3 / 1 | 0.001587 | 0.001587 |
| H2 matching effect | positive | +0.092 | [+0.042, +0.146] | +0.100 | 14 / 0 / 1 | 0.0001221 | 0.0002441 |

**Reading fixed in advance**

- H1: domain-SHAP is ahead under the other tree model's reference.
- H2: matching the model class raises domain-SHAP's agreement with the reference.

## Leads and gaps (descriptive)

| Quantity | Localizers | Metric | Mean | Positive / negative |
|---|---|---|---|---|
| lead under Wasserstein | both | strict | -0.139 | 2 / 13 |
| lead under matched SHAP | both | strict | +0.217 | 14 / 0 |
| H1 cross-model lead | both | strict | +0.118 | 11 / 3 |
| H2 matching effect | both | strict | +0.100 | 14 / 0 |
| matched switching gap M - W | both | strict | +0.356 | 15 / 0 |
| matched switching gap M - W | both | grouped | +0.300 | 15 / 0 |
| cross-model switching gap C - W | both | strict | +0.257 | 14 / 1 |
| cross-model switching gap C - W | both | grouped | +0.220 | 13 / 1 |
| lead under Wasserstein | both | grouped | -0.125 | 3 / 12 |
| lead under matched SHAP | both | grouped | +0.176 | 12 / 1 |
| H1 cross-model lead | both | grouped | +0.095 | 9 / 5 |
| H2 matching effect | both | grouped | +0.081 | 13 / 0 |
| lead under Wasserstein | random forest localizer | strict | -0.082 | 4 / 7 |
| lead under matched SHAP | random forest localizer | strict | +0.155 | 14 / 0 |
| H1 cross-model lead | random forest localizer | strict | +0.151 | 14 / 0 |
| H2 matching effect | random forest localizer | strict | +0.107 | 12 / 3 |
| lead under Wasserstein | XGBoost localizer | strict | -0.196 | 2 / 13 |
| lead under matched SHAP | XGBoost localizer | strict | +0.280 | 14 / 0 |
| H1 cross-model lead | XGBoost localizer | strict | +0.084 | 8 / 5 |
| H2 matching effect | XGBoost localizer | strict | +0.092 | 11 / 3 |
| lead under matched permutation reference | both | strict | +0.120 | 12 / 3 |
| lead under cross-model permutation reference | both | strict | +0.080 | 10 / 4 |

A random reference would be expected to give a switching gap of +0.139 with no lead at all.

## Ten redraws of the reference rows (descriptive)

H1 mean +0.091 to +0.117 (original +0.118). H2 mean +0.091 to +0.111 (original +0.100).

## Agreement of references

| Measure | Reference | Mean top-K overlap |
|---|---|---|
| between redraws | R_SHAP_rf | 0.875 |
| between redraws | R_SHAP_xgb | 0.885 |
| redraw with original | R_SHAP_rf | 0.873 |
| redraw with original | R_SHAP_xgb | 0.884 |
| two halves | R_PI_rf | 0.570 |
| two halves | R_PI_xgb | 0.570 |
| two halves | R_SHAP_rf | 0.806 |
| two halves | R_SHAP_xgb | 0.813 |
| two halves | R_W | 0.757 |
| two model classes | R_SHAP_rf with R_SHAP_xgb | 0.742 |

## Category analysis (descriptive)

| Quantity | Datasets | n | Without category codes | All features |
|---|---|---|---|---|
| lead under Wasserstein | averaged datasets | 12 | -0.131 | -0.136 |
| lead under Wasserstein | only datasets that lose features | 7 | -0.143 | -0.152 |
| lead under matched SHAP | averaged datasets | 12 | +0.143 | +0.205 |
| lead under matched SHAP | only datasets that lose features | 7 | +0.139 | +0.246 |
| H1 cross-model lead | averaged datasets | 12 | +0.076 | +0.124 |
| H1 cross-model lead | only datasets that lose features | 7 | +0.084 | +0.165 |
| H2 matching effect | averaged datasets | 12 | +0.066 | +0.081 |
| H2 matching effect | only datasets that lose features | 7 | +0.055 | +0.080 |

Not averaged: census_kdd (shown only), fars (unavailable), road_safety (shown only).

Both references are tree models explained with SHAP. These results do not show that either localizer is more accurate.
