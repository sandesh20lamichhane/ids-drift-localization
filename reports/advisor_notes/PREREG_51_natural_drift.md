# Pre-registration: notebook 51, modality circularity outside intrusion detection

Committed before notebook 51 runs. The author knows the results of notebooks 29-34.
On intrusion-detection family-arrival drift (notebook 31B, 9 attack families, family
as the unit) the circularity gap was +0.29 (Holm p < 0.05 pooled; per model only
XGBoost significant), domain-SHAP beat KS under the SHAP reference (+0.16) and KS beat
domain-SHAP under the Wasserstein reference (+0.14). On Gas sensor drift (notebook 32
Part B, 8 batches) nothing held (gap +0.11, not significant; the test could not reach
Holm 0.05). The current manuscript therefore limits the circularity claim to IDS data.
A reviewer of the earlier submission asked for evidence beyond flow-feature data.

## 1. Question

On natural drift in public non-security tables (a recorded change of time, place or
population, nothing planted), does the reference ranking decide which localizer wins?
With delta = precision(domain-SHAP) - precision(KS), is the circularity gap
Gamma = delta(R_SHAP) - delta(R_W) positive?

## 2. Data and drift events (fixed before any localizer was run)

**Candidates.** 17 public tables with a recorded time, place or population variable,
from OpenML, the UCI repository and the drift benchmark collection of Losing et al.
(Rialto): every loader is in `update_code/natural_drift_data.py`. Requirements set
before screening: at least 10 usable features after cleaning, at least 4,000 rows on
each side of an event, and a binary task label (the task-model localizers need one).

**Cleaning (in the loaders).** The split variable, the target, identifiers, dates and
free text are removed. Categorical columns become sorted integer codes; columns with
more than 50 levels or more than 20% missing values are dropped; then rows with a
missing value and constant columns. Data-specific choices: Census-Income drops the
instance weight and five migration columns whose coding changed between 1994 and 1995
(they alone separate the years); Diabetes keeps each patient's first encounter; UK road
safety keeps the first vehicle per accident and drops location, ID and road-number
columns; Beijing air predicts PM2.5 above 75 and removes PM2.5 from the features; gas
turbine predicts NOx above its median and removes NOx.

**Screening (before this commit; no localizer was run).** For every candidate event:
an XGBoost domain classifier's AUC on held-out rows (up to 2,000 rows per side), the
top-K overlap of the Wasserstein ranking between two halves of the data, and the largest
KS statistic. Screening measured only how strong and how stable the drift is; it did not
compare any localizers. Script `update_code/50_screen_natural_drift.py`, output
`update_code/results/50/50_screening.csv`.

| dataset | event | d | K | domain AUC | R_W split-half overlap |
|---|---|---|---|---|---|
| ACS public coverage 2018 | largest state -> 2nd; 3rd -> 4th | 18 | 4 | 0.642; 0.629 | 0.75; 0.50 |
| Covertype | wilderness area 1 -> 3; 2 -> 4 | 50 | 10 | 0.993; 0.999 | 0.90; 0.90 |
| Diabetes 130-US hospitals | admission source emergency -> physician referral | 38 | 8 | 0.958 | 0.88 |
| Online news popularity | older half -> newer half | 58 | 10 | 0.965 | 0.80 |
| Census-Income (KDD) | 1994 -> 1995 | 32 | 6 | 0.611 | 0.33 |
| FARS | two largest states -> next two | 28 | 6 | 0.948 | 1.00 |
| Bank marketing | first half -> second half (2008-10) | 20 | 4 | 1.000 | 1.00 |
| Kick (car auctions) | earlier -> later purchases | 24 | 5 | 0.988 | 1.00 |
| UK road safety 2015 | London -> Scotland | 45 | 9 | 0.968 | 1.00 |
| UK road safety 2015 | Jan-Jun -> Jul-Dec | 45 | 9 | 0.548 | 0.44 |
| Rialto bridge timelapse | days 1-5 -> 6-10; 11-15 -> 16-20 | 23 | 5 | 0.728; 0.750 | 0.60; 0.80 |
| Dota 2 | server clusters 151-156 -> 221-232 | 113 | 10 | 0.815 | 0.70 |
| Appliances energy | first half -> second half | 27 | 5 | 1.000 | 1.00 |
| NYC taxi trips | days 1-15 -> 16-31 of the month | 14 | 3 | 0.510 | 0.33 |
| House sales (King County) | 2014 -> 2015 sales | 17 | 3 | 0.515 | 0.00 |
| Credit default (Taiwan) | graduate school -> university | 22 | 4 | 0.698 | 0.50 |
| Beijing air quality | first year -> last year; Dongsi -> Huairou | 13 | 3 | 0.950; 0.943 | 0.67; 0.67 |
| Gas turbine emissions | 2011-12 -> 2014-15 | 10 | 3 | 0.999 | 0.67 |

**Inclusion rule: domain AUC >= 0.60.** This threshold was chosen after the screening
values were seen. Because screening measured drift strength only, the rule cannot favor
one localizer; it removes events where there is almost no drift to localize. Excluded:
NYC taxi (0.510), house sales (0.515), UK road safety Jan-Jun -> Jul-Dec (0.548).

**Size check (before this commit; no localizer was run; `50_size_check.csv`).** The role split of section 3
needs roughly 9,500 distinct rows on the old side. Three screened events fell short
once duplicates were removed: FARS state 4 -> 43 and state 9 -> 10 (single states;
25% of FARS rows are exact duplicates) and gas turbine 2011 -> 2015 (7,411 rows). They
were replaced by FARS two largest states -> next two (19,382 -> 11,768 rows) and gas
turbine 2011-12 -> 2014-15 (15,039 -> 14,542 rows), screened with the same script (values
in the table; the single-pair FARS events had AUC 0.965 and 0.966, gas turbine 2011 ->
2015 0.999). With them every event gives n_ref >= 1,008 and windows >= 1,488 rows.

**Final set: 15 datasets, 19 events.** Mixed shift types: temporal (online news,
census, bank, kick, Rialto, appliances, Beijing first -> last year, gas turbine),
spatial (ACS, covertype, FARS, road safety, Dota 2, Beijing Dongsi -> Huairou) and
population (diabetes, credit default).

## 3. Protocol (notebook 31B, adapted)

- **Pool per event:** the event's rows in time order; exact duplicate vectors collapsed
  to their first occurrence; vectors present on both sides counted and logged.
- **Scaler rows:** a random 10% (seed 2051) is reserved to fit the z-score and the
  Spearman groups (|rho| >= 0.90, average linkage) and used for nothing else; a second
  duplicate removal follows scaling.
- **Disjoint roles:** the old side is split into six equal parts (R_W pre, R_W
  post-old, oracle pre, oracle post-old, evaluation pre, evaluation post-old); the new
  side into R_W (1/3), oracle training (0.7/3), oracle holdout (0.3/3) and evaluation
  (1/3); the oracle's old parts are split 70/30 into training and holdout. For sources
  of consecutive sensor or call records (bank, Rialto, appliances, Beijing, gas turbine)
  whole blocks of 48-50 consecutive rows are assigned, so neighbouring readings never
  fall into different roles. Assertions: no row index and no identical vector in two
  roles; pre and post windows never share a row. All role and window row indices are
  saved.
- **Prevalence** p in {0.5, 1.0}: the post window mixes old-population rows (share
  1 - p) and new-population rows (share p).
- **Sizes:** n_ref = min(4,000, what the roles allow), the same for R_W and the oracle;
  evaluation windows 2,000 rows per side (fewer if a role is smaller); an event with
  n_ref or window below 1,000 is skipped and logged (by the size check, none is).
- **References.** R_W: per-feature Wasserstein distance between an R_W pre and an R_W
  post sample of n_ref rows; its convergence over 500, 1,000, 2,000 and 4,000 rows,
  3 repetitions. R_SHAP_m: mean |SHAP| of a domain classifier of model class m (random
  forest, XGBoost, MLP; seed 42) trained on the oracle samples, SHAP computed on oracle
  holdout rows (up to 500; MLP 150); a second oracle with seed 43 measures oracle
  stability. R_COND: conditional KS scores on the R_W sample (exploratory only).
- **K** = min(10, max(3, round(d / 5))): the size of every reference's top set and the
  precision cutoff, fixed before any run (values in the table).
- **Evaluation:** seeds 42, 1, 7. Localizers as in notebooks 29-33: KS, conditional
  KS, FSL-Net, random; for each model class (random forest, XGBoost, MLP) domain-SHAP,
  permutation importance of the domain classifier, aux-SHAP, dual, SHAP-profile shift,
  explanation shift (`dmkd_lib.model_based`, MLP permutation SHAP seeded). Added after
  those, with their own random generator so the others are unchanged: Integrated
  Gradients of the MLP domain classifier and Gaussian-copula conditional Shapley values
  of the XGBoost domain classifier (both as in PREREG_52).
- **Scoring:** precision@K against each reference's top K. A model-based localizer is
  scored against its own model class's R_SHAP; label-free localizers against all.
  Group precision with the Spearman groups is secondary.

## 4. Unit of analysis, floor and power (simulation run before this commit)

- **Unit = dataset (15 units).** Each dataset contributes 6 or 12 cells (events x 2
  prevalences x 3 seeds); its mean difference is one unit. Exact two-sided Wilcoxon
  signed-rank test (exact null with tied ranks, zero differences dropped), confidence
  interval for the Hodges-Lehmann shift by exact inversion, Holm over the 3 primary
  tests. Floor: 2/2^15 = 6.1e-5, times 3 = 1.8e-4; leave one dataset out 3.7e-4. The
  notebook stops if the floor is not below 0.01.
- **Power** (`50_power_simulation.py`, 2,000 runs per setting; between-dataset sd tau,
  within-dataset cell sd 0.142 from 31B, differences on the 1/K grid, K = 5):
  the dataset-level test keeps its false-positive rate at 4-6% for a nominal 5%, while
  a test that treats cells as independent rejects a true null 31-42% of the time.
  Minimum detectable mean difference at alpha 0.05/3:

  | tau (between-dataset sd) | 80% power | 90% power |
  |---|---|---|
  | 0.12 | 0.13 | 0.15 |
  | 0.18 (31B's between-family sd) | 0.19 | 0.21 |
  | 0.25 | 0.25 | 0.29 |

  A gap the size of 31B's (0.29-0.30) would be detected with power 1.00 at tau = 0.18
  and 0.94 at tau = 0.25. A gap smaller than about 0.19 may be missed; a non-significant
  N1 is then "not detected", not "absent".

## 5. Tests

Primary metric: strict precision@K. Primary tests pool the two tree models (random
forest, XGBoost) as in 31B. A prediction holds if delta > 0 and Holm p < 0.05 at the
dataset level.

Primary (confirmatory, Holm over 3):
- **N1** circularity gap: [domain-SHAP - KS under R_SHAP] - [domain-SHAP - KS under R_W] > 0
- **N2** under R_SHAP: domain-SHAP > KS
- **N3** under R_W: KS > domain-SHAP

Winner reversal = N2 and N3 both hold.

Exploratory (Holm over 9, same unit):
- X1-X3 circularity gap per model class (random forest, XGBoost, MLP)
- X4 under R_W: FSL-Net vs KS (no direction predicted)
- X5 under R_W: KS > explanation shift
- X6 under R_W: domain-SHAP > dual
- X7 conditional circularity: [cond-KS - KS under R_COND] - [same under R_W] > 0
- X8 IG circularity (MLP): [IG - KS under R_SHAP_mlp] - [same under R_W] > 0
- X9 conditional-SHAP circularity (XGBoost): [cond-SHAP - KS under R_SHAP_xgb] - [same under R_W] > 0

Robustness for every primary test: event and event x prevalence as secondary units
(labelled as assuming independence between events of one dataset), group precision,
leave one dataset out (15 reruns, Holm within each), number of datasets in the
predicted direction. Descriptive: gap by shift type, R_W top-K stability (two further
draws of n_ref rows against the reference),
oracle top-K stability between seeds 42 and 43.

## 6. Reporting, whatever the result

- N1 holds: the circularity is not specific to intrusion detection, and the manuscript
  widens its claim to these data.
- N1 fails: the manuscript keeps the claim limited to IDS family-arrival drift and says
  it was not detected on 15 non-security datasets, with the power statement above. This
  goes in the main text, not an appendix.
- 31B remains the IDS result; 51 is reported beside it with the same tests.
- Every test is reported with n_units, nonzero units, the floor and the CI. Failed
  predictions are reported as failed. Resuming after a disconnect is not a deviation;
  any other change after this commit is logged in the notebook and the paper.
