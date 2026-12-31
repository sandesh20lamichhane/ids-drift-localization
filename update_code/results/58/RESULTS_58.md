# RESULTS_58: attack-family results without artefact and coded features

Run 20261230T200148Z. Pre-registration commit `acbdc72f5c48d3286ffdcfc38634b8c6a5e07cb3` (2026-12-31T01:18:51+05:30). Code commit `d86801b8bb82880c4ee1f41e8145d8cd4b60567e`.

Descriptive. No tests, p-values or intervals.

**Replay of notebook 54:** reproduced (810 of 810 records equal).

## Main question: UNSW-NB15, cross-model lead C (strict precision)

- The lead remained positive in all three families after joint removal.
- The mean lead is +0.158 with all features and +0.120 without the eight, a change of -0.038. By family: Exploits +0.045 to +0.065, Fuzzers +0.250 to +0.235, Generic +0.180 to +0.060.
- Group precision: +0.117 to +0.060.

## UNSW-NB15 by arm (mean of three families, strict precision)

| Arm | Kept | C | Change in C | C, RF localizer | C, XGBoost localizer | M | W | A | C, group |
|---|---|---|---|---|---|---|---|---|---|
| full | 42 | +0.158 | +0.000 | +0.247 | +0.070 | +0.277 | -0.117 | +0.118 | +0.117 |
| no_ttl | 39 | +0.137 | -0.022 | +0.247 | +0.027 | +0.255 | -0.057 | +0.118 | +0.083 |
| no_codes_seq | 37 | +0.138 | -0.020 | +0.243 | +0.033 | +0.245 | -0.058 | +0.107 | +0.117 |
| no_ttl_codes | 36 | +0.100 | -0.058 | +0.173 | +0.027 | +0.195 | -0.025 | +0.095 | +0.027 |
| reduced | 34 | +0.120 | -0.038 | +0.217 | +0.023 | +0.218 | +0.002 | +0.098 | +0.060 |

Removing the two sequence numbers after the other six changes C by +0.020.

## Ten fixed random removals of eight other features (UNSW-NB15)

Changes in C: +0.012, -0.055, +0.002, -0.040, -0.032, -0.015, -0.018, +0.013, -0.017, -0.033. Median -0.018, range -0.055 to +0.013. Change in the arm reduced: -0.038.

The control describes ten particular subsets. It is not a test, and it does not show what removing eight important features does.

## All security datasets (strict precision)

| Dataset | C, full | C, reduced | RF localizer, full | RF, reduced | XGBoost localizer, full | XGBoost, reduced | KS precision, full | KS, reduced | domain-SHAP, full | domain-SHAP, reduced |
|---|---|---|---|---|---|---|---|---|---|---|
| unsw_nb15 | +0.158 | +0.120 | +0.247 | +0.217 | +0.070 | +0.023 | 0.425 | 0.530 | 0.583 | 0.650 |
| cicids2017 | -0.130 | -0.120 | +0.045 | +0.065 | -0.305 | -0.305 | 0.603 | 0.588 | 0.472 | 0.468 |
| cse_cic_ids2018 | -0.194 | -0.200 | +0.015 | +0.028 | -0.403 | -0.427 | 0.495 | 0.515 | 0.301 | 0.315 |

## Second question: nine families, all reduced

**Strict precision**

- Matched switching gap (M - W): positive in all nine families.
- Matching effect (A): positive in all nine families.
- Both positive in 9 of 9 families.

**Group precision (sensitivity)**

- Matched switching gap (M - W): positive in all nine families.
- Matching effect (A): positive in all nine families.
- Both positive in 9 of 9 families.

## Nine-family means

| Arm | Metric | C | M | W | A | M - W | C - W |
|---|---|---|---|---|---|---|---|
| full | strict | -0.062 | +0.156 | -0.138 | +0.218 | +0.294 | +0.076 |
| full | group | -0.104 | +0.073 | -0.152 | +0.178 | +0.225 | +0.047 |
| no_ttl | strict | -0.069 | +0.149 | -0.118 | +0.218 | +0.267 | +0.048 |
| no_ttl | group | -0.116 | +0.063 | -0.124 | +0.178 | +0.187 | +0.008 |
| reduced | strict | -0.076 | +0.138 | -0.102 | +0.213 | +0.239 | +0.026 |
| reduced | group | -0.116 | +0.039 | -0.104 | +0.155 | +0.144 | -0.011 |

In the row no_ttl the six CIC families keep their full values, because that removal cannot change them.

Several features are removed together, so no change is attributed to one of them. All scores are agreement with a reference, not accuracy.
