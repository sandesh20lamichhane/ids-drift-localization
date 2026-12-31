# When Reference Rankings Reverse Comparisons of Feature-Level Drift Localizers

Sandesh Lamichhane
Department of Computer Science and Information Technology,
Yenepoya (Deemed to be University), Bengaluru, India

This repository holds the revised study: six pre-registered experiments (notebooks 29 to
33) with their raw per-cell results, statistical analysis (34) and test ledger, and seven
pre-registered follow-up experiments (notebooks 51 to 55, 57 and 58) with their result tables.
Notebook 56 is the statistical and reproducibility audit, and notebook 56B is its dated
correction. The pipeline and
results of the earlier paper (notebooks 00 to 28, Zenodo releases v1.0.1 and v1.1.0) are
unchanged and described in the last section.

## What the revised study tests
Drift localizers return one score per feature, and the top-ranked features are reported
as drifted. On real data the changed features are unknown, so an evaluation needs a proxy.
The study tests one such proxy, a reference ranking of the features, and changes only the
reference while the data, the candidate rankings and the scoring rule stay fixed. It
(i) plants covariate, dependency and concept drift on known feature sets in 16 tabular
datasets and scores both the references and the localizers against them; (ii) measures how
the comparison between a marginal test (KS) and SHAP attributions of a domain classifier
changes between a Wasserstein and a domain-SHAP reference, on nine attack families from
three intrusion-detection datasets and on 15 other datasets with natural drift; and
(iii) repeats this with the SHAP reference of another tree model.

## Experiments
Each pre-registration was committed before its experiment ran; the notebook checks the
commit hash. Pre-registrations are in `reports/advisor_notes/`, notebooks and results in
`update_code/`.

| ID | Notebook | Pre-registration | Commit | Results (`update_code/results/`) | Primary unit | Role |
|---|---|---|---|---|---|---|
| PB3 | `29_planted_benchmark_v2.ipynb` | `PREREG_29_planted_v2.md` | `e426400` | `29_planted_v2_raw.csv` | cell | supporting |
| RD1 | `30_real_drift_references.ipynb` | `PREREG_30_real_drift.md` | `c644e80` | `30_*.csv` | family x prevalence x seed | superseded |
| RD2 | `31_disjoint_reference.ipynb` | `PREREG_31_disjoint_reference.md` | `9786606` | `31_*.csv` | family | superseded |
| RD3 | `31B_row_independent_rerun.ipynb` | `PREREG_31B_row_independent.md` | `0734147` | `31B_rerun/` (first run: `31B_run1/`) | family | primary (real drift) |
| PB6 / GAS | `32_non_security.ipynb` | `PREREG_32_non_security.md` | `ec37a79` | `32/` | cell / batch | supporting |
| PB16 | `33_nonlinear_redundancy.ipynb` | `PREREG_33_nonlinear_redundancy.md` | `ed143c4` | `33/` | dataset | primary (planted) |
| Analysis 34 | `34_final_statistics.py` (Colab: `34_final_statistics.ipynb`) | none (analysis of the above) | | `34/` | | final statistics |

RD1 and RD2 are kept because two flaws were found in turn: in RD1 rows used to build a
reference could also appear in an evaluated window, and in RD2 one original record
could enter both the oracle's training and its SHAP rows. RD3 closes both. The RD3
first run (`31B_run1/`) and the seeded rerun (`31B_rerun/`) agree for every model except
the MLP, whose permutation SHAP was unseeded in the first run; the rerun is primary.

### Follow-up experiments and audit (notebooks 51 to 58)
These were designed after the results of notebooks 29 to 34 were known. Notebook 57 was designed after the
results of notebooks 51 to 56B were also known, and notebook 58 after those of notebook 57. Tables are in
[`update_code/results/51-54_tables/`](update_code/results/51-54_tables/), whose README lists
the source commit and code fingerprint of each run, and in
[`update_code/results/55/`](update_code/results/55/),
[`update_code/results/57/`](update_code/results/57/) and
[`update_code/results/58/`](update_code/results/58/).

| Notebook | Question | Pre-registration | Commit | Primary unit | Status |
|---|---|---|---|---|---|
| `51_natural_drift.ipynb` | reference switching on natural drift in 15 non-security datasets | `PREREG_51_natural_drift.md` | `2bec45d` | dataset | tables released |
| `52_attribution_methods.ipynb` (AT16) | planted benchmark with Integrated Gradients and conditional SHAP | `PREREG_52_attribution_methods.md` | `2bec45d` | dataset | tables released |
| `53_architectures_shift_size.ipynb` (NS16) | planted benchmark with neural domain classifiers and several shift sizes | `PREREG_53_architectures_shift_size.md` | `2bec45d` | dataset | tables released |
| `54_independent_references.ipynb` | reference switching with references from another model class or attribution method | `PREREG_54_independent_references.md` | `f715371`, addendum `ed6ed8d` | attack family | tables released |
| `55_reference_accuracy.ipynb` (RA16) | which reference ranking recovers planted drift | `PREREG_55_reference_accuracy.md` | `f715371` | dataset | tables released |
| `56_final_audit.ipynb` | statistical and reproducibility audit | none (audit; `PLAN_56_implementation.md`) | | | done, see [`results/56/`](update_code/results/56/) |
| `56B_audit_correction.ipynb` | dated correction to 56 | none (audit) | | | done, see [`results/56B/`](update_code/results/56B/) |
| `57_cross_model_references.ipynb` | whether the SHAP lead on natural drift survives a reference from the other tree model | `PREREG_57_cross_model_references.md` | `22c87d8` | dataset | tables released |
| `58_feature_removal.ipynb` | attack-family results without artefact and coded features (descriptive) | `PREREG_58_feature_removal.md` | `acbdc72` | attack family | tables released |

Notebook 54 reuses the families and windows of RD3, and notebooks 52, 53 and 55 reuse the 16
PB16 datasets, so none of these four is an independent replication. Notebook 57 reuses the
datasets, events and rows of notebook 51, and notebook 58 the families and rows of notebook 54,
so they are not either. Row indices, per-feature
score archives and run logs are not included.

## Where the numbers come from
`update_code/results/34/` is produced by `update_code/34_final_statistics.py` from the raw
files of notebooks 29 to 33:

| File | Contents |
|---|---|
| `34_ledger.csv` | all 292 pre-registered tests of notebooks 29 to 33: units, mean difference, Hodges-Lehmann shift, exact-inversion 95% interval, exact signed-rank p, Holm-adjusted p, smallest attainable (family-aware) Holm p, verdict |
| `34_verification.csv` | each test recomputed from raw data against the value the notebook stored (168 rows) |
| `34_real_drift_levels.csv`, `34_real_drift_families_31B.csv`, `34_leave_one_out_31B.csv` | real-drift levels, per-family gaps and reversals, leave-one-family/dataset-out tests |
| `34_planted_methods_33.csv`, `34_planted_by_condition_33.csv`, `34_planted_best_counts_33.csv` | planted-benchmark levels |
| `34_per_model_33.csv`, `34_dependency_pairs_33.csv`, `34_lodo_33*.csv` | per-model tests, comparisons among multivariate localizers, leave-one-dataset-out |
| `34_chance_*.csv`, `34_twins_grouped_by_dataset.csv`, `34_consistency_planted*.csv` | chance-adjusted scores, twin grouping rates, consistency with the earlier benchmarks |
| `34_power.csv` | minimum detectable effects and attainable floors per test |
| `34_tables.tex`, `34_run_meta.json` | publication tables and input checksums (new runs also record library versions) |

Analyses that were not pre-registered (chance adjustment, twin-aware precision, per-model
breakdowns in PB16, comparisons among multivariate localizers) are labelled exploratory
in these files.

`update_code/results/supplement/` is produced by `update_code/supplementary_analyses.py`.
It runs no experiment. It recomputes, from raw files that already exist, the supplementary
results of the revised paper:

| File | Contents |
|---|---|
| `S_shift_size.csv`, `S_shift_size_by_dataset.csv` | KS versus domain-SHAP on planted covariate drift by shift size and prevalence (notebooks 29, 32 and 33) |
| `S_neural.csv` | domain-SHAP minus KS under the Wasserstein reference by model class: earlier notebooks 13, 14, 25 beside the row-disjoint rerun 31B |
| `S_sweep.csv` | redundancy sweep of the earlier notebook 12 (planted concept target, one correlated partner per planted feature) |
| `S_geometry.csv`, `S_stability.csv`, `S_explainer.csv` | redundancy geometry (notebooks 07g, 09, 23 and 31B), self-stability of rankings (07d, 13, 25), TreeSHAP versus permutation SHAP (13b, 14, 25b) |
| `S_checks.csv` | each recomputed number checked against the summary JSON the original notebook wrote (74 checks; the script stops if one differs) |

The raw files of the earlier exploratory notebooks it reads are copied unchanged into
`update_code/results/earlier/` from `reports/tables/` and `data/processed/`, so the
revised study's folder is self-contained. Those notebooks used designs that the
pre-registered experiments replaced; their results are exploratory.

## Reproduce
The statistics (34) and figures of notebooks 29 to 33 need only the files in this repository:

```bash
pip install numpy pandas scipy matplotlib scikit-learn
python update_code/34_final_statistics.py --results update_code/results --out /tmp/34
python update_code/supplementary_analyses.py --results update_code/results --out /tmp/supplement
python update_code/figures/make_figures.py update_code/results /tmp/figs
python update_code/figures/rebuild.py . /tmp/paper_tables_figures
```

The first command regenerates analysis 34. Its ledger contains 292 rows. The
verification CSV compares 168 entries to stored notebook summaries. Check the
ledger with `python update_code/verify_34_ledger.py /tmp/34/34_ledger.csv`. This
checks the test keys, exact p-values, adjusted exact p-values, intervals, verdicts
and other fields with a relative numeric tolerance of 1e-12. The script reports
differences in `p_auto` and `p_holm_auto` separately because SciPy's automatic
signed-rank method varies by version. The ledger uses the exact adjusted p-values
for verdicts. Software metadata and the formatting of floating point values can
also differ. The second command regenerates the supplementary tables. The third
draws the study figures. The fourth writes the 17 generated LaTeX tables and all six
figures of the paper and its supplement, including the follow-ups (notebooks 51 to 55, 57
and 58), into a new folder. In Colab, `update_code/figures/paper_figures.ipynb` draws the
six figures from this repository and checks the plotted numbers. The figures of the paper
are in `update_code/figures/paper/`; see [`update_code/figures/README.md`](update_code/figures/README.md).

A verification run on Python 3.12.5 with NumPy 2.1.0, pandas 2.2.2,
SciPy 1.16.3 and scikit-learn 1.6.1 reproduced the archived ledger byte for
byte. Changing SciPy to 1.14.1 changed some automatic p-values. The exact
p-values, exact Holm adjustments and verdicts matched in all 292 rows under
both versions. These are replay environments. The archived metadata lacks
the original version information.

For the post hoc RD3 Attempted-flow tables, run
`python update_code/verify_attempted_tables.py`. The
[aggregate files and replay instructions](update_code/results/31B_attempted/)
describe which checks require locally regenerated indices.

The experiments ran on Google Colab with this repository at
`/content/drive/MyDrive/phd_thesis`; each notebook installs SHAP, XGBoost and FSL-Net
(`git+https://github.com/AI-sandbox/FSL-Net`) in its first cell, writes to
`update_code/results/`, checkpoints its raw CSV and resumes after a disconnect.
Notebooks 32 and 33 download HIGGS, MiniBooNE and the OpenML tables from OpenML and the
Gas Sensor Array Drift data from the UCI repository.

## Deviations from the pre-registrations
- The PB16 pre-registration specified an exact signed-rank test; the notebook used
  SciPy's automatic method, whose handling of ties and zeros depends on the version.
  Analysis 34 recomputes every test exactly; no pre-registered verdict at the primary
  unit changes (`34_verification.csv`).
- The MLP's permutation SHAP was unseeded in notebooks 29 to 31, so those MLP rows are not
  exactly reproducible; the RD3 rerun is seeded.
- Notebook 51: constant features are placed in their own redundancy group (deviation 1,
  commit `757371d`). The first run stopped at event 11 on such a feature and resumed after the fix.
  The ten finished events are unaffected.

## Corrections found by the audit (notebooks 56 and 56B)
None of these changes a p-value, a verdict or a conclusion.
- Notebook 33, test P2: the upper end of the 95% interval is 0.09375, not 0.096. A rounding
  step had broken an exact tie. `34_ledger.csv` keeps the value as it was produced.
- Notebooks 52 and 53: ten direction counts in the notebooks' own summary files counted an
  exact tie as a win or a loss. The files marked `corrected` give the exact counts. No test
  used the summary files.
- Of the 292 tests of notebooks 29 to 33, seven have a confidence set that is not one
  interval. In 288 the interval excludes zero exactly when p < 0.05; the four exceptions
  have an end at exactly zero.

## Data
Datasets are not redistributed and remain subject to their distributors' terms. The
intrusion-detection datasets are the corrected CICIDS2017 (Engelen et al., 2021),
CSE-CIC-IDS2018 (Liu et al., 2022) and UNSW-NB15; `notebooks/00_setup/` fetches and
converts them.

## License
Code: MIT (see `LICENSE`). Dataset licenses remain with their original distributors.

## Earlier version of the study (notebooks 00 to 28)
The first version of the paper, "When Does SHAP-Based Drift Localization Beat a Simple
Statistical Test? A Pre-Registered Evaluation Across Three Intrusion Detection
Datasets", is archived on Zenodo: [10.5281/zenodo.21856843](https://doi.org/10.5281/zenodo.21856843)
(latest version). Release v1.1.0 ([10.5281/zenodo.23134044](https://doi.org/10.5281/zenodo.23134044))
includes notebook 28; v1.0.1 ([10.5281/zenodo.21856844](https://doi.org/10.5281/zenodo.21856844))
is the earlier snapshot. The rest of this section describes that version.

### What the earlier paper tests
When a deployed IDS degrades under drift, can SHAP-based signals tell an operator
*which features* drifted, better than a label-free per-feature Kolmogorov–Smirnov
(KS) test? We compare KS, a conditional KS baseline, domain-classifier SHAP,
permutation importance, auxiliary-detector SHAP and a dual-model SHAP divergence on
the corrected CICIDS2017, UNSW-NB15 and the corrected CSE-CIC-IDS2018, with random
forest, XGBoost and MLP models. Drift is either real (leave-one-attack-family-out
injection, or the dated attack days of CICIDS2017) or planted on real flow vectors,
so that the drifted features are known.

### Where each result in the paper comes from

| Paper element | Notebook | Output files |
|---|---|---|
| Fig. 1, P(X) stability of the concept arm | `02_phase1_synthetic/f001_pxstability_check` | `data/processed/f001_pxstability.json` |
| Fig. 2, drift premise (recall collapse) | `01_phase0_foundation/06_baseline_rf_per_day` | `reports/tables/06_baseline_metrics.csv`, `phase1_06_baseline.json` |
| Sec. 4.2, planted ground truth (CICIDS2017 testbed) | `03_phase1_cicids/07e_drift_regime_testbed` | `phase1_07e_regime_testbed.json` |
| Sec. 4.2, planted ground truth (three datasets, pre-registered) | `09_revision/28_known_gt_benchmark` | `28_known_gt_raw.csv`, `28_known_gt_summary.csv`, `28_known_gt_tests.csv` |
| Fig. 3, dual vs. auxiliary SHAP | `03_phase1_cicids/07_localization_dual_shap` | `07_localization_raw.csv`, `phase1_07_localization.json` |
| Fig. 4, ground-truth modality | `03_phase1_cicids/07c_ks_vs_shap_localization` | `phase1_07c_ks_vs_shap.json` |
| Fig. 5, instability vs. disagreement | `03_phase1_cicids/07d_disagreement_stability` | `phase1_07d_disagreement.json` |
| Fig. 6, identifiability under redundancy | `03_phase1_cicids/07g_decorrelated_limit`, `07h_degeneracy_diagnostic`, `05_phase3_generalization/12_mlp_identifiability_sweep` | `phase1_07g_*.json`, `phase1_07h_*.json`, `phase3_12_*.json` |
| Redundancy geometry table (Sec. 4.6) | `07h_degeneracy_diagnostic` (CICIDS2017), `04_phase2_multidataset/09_unsw_geometry_localization`, `08_phase6_cse2018/23_cse2018_geometry` | `phase1_07h_*.json`, `phase2_09_unsw_geometry.json`, `phase6_23_cse2018_geometry.json` |
| Cross-model benchmark table (Sec. 4.7) | `04_phase2_multidataset/10b_drift_localization_benchmark`, `05_phase3_generalization/13_mlp_unsw_benchmark`, `14_mlp_cicids_benchmark`, `08_phase6_cse2018/25_cse2018_benchmark` | `13_mlp_unsw_model_summary.csv`, `14_cicids_raw.csv`, `25_cse2018_model_summary.csv` |
| Figs. 7–8, UNSW-NB15 and CSE-CIC-IDS2018 benchmarks | `13_mlp_unsw_benchmark`, `25_cse2018_benchmark` | `reports/figures/13_*.pdf`, `reports/figures/25_*.pdf` |
| Fig. 9, CSE-CIC-IDS2018 redundancy | `23_cse2018_geometry` | `reports/figures/23_cse2018_redundancy_hist.pdf` |
| Fig. 10, explainer control and drift marginality | `05_phase3_generalization/13b_explainer_control`, `08_phase6_cse2018/25b_cse2018_explainer_control` | `phase3_13b_*.json`, `phase6_25b_*.json` |
| Significance table (Sec. 4.10) | `99_paper_figures/15b_significance_tests_three_datasets` | `15_significance_tabsig.csv`, `15_significance_pairs.csv`, `15_tabsig.tex` |
| Significance table, Holm-adjusted p column | `99_paper_figures/15c_holm_correction.py` | `15_significance_tabsig_holm.csv` |

Tables are under `reports/tables/`, JSON summaries under `data/processed/`, figures
under `reports/figures/`. Figure and section numbers follow that version of the paper.

### Layout
- `notebooks/` — the pipeline, run in numeric order (Google Colab)
  - `00_setup/` — download, parquet conversion, CSE-CIC-IDS2018 conversion
  - `01_phase0_foundation/` — dataset characterization, frozen-detector baseline
  - `02_phase1_synthetic/` — P(X)-stability check of the concept arm
  - `03_phase1_cicids/` — CICIDS2017 localization, testbed (07e), identifiability (07g, 07h)
  - `04_phase2_multidataset/` — UNSW-NB15 geometry and benchmark
  - `05_phase3_generalization/` — MLP infrastructure, sweep, benchmarks, explainer control
  - `07_phase5_adaptation/` — streaming, triggers, cost. Thesis material, not used in the paper.
  - `08_phase6_cse2018/` — CSE-CIC-IDS2018 geometry, baseline, benchmark, controls
    (notebooks 26–27 here are thesis material, not used in the paper)
  - `09_revision/` — `28_known_gt_benchmark.ipynb`, planted-ground-truth benchmark
    across all three datasets (revision experiment)
  - `99_paper_figures/` — significance tests. `15_significance_tests` is the
    earlier two-dataset version; `15b_significance_tests_three_datasets` produces
    the significance table; `15c_holm_correction.py` adds its Holm column.
- `src/` — shared helpers (loaders, localization, seeding)
- `reports/tables/`, `data/processed/` — result CSVs and JSON summaries
- `reports/figures/` — every figure, PDF and PNG
- `reports/advisor_notes/` — pre-registrations (`PREREG_*.md`), addenda A1–A6,
  decisions log, findings log, data cards
- `tests/` — smoke tests

### Pre-registration
Each experiment's predictions and gates were committed to this repository before it
was run; the commit hash is recorded in the corresponding notebook or addendum. The
revision benchmark is pre-registered in `reports/advisor_notes/PREREG_known_gt.md`
at commit `431365b`, before notebook 28 was run. That commit is in the history of
release `v1.1.0`; the history of `main` was later rewritten to correct commit
authorship only, with no change to any file. The executed notebook differs from
the committed one only in the line that records that hash.

### Data
Datasets are **not** redistributed here and remain subject to their distributors'
terms. `notebooks/00_setup/02_download_data.ipynb` fetches CICIDS2017 and the
corrected releases (Engelen et al., 2021; Liu et al., 2022) and UNSW-NB15;
`05_convert_cse2018.ipynb` converts CSE-CIC-IDS2018.

### Reproduce
The notebooks were run on Google Colab (high-RAM runtime) with this repository placed
at `/content/drive/MyDrive/phd_thesis`:

```python
from google.colab import drive
drive.mount('/content/drive')
!git clone https://github.com/sandesh20lamichhane/ids-drift-localization /content/drive/MyDrive/phd_thesis
%cd /content/drive/MyDrive/phd_thesis
!pip install -q -r requirements.txt
```

Then open each notebook and run all cells, in numeric order. Long grids checkpoint
their raw CSV and resume after a disconnect.

The helpers in `src/` read the root from the `THESIS_ROOT` environment variable when
it is set, so the result files can also be inspected outside Colab:

```bash
pip install -r requirements.txt pytest
THESIS_ROOT=$PWD python -m pytest tests
python notebooks/99_paper_figures/15c_holm_correction.py   # recomputes the Holm column
```
