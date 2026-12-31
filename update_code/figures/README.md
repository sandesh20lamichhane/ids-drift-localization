# Figures and generated tables of the paper

| File | Purpose |
|---|---|
| `paper_figures.ipynb` | draws all six figures in Colab from the released results; no Drive access or upload is needed |
| `fig_design.py` | Fig. 1, the study design: a methodological diagram drawn by code, without data |
| `make_figures.py` | all six figures: `python make_figures.py <results folder> <output folder>` |
| `make_tables.py`, `make_tables_followups.py`, `make_tables_xn15.py`, `make_tables_fr9.py` | the 17 generated LaTeX tables |
| `rebuild.py` | runs the table scripts and `make_figures.py`: `python rebuild.py <repository root> <new output folder>` |
| `posthoc_reference_checks.py` | two post hoc checks quoted in Sections 5 and 6.2 and in Section S6 of the supplement; `rebuild.py` does not run it, so run it separately: `python posthoc_reference_checks.py <results folder>` |
| `paper/` | the figures written by `paper_figures.ipynb`, as PDF and as PNG at 600 dpi |

| Figure in the paper | File | Data |
|---|---|---|
| Fig. 1 | `fig_design` | none |
| Fig. 2 | `fig_circularity` | `results/34/34_real_drift_families_31B.csv` |
| Fig. 3 | `fig_planted` | `results/34/34_planted_methods_33.csv`, `results/34/34_chance_by_dataset.csv` |
| Fig. S1 | `fig_perdataset` | `results/33/33_raw.csv` |
| Fig. S2 | `fig_sweep` | `results/earlier/12_mlp_identifiability_sweep_raw.csv` |
| Fig. S3 | `fig_top10` | `results/33/33_raw.csv` |

The figures use Arial or Liberation Sans. Other versions of matplotlib or of the font can shift text by a few pixels.
