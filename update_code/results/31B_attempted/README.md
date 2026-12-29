# RD3 Attempted flow counts

These are post hoc counts for the corrected CICIDS2017 and CSE-CIC-IDS2018 datasets. Each draw is counted, including repeated uses of the same flow. The analysis retained the original labels and did not refit a model. UNSW-NB15 has no Attempted flag.

## Rebuild Tables 13 and 14 from published outputs

Run `python update_code/verify_attempted_tables.py` at the repository root with Python 3.10 or newer. The script uses the standard library. It checks the counts against the per-category aggregates, reports the saved alignment status, sums the sample counts, and calculates the strict and grouped tree comparisons from `../31B_rerun/31B_raw.csv`. The table numbers refer to the 44-page manuscript draft.

## Check the original row assignments

The public CSVs suffice for checking the tabulation. Replaying the 162 row and score checks requires the same processed source files, ordering, setup metadata, family mapping and locally generated role and window indices from `31B_row_independent_rerun.ipynb`. The row-index archives are excluded. Configure the paths in `31B_attempted_count.ipynb` before running it in Colab. Its output goes to a separate replay folder. It reconstructs the Wasserstein samples from seeds and checks KS precision against the 31B scores.

## File descriptions

- `samples` contains exposure counts for each sample and partition.
- `roles` aggregates the underlying row pools. It contains no per-row identifiers.
- `by_category` partitions these counts by family or background and category.
- `summary` summarizes post samples by prevalence, family and sample type.
- `checks` contains the 162 recorded checks. Six local paths were reduced to filenames for release.
- `meta` gives the original run time stamp and totals. Five of the six result files are unchanged. The release notebook clears outputs and session metadata, uses a configurable example path and separate replay destination, shortens the logged paths and clarifies the introduction.
