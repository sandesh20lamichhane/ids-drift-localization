# Notebook 56B: dated correction to the audit of notebook 56

`20261230T023905Z_after-55/` is the run of 30 December 2026. Start with `RESULTS_56B.md`. All 37 checks passed. The audit code of notebook 56 was used unchanged at commit `59400c6`.

| File | Contents |
|---|---|
| `RESULTS_56B.md` | what happened to each of the 16 findings, and what remains open |
| `56B_dispositions.csv`, `56B_checks.csv`, `56B_first_pass_checks.csv` | findings and checks, with the first pass before two manuscript numbers were corrected |
| `56B_direction_counts.csv`, `56B_intervals.csv` | the 26 direction counts and the confidence intervals, recomputed |
| `56B_fslnet_training_documentation.csv`, `56B_fslnet_dataset_overlap.csv`, `56B_fslnet_by_source.csv` | what is known about FSL-Net's training data |
| `56B_claims_inline_tables.csv`, `56B_claims_register_format56.csv` | numbers of the manuscript with their sources |

**Scope of the claims check.** The register finds decimals, percentages, counts of the form "n of m" and powers of ten in the text: 567 numbers. Where `RESULTS_56B.md` says "every number", it means these. It does not cover about 300 plain whole numbers, mostly sample sizes, seeds and settings, or numbers written as words. They will be added when the register is rebuilt after the last experiments.

**FSL-Net's data.** `RESULTS_56B.md` calls the 1,032 OpenML tables training datasets. More exactly, FSL-Net used 1,400 datasets, 1,032 from OpenML and 368 simulated: 1,350 for training and 50 for validation.

**Not included.** `56B_claims_register.csv` quotes sentences of the unpublished manuscript. It will be released in its final form after the last experiments.

**Code.** `update_code/56B/` and `update_code/56B_audit_correction.ipynb`. The program also reads the LaTeX source of the manuscript, which is not in this repository, so the claims checks cannot be repeated from here alone.
