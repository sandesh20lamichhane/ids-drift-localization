# Result tables for notebook 55 (RA16): which reference ranking recovers planted drift

Pre-registration: `reports/advisor_notes/PREREG_55_reference_accuracy.md`, commit `f715371` (frozen together with notebook 54). Implementation commit: `fa40695`. The run finished on 29 December 2026: 384 cells, 16 datasets.

- `55_tests.csv` holds the four primary tests (P1 to P4), the exploratory tests (X1 to X8) and the robustness variants. The primary unit is the dataset.
- `55_raw.csv`, `55_vs_reference.csv`, `55_stability.csv` and `55_agreement.csv` hold evaluation scores per cell. They contain no traffic records.
- In `55_cells.csv`, column `S` lists the positions of the planted **features**, not rows.
- `55_run_meta.json` and `55_versions.json` record the commits and library versions.

Notebook 56 audited these files. All of them match the SHA-256 hashes in its manifest. The datasets are the 16 of PB16, so this is not an independent replication.

Not included: per-feature score archives (`scores/`), data pools (`pools/`), completion markers (`done/`) and the package listings of the Colab sessions.

Check the copy with `sha256sum -c SHA256SUMS`.
