# Pre-registration: notebook 57, cross-model references on natural drift

**30 December 2026. No cross-model score on these datasets had been computed when this file was written.**
It is frozen by the commit that adds it, together with `57_feature_classes.csv`. Any later change is a logged deviation.

Notebook: `57_cross_model_references.ipynb`. Part A reproduces notebook 51 and computes no new comparison, so it may run before the freeze. Part B computes the cross-model scores. It starts only when this file and the feature table are found on GitHub, unchanged.

## 0. What the author knows

This is a follow-up experiment. It was designed after the results of notebooks 29 to 34 and 51 to 56B were known. It reuses the datasets of notebook 51, so it is not an independent replication.

**Notebook 51** (15 datasets, strict precision, mean over the random forest and XGBoost):

| Quantity | Value |
|---|---|
| Domain-SHAP lead over KS under Wasserstein, W | -0.139 |
| Domain-SHAP lead over KS under the matched SHAP reference, M | +0.217 |
| Switching gap, M - W | +0.356 (15 of 15 datasets positive, winner reversed in 12) |

KS precision against both SHAP references is also known: 0.596 against the random forest reference and 0.492 against the XGBoost reference. Domain-SHAP has 0.751 (random forest) and 0.772 (XGBoost) against its own reference. The only unknown inputs to the two primary tests are therefore the random forest localizer against the XGBoost reference, and the reverse.

**Notebook 54** (9 attack families), the same quantities on intrusion data:

| Quantity | Value |
|---|---|
| Lead under Wasserstein | -0.138 |
| Lead under the matched reference | +0.156 |
| Lead under the cross-model reference | **-0.062**: KS was ahead in 6 of 9 families |
| ... random forest localizer, XGBoost reference | +0.099 |
| ... XGBoost localizer, random forest reference | -0.223 |
| Matched minus cross-model agreement | +0.218 (9 of 9 positive) |
| Cross-model switching gap | +0.076 (not significant) |

The gap of +0.076 is positive although KS was ahead. A gap can be positive when the reference is only noise, because the lead under a random reference is zero in expectation and the lead under Wasserstein is negative. In notebook 51 a random reference would be expected to give a gap of +0.139. The main quantity here is therefore the lead, not the gap.

## 1. Questions

- **H1.** Under a SHAP reference from the other tree model, which ranks closer to the reference, domain-SHAP or KS?
- **H2.** Does domain-SHAP agree more with a SHAP reference of its own model class than with one of the other class?

Neither question asks which localizer is right. The references are estimates, and there is no planted truth in these data.

## 2. Data, rows and rankings (all from notebook 51)

- 15 datasets, 19 drift events, two shares of the new population (0.5 and 1.0), evaluation seeds 42, 1 and 7: 38 settings, 114 evaluation window pairs.
- The original role pools, window rows, scaling rows, cut-off K, feature order, preprocessing and model settings. The constant-feature correction (deviation 1 of notebook 51) is included.
- Models: random forest and XGBoost. The MLP is left out, as in the primary tests of notebook 51.
- Each evaluation ranking (KS and the two domain-SHAP rankings) is computed once and scored against both SHAP references.
- Reference and evaluation rows are disjoint. The two reference models are trained on the same reference rows and explained on the same held-out rows, so only the model class differs.

The selection of these events by domain AUC, with a threshold chosen after the values were seen, is inherited from notebook 51 and stays disclosed.

## 3. Reproduce notebook 51 first

The notebook runs this gate and saves its result before it computes any cross-model score.

1. **Inputs.** `51_raw.csv` has SHA-256 `98a0886f...618ef3`. The number of features and K of every setting are as in notebook 51. Notebook 51 saved no feature names. The names and their order are therefore rebuilt with the same loader at the fixed code commit, published by Part A (`57_feature_order.csv`), and Part B must find the same order. The row check and the score check below would show a changed order, but there is no saved list of names to compare with.
2. **Rows.** All 57 index files match. The Wasserstein draws are rebuilt with seed 777 and checked against the saved convergence table.
3. **Scores.** The SHAP references are rebuilt with sampling seed 778 and model seed 42. All 798 records must match: KS under three references, and each domain-SHAP under Wasserstein and its own reference, in 114 blocks. That is 1,596 strict and grouped hit counts, compared as whole numbers.

**If rows, or KS scores against Wasserstein, differ,** the notebook stops.

**If only model scores differ,** the notebook also stops before Part B. The difference is published and investigated. The experiment continues only after a written decision in the deviation log and a switch set by hand in the first cell. It then uses its own values on both sides of every comparison. Its results are descriptive: no test result, no direction and no sentence of section 8.

**Lock.** Every cell of Part B first checks the commit hash, the two committed files against the digests written in the notebook, the saved freeze record, and the replay table itself (798 distinct keys, 1,596 whole counts). If anything is missing or different, the cell stops.

**Saved settings.** Each saved setting stores fingerprints of the data table, feature order, rows, scaled values, feature groups, settings, library versions and code. A later session rebuilds the inputs and compares them. A setting made from anything else stops the notebook. A damaged or unfinished file is computed again. Each Part B file also stores the digest of the Part A file it belongs to.

**Software.** Notebook 51 did not record its versions. The nearest record is notebook 55, one day later: NumPy 2.4.6, SciPy 1.16.3, pandas 2.2.3, scikit-learn 1.6.1, XGBoost 3.4.1, SHAP 0.54.1. If Colab provides other versions, this one set is installed. No other set is tried. The Python version is the one Colab provides (3.13 in notebook 55) and is recorded.

## 4. Primary tests

P(L, R) is the share of the top K of localizer L that is in the top K of reference R. Df and Dx are the random forest and XGBoost domain-SHAP rankings, Rf and Rx the two SHAP references.

- **H1, cross-model lead:** C = [P(Df, Rx) - P(KS, Rx) + P(Dx, Rf) - P(KS, Rf)] / 2
- **H2, matching effect:** A = [P(Df, Rf) - P(Df, Rx) + P(Dx, Rx) - P(Dx, Rf)] / 2

Both tests are two-sided. M - C = A must hold exactly in every block, because KS cancels. The two tests share data and are not independent confirmations.

**Aggregation.** The two model directions are averaged first, then the three seeds, the two shares, and the events of a dataset. Each dataset gives one value per test and has equal weight. All averages use exact fractions of whole hit counts, so that ties are not lost to rounding.

**Test.** Exact two-sided Wilcoxon signed-rank test on 15 datasets, zeros dropped, tied ranks averaged. Holm correction over the two tests at 0.05. The test assumes independent datasets with symmetric differences. The smallest attainable p-value with 15 nonzero differences is 6.1e-5.

**Reported for each test:** the 15 values, counts by sign, direction of the signed-rank statistic, Hodges-Lehmann shift, 95% confidence set by exact inversion (marked if it is not one interval), mean, raw and Holm p.

**Direction.** The direction of a significant test is the direction of the test itself: the positive rank sum minus its mean under the null hypothesis. The mean is not used for this, because the two can disagree. For example, fourteen differences of +0.025 and one of -0.50 give a mean of -0.010, a Hodges-Lehmann shift of +0.025 and p = 0.0065. A direction is stated only if the rank statistic, the Hodges-Lehmann shift and the mean all have the same sign and none is zero. Otherwise the text says that the test is significant, states no direction, reports all three and explains the difference.

**Missing blocks.** The primary analysis needs all 114 blocks. If a block cannot be computed after a plain restart, there is no primary result, only a descriptive one. No seed, model or dataset is replaced.

## 5. Power

From 500,000 simulated experiments with 15 independent normal differences, at the first Holm step (0.025):

| Standardized effect | 0.50 | 0.80 | 0.92 |
|---|---|---|---|
| Power | 28% | 68% | 81% |

What this means in precision depends on the spread between datasets, which is not known. A test that is not significant is inconclusive. It is not evidence of no difference.

## 6. Stability of the references (descriptive)

- Ten full-size redraws of the reference rows, seeds 57001 to 57010, with notebook 51's order and mixing rule. Model seed 42 and all evaluation rankings stay fixed. The original Wasserstein reference is used throughout.
- All 38 settings give ten different training sets. The median overlap between two draws is 68.8% for training rows (at most 93.0%) and 13.7% for held-out rows. The draws are therefore not independent and do not raise the number of units above 15.
- Reported: mean and range of C and A over the ten draws, the number of draws and datasets whose sign differs from the original, and top-K overlap between draws.
- Also reported: overlap between two disjoint halves of the reference rows, held-out accuracy and AUC of each reference model, and the expected overlap by chance, K/d.

The result on the original rows stays primary, whatever the redraws show.

## 7. Secondary analyses (descriptive, no significance claims)

1. The leads W, M and C side by side, with the gaps M - W and C - W, and the gap expected from a random reference (-W).
2. Each model direction separately, for both tests. If the two directions of H1 have means of opposite sign, both means are reported and H1 is not summarised as one general lead, whatever the pooled p-value is. This is checked before any sentence of section 8 is chosen. The rule is set because the directions disagreed in notebook 54.
3. Group precision, with the groups of notebook 51.
4. Winner reversals against Wasserstein: only strictly opposite signs count, and ties are listed.
5. Leave one dataset out.
6. A permutation-importance reference from the other model class (taken from the same fitted model object as the SHAP reference, same held-out rows, mean AUC loss over ten permutations, negative values kept).
7. Feature types (section 7.1).

### 7.1 Sensitivity to category codes

Many of these tables store unordered categories as numbers. KS and Wasserstein depend on the order of those numbers.

Every feature is classified by meaning, before any result, in `57_feature_classes.csv`:

| Type | Sensitivity analysis | Features (15 datasets) |
|---|---|---|
| Continuous or count | keep | 185 |
| Meaningful ordinal | keep | 122 |
| Binary (at most two recorded levels) | keep | 77 |
| Unordered categorical | remove | 127 |
| Ambiguous | remove | 10 |

Levels are counted on the rows of the drift events, and every recorded level counts, however rare. A code for missing values is also a level. The main analysis keeps every feature and the original codes. The sensitivity analysis removes the marked features and refits both localizers and both references on the same rows with the same K.

| Dataset | Features | Removed | Kept | K | K / kept |
|---|---|---|---|---|---|
| ACS public coverage | 18 | 9 | 9 | 4 | 0.44 |
| Appliances energy | 27 | 0 | 27 | 5 | 0.19 |
| Bank marketing | 20 | 9 | 11 | 4 | 0.36 |
| Beijing air quality | 13 | 1 | 12 | 3 | 0.25 |
| Census-Income | 32 | 24 | 8 | 6 | 0.75 |
| Covertype | 50 | 0 | 50 | 10 | 0.20 |
| Credit default | 22 | 1 | 21 | 4 | 0.19 |
| Diabetes | 38 | 20 | 18 | 8 | 0.44 |
| Dota 2 | 113 | 2 | 111 | 10 | 0.09 |
| FARS | 28 | 27 | 1 | 6 | not possible |
| Gas turbine | 10 | 0 | 10 | 3 | 0.30 |
| Kick | 24 | 10 | 14 | 5 | 0.36 |
| Online news | 58 | 0 | 58 | 10 | 0.17 |
| Rialto | 23 | 0 | 23 | 5 | 0.22 |
| UK road safety | 45 | 34 | 11 | 9 | 0.82 |

**UK road safety and Appliances.** These two files were not opened before the plan was drafted. Their features were classified by name from the published schemas, 52 names for UK road safety. Part A then listed the real columns with their numbers of levels, and the table was completed before the freeze and before any cross-model score. For UK road safety, 45 columns are in the data and all were on the list. Eight listed names are not in the data. One decision changed: `Urban_or_Rural_Area` was provisionally marked unordered because its schema has a third code. The rows of the drift event hold two levels, so by the rule above it is binary and kept. No Appliances decision changed.

**Coverage rule.** A dataset with K or fewer features left is unavailable (FARS). A dataset with more than K but fewer than 2K features left is shown on its own but not averaged, because chance agreement is then above one half (Census-Income: 0.75, UK road safety: 0.82). The full-feature result is reported on the same datasets for comparison. That leaves 12 datasets for the average. Five of them lose no feature, so their result cannot change, and seven lose at least one.

Removing a feature also removes its information, so a change cannot be blamed on the codes alone. Rows that become identical after removal are counted, also across roles, and are not redrawn.

## 8. What will be written, whatever the result

H1 and H2 get one sentence each. H1 is always reported, also when H2 is not significant or negative.

**Step 1, before any sentence is chosen.** If the two model directions of H1 have means of opposite sign, the H1 sentence is: "The two model directions disagree", with both means and no general lead. The table is then not used for H1.

**Step 2, otherwise:**

| Result | H1 (cross-model lead) | H2 (matching effect) |
|---|---|---|
| Significant, positive direction | Domain-SHAP is ahead under the other tree model's reference. | Matching the model class raises domain-SHAP's agreement with the reference. |
| Significant, negative direction | KS is ahead under the other tree model's reference. | Domain-SHAP agrees less with a reference of its own model class, against the expected direction. |
| Significant, but rank statistic, Hodges-Lehmann shift and mean do not agree in sign | No direction is claimed. All three are reported and the difference is explained. | The same. |
| Not significant | Which localizer leads under a cross-model reference is not settled. | No effect of matching was detected. This is inconclusive. |

**Step 3, combined sentences.** "The winner depends on whether the SHAP reference shares the localizer's model class" is written only if step 1 finds no disagreement, H1 is significant and negative, H2 is significant and positive, and the matched lead M is positive in mean and Hodges-Lehmann shift. If neither test is significant, the claim stays limited to matched references, and the planted results of notebook 55 carry the argument.

In every case the abstract gives H1 next to the matched result, and the paper says that both references are built from tree models with SHAP. Notebook 57 cannot show that domain-SHAP is more accurate.

## 9. Files

- Public: strict and grouped hit counts, per-draw results, the replay report, feature order and classes, collision counts of the category analysis, software versions, code fingerprints, deviations and code.
- Private: row indices and per-feature score vectors.
- The notebook saves after every setting and can be stopped and resumed. It writes only to a new folder, `results/57_v2/`.

## 10. Tests made before the freeze

- **Synthetic data, whole notebook** (5 artificial datasets, 12 settings): replay gate, M - C = A in every block and draw, a damaged file, unfinished files and a restart, changed data, feature order or code (the notebook stops), a jump to each Part B cell without a valid freeze, a changed replay table, opposite model directions, a mean that contradicts the signed ranks, a changed model score (Part B stays locked, and results are descriptive after the switch), a changed KS score (the notebook stops), and an independent recalculation of both primary tests.
- **Real data, Part A only.** The author ran Part A in Colab on 30 December 2026: all 15 datasets, 38 of 38 settings, 798 of 798 records and 1,596 of 1,596 hit counts equal to notebook 51. No cross-model score was computed. After that run the notebook changed only in the feature lists, their checks, the printed messages and the digests. The code that made the saved Part A files is unchanged, and its fingerprint is checked again at every start.

No further experiment on this question is planned after notebook 57. Notebook 58 is separate.

## Appendix. Judgement calls in the feature classification

| Dataset | Feature | Decision | Why |
|---|---|---|---|
| Bank marketing | education, month, day of week | ambiguous, removed | they have an order, but the loader coded the text alphabetically |
| Census-Income | education (V5) | ambiguous, removed | same reason |
| Diabetes | max_glu_serum, A1Cresult | ambiguous, removed | alphabetical codes put "None" and "Norm" after the high values |
| FARS | alcohol test result | ambiguous, removed | codes such as "not tested" hold most rows |
| Diabetes | drug columns (down, no, steady, up) | unordered, removed | "no" means not prescribed and has no place in the order. Drugs with at most two recorded levels are kept as binary |
| Bank marketing | pdays | kept as a number | 999 means never contacted, which is later than any real number of days |
| Credit default | repayment status, six columns | kept as ordinal | higher codes mean longer delay |
| Beijing, Covertype | hour, month, aspect | kept as numbers | they wrap around, but neighbouring values stay close |
| Dota 2 | hero columns (-1, 0, 1) | kept as ordinal | other team, not picked, own team |
| Bank marketing, Diabetes, Dota 2, Kick | default; gender and six drug columns; game type; Transmission | unordered, removed | three or four recorded levels, although some are rare. An earlier version of this table kept them as binary |
| UK road safety | Vehicle_Reference (two columns), Casualty_Reference | ambiguous, removed | running numbers inside one accident: identifiers, not quantities |
| UK road safety | 1st_Road_Class, Driver_Home_Area_Type, Casualty_Home_Area_Type | unordered, removed | an order could be argued. Keeping all three would leave 14 features, still fewer than 2K, so the dataset would not enter the average either way |
| Dota 2 | game mode | unordered, removed | category codes |
| Census-Income | industry, occupation, own business and veterans codes | unordered, removed | stored as numbers, but they are category codes |
