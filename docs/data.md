# Data and evaluation guide

## Scope

The archived workbooks are the starting point for reproducing the reported evaluation. The scripts use the original predictions and fixed sequence selections. The upstream database snapshots, third-party model training sets and remote prediction services are external resources.

## Sequence preparation

Benchmark positives came from APD3, dbAMP, DRAMP, DBAASP, LAMP2 and CAMPR4. The study screened candidates against available predictor training sequences, grouped them by length and clustered within groups at 70% sequence identity using CD-HIT. One representative per cluster was retained. The four groups contain 1,173, 2,279, 1,088 and 616 positives, in increasing length order.

Putative negatives came from reviewed UniProtKB/Swiss-Prot release 2026_04. The study preferred complete sequences of the target length and filled remaining quotas with contiguous fragments from eligible parent proteins. Screening included annotation filters, exact-match exclusion, CD-HIT-2D at 90% identity with 90% coverage of both sequences and within-group clustering at 90% identity. Negative quotas followed the positive length distribution. Same-length replacements had priority, with within-band substitutions where required. The final worksheet rows define membership for each ratio.

The temporal subsets share 382 positives. Their negative sets are nested. The largest subset contains 8,022 distinct sequences. Use full sequence identity for joins across files because IDs are local to a dataset. Keep residue order and distinguish isoleucine and leucine.

| File under `data/splits/` | Purpose |
|---|---|
| `positive_screen.tsv.gz` | Candidate IDs, inclusion flags, source identifiers and available publication evidence |
| `negative_draws.tsv.gz` | Temporal fragment IDs, parent accessions, one-based inclusive coordinates, parent hashes and within-length draw order |
| `training.tsv.gz` | Ordered Excel row numbers in the 10–25 AA worksheet of each ratio. Row 1 is the header. Preserve this order when fitting a seeded forest. |

The ratio-specific training subsets contain 1,425, 1,734, 1,743, 1,727 and 1,727 positives in ascending ratio order. Each subset has the corresponding multiple of putative negatives. Temporal sequences are excluded from fitting.

## Worksheet fields

- `ID` identifies the record. `Sequence` gives the amino acid sequence. The third column is the reference label. One denotes AMP and zero denotes a putative negative.
- Benchmark predictor columns contain scores or binary outputs. A paired `__label` column takes precedence for classification. Otherwise the decision threshold is 0.5 inclusive. The export standardizes the reference field to `Label` and the TriNet label suffix to `__label`. The main comparison uses the primary TriNet result and excludes the auxiliary TriNet_standard field.
- Temporal columns use `_Score` and `_Label`. AMPActiPred and both KreinAMP variants supply binary outputs. Each ensemble has a score and label.
- [predictors.tsv](predictors.tsv) distinguishes dated jobs from page checks. For MAPLE and MAI, it identifies local checkpoints. [local_checkpoints.sha256](local_checkpoints.sha256) lists the corresponding model files. Access records describe the study period and do not guarantee current website availability.

## Ensemble inputs and evaluation

The member order in [study.json](../config/study.json) is shared by training and inference. AMPActiPred and the two KreinAMP models contribute labels to RF_Meta. AI4AMP, Macrel, RF-AmPEP30, AntiBP3_SVC, AMP Scanner V2 and HydrAMP contribute scores. Each forest has 500 trees, maximum depth 5, a minimum of 20 samples per leaf and random seed 42. The AMP decision threshold is 0.5 inclusive.

EqualVote requires at least five positive votes. WeightedVote clips negative training MCCs to zero and normalizes the remaining weights to sum to one. Its decision threshold is strictly greater than 0.5 with a tolerance of 10⁻¹². The two voting methods use binary decisions.

The evaluation reports confusion counts, MCC, accuracy, sensitivity or recall, specificity, precision, F1, false positive rate, AUROC and average precision (AUPRC). Mean MCC gives equal weight to each of the five test ratios. EqualVote uses the same rule at every training ratio.

The optional statistical script resamples joint prediction vectors within classes. In the temporal analysis, all configurations share the same positive draws and each negative stratum enters at its first eligible ratio. The script uses 10,000 paired replicates and separate maximum standardized difference corrections for 853 balanced and 1,140 temporal comparisons. It reports percentile and simultaneous confidence intervals and adjusted P-values.
