# Paper 1 | Result tables for notebooks 51–54

**Audited by notebook 56, with the dated correction 56B** (see [`../56/`](../56/) and [`../56B/`](../56B/))

Keep these snapshots separate from any later corrections. The manifest fingerprints this copy. The tables support checking aggregated comparisons. They do not suffice for regenerating fitted rankings.

- Each raw CSV contains evaluation scores at the level of a method and experimental setting. The word raw refers to raw evaluation output. The files contain no input traffic records, row indices, trained models, checkpoint archives or Drive paths.
- Each tests CSV is a saved output. Use the identified primary unit, metric and test family. Within a family, p_holm is the adjusted value. Repeated seeds, windows and reference pairings do not increase the primary sample size.
- 51_reference_sizes reports the sizes available for the natural shifts. 54_stability includes both split-half overlap and agreement between different references. Filter measure to split_half for reproducibility.
- The two direction files marked corrected are derived from integer hits. Floating point residuals affected ten sign counts in the earlier direction summaries (52 B3, B4, B5, B8 and 53 T2, U1, U2, U3, U7, U9). T2 has 15 wins and one tie. The saved test tables already handle these ties. Preserve the original direction files in the research archive.
- The leave-one-out files (`51_`, `52_` and `53_leave_one_dataset_out`, `54_lofo`) repeat the tests with one dataset or attack family left out. `51_rw_stability` reports how stable the Wasserstein reference is. `54_winner_reversals` lists where the winner changes with the reference.
- Excluded from this release are all other experiment folders, row lists, logs, binary archives, gate details with private paths, and subsequent analyses. Audit errata are in `../56B/`.


## Source versions

The code cells in the five saved Colab copies match the linked repository versions. Notebook 51 started with the original version and resumed after the constant-feature fix. The links identify source matches. They cannot by themselves establish runtime package versions or the execution history of individual cells.

| Colab copy | Source commit | Code cells | Normalized code SHA-256 |
|---|---|---:|---|
| 51 original | [5bdc37b](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/5bdc37b8fcf69ae9ba66c7ed772c0f4df5ab8823/update_code/51_natural_drift.ipynb) | 11 | `590f5d7d5780b41efcc430e53be4da63bf4ab82b26bbeda11c3ed95f6bbf607a` |
| 51 resumed | [757371d](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/757371dc6746d1a0b4be6e92f80e8707f2ca4b99/update_code/51_natural_drift.ipynb) | 11 | `437bc5d25a0571a432ba6603f42c80ab3bcb1e94262eb87937176677cae7bee3` |
| 52 | [5bdc37b](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/5bdc37b8fcf69ae9ba66c7ed772c0f4df5ab8823/update_code/52_attribution_methods.ipynb) | 10 | `9fd1952bdc502e742ffba557c1a8189774e65185a111cb1235d67c875ce8065e` |
| 53 | [5bdc37b](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/5bdc37b8fcf69ae9ba66c7ed772c0f4df5ab8823/update_code/53_architectures_shift_size.ipynb) | 10 | `0327b87b98fe088ffd02cfe278747076b2bda470af65791c654a4bc19e3d1769` |
| 54 | [ed16a66](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/ed16a66ffdc9a25b9849d00174df36eeb99975d6/update_code/54_independent_references.ipynb) | 11 | `b0c1c4a4f63a14d84c31b8ccc92d9098208370119479c34221b487829af7e3b7` |

For each notebook, retain code cells in order. Join each cell's source, normalize CRLF to LF and strip trailing whitespace with Python rstrip(). Serialize the list of strings using Python json.dumps with separators (',', ':') and the default ASCII escaping. Hash the UTF-8 bytes with SHA-256. Outputs and notebook metadata are excluded.

[Plans for 51–53](https://github.com/sandesh20lamichhane/ids-drift-localization/tree/2bec45d2a3624044fc5ae52c18d6fe5360e3a13c/reports/advisor_notes) · [54 plan and addendum](https://github.com/sandesh20lamichhane/ids-drift-localization/blob/ed6ed8d68031582c8d5dc3a127447649dcafdd7e/reports/advisor_notes/PREREG_54_independent_references.md) · [54 implementation](https://github.com/sandesh20lamichhane/ids-drift-localization/commit/fa406952c7ae4a92e1ea9f30b8d7f2dac592ee4e)

The manifest covers the 18 CSV files. Twelve were released on 29 December 2026 and are unchanged. Six were added on 30 December 2026. Run `sha256sum -c SHA256SUMS` from this directory to verify them.
