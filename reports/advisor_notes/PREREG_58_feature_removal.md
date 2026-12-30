# Pre-registration: notebook 58, attack-family results without artefact and coded features

**30 December 2026. No model had been fitted on a reduced feature set when this file was written.**
It is frozen by the commit that adds it, together with `58_feature_sets.csv`. Any later change is a logged deviation.

Notebook: `58_feature_removal.ipynb`. Part A reproduces notebook 54 on the full feature sets. It may run before the freeze, because it only repeats known values. Part B fits the reduced feature sets. It starts only when this file and the feature table are found on GitHub, unchanged.

**The experiment is descriptive.** It has no significance tests, no p-values and no intervals. With three UNSW-NB15 families the smallest two-sided p-value of an exact signed-rank test is 0.25.

## 1. Questions

1. **Main.** On the three UNSW-NB15 families, what happens to the lead of domain-SHAP over KS under a cross-model SHAP reference when the time-to-live features, the coded categories and the TCP sequence numbers are removed and every model is refitted?
2. **Second.** In all nine attack families, do the matched switching gap and the matching effect keep their sign without these features?

### What it cannot show

- Which feature, or which group, causes a change when several are removed together.
- Why the CIC families favour KS. They have no time-to-live features.
- Why notebooks 54 and 57 differ. A changed sign on one dataset does not establish a difference between domains.
- Which localizer is right. Every score is agreement with a reference.

## 2. What is already known

Notebook 54, strict precision, mean over the families of a dataset. W, M and C are the leads of domain-SHAP over KS under the Wasserstein, same-model SHAP and cross-model SHAP references.

| Dataset | W | M | **C** | C, random forest localizer | C, XGBoost localizer | C at 10% | C at 50% |
|---|---|---|---|---|---|---|---|
| UNSW-NB15 (3 families) | -0.117 | +0.277 | **+0.158** | +0.247 | +0.070 | +0.183 | +0.133 |
| CICIDS2017 (2) | -0.225 | +0.038 | **-0.130** | +0.045 | -0.305 | -0.160 | -0.100 |
| CSE-CIC-IDS2018 (4) | -0.110 | +0.125 | **-0.194** | +0.015 | -0.403 | -0.150 | -0.238 |

- By family on UNSW-NB15, C is +0.045 (Exploits), +0.250 (Fuzzers) and +0.180 (Generic). For Exploits it is -0.010 at 10%, +0.100 at 50%, and -0.030 for the XGBoost localizer.
- Under group precision, C on UNSW-NB15 is +0.117.
- The matched switching gap and the matching effect are positive in all nine families, under both scores.
- A check without refitting has also been seen. After the three time-to-live features were deleted from the saved rankings, the nine-family gaps changed from +0.294 to +0.274 (same model), from +0.076 to +0.048 (cross-model SHAP) and from +0.163 to +0.141 (cross-model permutation). Notebook 58 is separate: it refits every model.

The split by dataset and by localizer was found after notebook 54 had been analysed. It is the reason for this experiment.

## 3. Feature sets

The full lists are in `58_feature_sets.csv`. Port numbers were never among the features.

| Arm | Data | Removed | Kept | Chance, 10/d |
|---|---|---|---|---|
| full | UNSW-NB15 | none | 42 | 0.238 |
| no_ttl | UNSW-NB15 | `sttl`, `dttl`, `ct_state_ttl` | 39 | 0.256 |
| no_codes_seq | UNSW-NB15 | `proto`, `service`, `state`, `stcpb`, `dtcpb` | 37 | 0.270 |
| no_ttl_codes | UNSW-NB15 | time-to-live features and `proto`, `service`, `state` | 36 | 0.278 |
| **reduced** (main) | UNSW-NB15 | all eight | 34 | 0.294 |
| random_58001 to random_58010 | UNSW-NB15 | eight others, ten fixed subsets | 34 | 0.294 |
| full | both CIC datasets | none | 82 | 0.122 |
| reduced | both CIC datasets | `protocol`, `icmp_code`, `icmp_type` | 79 | 0.127 |

- **TCP sequence numbers.** `stcpb` and `dtcpb` are TCP base sequence numbers. They are not categories, but their size has no meaning. They are removed with the coded features. The arm no_ttl_codes keeps them, so that *reduced* minus *no_ttl_codes* shows what their removal adds after the other six are gone.
- **CIC datasets.** The three fields are removed by name, even where a field is constant or has two levels. This is stricter than the rule of notebook 57, which kept fields with two levels. The observed levels are recorded. The `protocol` field of the CIC datasets and `proto` of UNSW-NB15 are not the same variable.
- **Random subsets.** They are drawn from the 34 UNSW-NB15 features outside the eight, in notebook 54's column order, with `default_rng(seed).choice(34, 8, replace=False)` for seeds 58001 to 58010. The ten lists were drawn before this file was committed and are fixed in the table. The same ten lists are used for all families, shares, evaluation seeds and models. No subset is drawn again.

## 4. What stays the same and what is refitted

- **Unchanged from notebook 54:** families, shares of attack rows (0.10 and 0.50), evaluation seeds 42, 1, 7, 13 and 99, every row and role, row order, scaling per column, K = 10, model settings, model and sampling seeds, and tie-breaking.
- **KS and Wasserstein:** the score of a feature does not depend on the other features. The top 10 is refilled from the retained features. The notebook checks that the scores do not change.
- **Refitted in every reduced arm:** the domain classifier of each localizer (random forest and XGBoost, one per evaluation seed) and both reference models, with their SHAP values.
- **Each arm is compared with its own references.** Changing the features can move both sides.
- **Left out:** the MLP, permutation importance and FSL-Net. They do not enter the questions.

### Group precision after removal

The redundancy groups are computed again in every arm, on its retained columns, from the scaling rows of notebook 54, with the same procedure and threshold (0.90). Removing a feature can change the groups. On the full set the groups must give notebook 54's group counts.

The chance level of group precision is the share of retained features that lie in a group touched by the reference's top 10. It is computed for every reference and arm. For strict precision it is 10/d.

## 5. Reproduce notebook 54 first

The full arm must give the same counts as notebook 54: KS and the domain-SHAP of both tree models, each under the Wasserstein reference and both SHAP references, in 9 families, 2 shares and 5 seeds. That is **810 records and 1,620 strict and group hit counts**, compared as whole numbers. Before that, the pool sizes, roles, windows, reference rows, held-out rows and feature order must equal the saved files of notebooks 31B and 54.

- **If rows, feature order, or KS against Wasserstein differ,** the notebook stops.
- **If only model scores differ,** Part B stays locked. The difference is investigated and written into the deviation log. The experiment continues only after a switch is set by hand.
- **Software:** the versions recorded by notebook 54 (NumPy 2.4.6, SciPy 1.16.3, pandas 2.2.3, scikit-learn 1.6.1, XGBoost 3.4.1, SHAP 0.54.1). No other set is tried.

**Lock.** Every Part B cell first checks the commit hash, both committed files, the freeze record and the replay table. **Saved settings** carry fingerprints of their input rows, features, settings, library versions and code. A setting made from anything else stops the notebook.

## 6. Quantities

W, M and C as in section 2, each with KS and domain-SHAP under the same reference. The matching effect is A = M - C. The switching gaps are M - W and C - W.

**Averaging.** The two directions (random forest localizer with XGBoost reference, and the reverse) are averaged first, then the five seeds, the two shares, and the families of a dataset. Every family has equal weight. All averages use exact fractions of whole hit counts.

**Main quantity:** C on UNSW-NB15 in the arm *reduced*, and its paired change from the full arm (+0.158).

**Always reported:**

1. C, M, W, A and both gaps, for every arm, family, dataset, direction and share, under strict and group precision.
2. The precision of each method itself, not only the lead.
3. The change from the full arm for every quantity.
4. Nine-family summaries: the three UNSW-NB15 families and the six CIC families, all in the arm *reduced*, with equal weight. A nine-family summary of no_ttl uses the full values of the six CIC families, which that removal cannot change, and says so.
5. Winner reversals against Wasserstein (strictly opposite signs) and ties.

A change within one direction also contains a change in KS's reference. KS cancels in A only after the two directions are averaged.

**Random control.** All ten signed changes of C, their median and range, next to the change in the arm *reduced*. The control describes ten particular subsets. It gives no threshold, no tail probability and no decision rule. The removed eight rank higher than most other features, so the control does not show what losing eight *important* features does.

**Diagnostics:** held-out accuracy and AUC of every classifier, split-half overlap of the references (not for the random arms), ties at the cut-off, constant columns, and rows that become identical after removal, within and across reference and evaluation roles. No setting is excluded after inspection.

**Expected records:** 810 for the full arm, 1,080 for the four UNSW-NB15 arms, 540 for the CIC arm and 2,700 for the random arms, **5,130 in total**. These are score records, not independent observations.

## 7. Wording fixed in advance

### Main question (strict precision, arm *reduced*, UNSW-NB15)

**Step 1.** If the mean C of the two directions has opposite signs, both are reported before any pooled sentence.

**Step 2.**

| Observed | Sentence |
|---|---|
| C positive in all three families | The lead remained positive in all three families after joint removal. |
| mean C exactly zero | The two methods tied on average after removal. |
| mean C negative | KS led on average after removal. |
| anything else with a positive mean | The mean remained positive, with variation across families. |

**Step 3.** The full mean, the reduced mean, their difference and the three family values always follow, also when the lead has nearly vanished. Group precision is reported beside it, and any difference in sign is named.

### CIC datasets

The reduced mean C is given for each CIC dataset separately. A statement about all security datasets is made only from these values and the UNSW-NB15 value together.

### Second question (strict precision)

The number of families with positive, zero and negative values is given for the matched gap and for the matching effect separately, and the number in which both are positive. "In all nine families" is written only if the number is nine. Every exception is named. Group precision is a separate sensitivity. The counts are not turned into a test.

### Not written, whatever the result

- That the time-to-live features, or any one group, caused the original lead or a change.
- That a lead is "unaffected" or "does not depend on" the features because its sign is unchanged.
- That a change is "significant", or outside or inside the range of the random control as if that were a test.

## 8. Files

- Public: hit counts, all tables, replay report, feature lists, group chance levels, diagnostics, versions and code fingerprints. Folder `results/58/public/`.
- Private: input rows, row indices and score vectors.
- Notebooks 31B, 54 and 57 and their results are not changed.

## 9. Tests made before the freeze

- **Synthetic data, whole notebook** (artificial data with the feature names and nine families of the real datasets, small models): replay gate, a jump to every Part B cell without a valid freeze, changed committed files, a changed replay, changed settings, code or feature lists, damaged files and a restart. Also every wording rule of section 7, and an independent recalculation of all family values, group chance levels and the control table from the saved scores.
- **Real data, full feature set only** (UNSW-NB15, 3 of 9 families): all rows and the feature order equal the saved files, and 270 of 270 records and 540 of 540 hit counts equal notebook 54. No reduced feature set was fitted on real data. The two CIC datasets were not available for this test; Part A checks them.

No further experiment is planned for this paper after notebook 58 unless it exposes an error.
