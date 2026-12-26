# ALB

This study benchmarks 28 antimicrobial peptide (AMP) predictors across four peptide length ranges and five positive-to-negative ratios. The study compares three ensembles built from nine predictors and evaluates them on peptides first reported in 2024–2026.

The five [Excel workbooks](data/) contain the sequences, reference labels and per-sequence predictions for all 20 benchmark datasets and five temporal validation datasets. To run PeptideCheck on a desktop, go directly to [Release](#release).

## Repository contents

| Location | Contents |
|---|---|
| [data](data/) | Five original workbooks, a [worksheet index](data/index.tsv) and file checksums |
| [data/splits](data/splits/) | Fixed training membership, temporal positive screening records and negative fragment coordinates |
| [docs](docs/) | [Predictor access dates and model identifiers](docs/predictors.tsv), [checkpoint hashes](docs/local_checkpoints.sha256) and [data preparation notes](docs/data.md) |
| [config/study.json](config/study.json) | Length ranges, class ratios, feature order, thresholds, forest settings and bootstrap configuration |
| [scripts](scripts/) | Workbook preprocessing, dataset construction, predictor ranking, ensemble training, evaluation and statistical comparisons |
| [model](model/) | Trained RF_Meta 1:5 and inference code |

## Datasets

Each workbook corresponds to one positive-to-negative ratio. The first four worksheets cover 2–9, 10–25, 26–50 and 51–100 amino acids (AA), respectively. The fifth contains the 10–25 AA temporal validation subset and predictions from the ensembles trained at the corresponding ratio.

| Workbook | Benchmark ratio | Temporal positives | Temporal putative negatives |
|---|---:|---:|---:|
| [1to1.xlsx](data/1to1.xlsx) | 1:1 | 382 | 382 |
| [1to2.xlsx](data/1to2.xlsx) | 1:2 | 382 | 764 |
| [1to5.xlsx](data/1to5.xlsx) | 1:5 | 382 | 1,910 |
| [1to10.xlsx](data/1to10.xlsx) | 1:10 | 382 | 3,820 |
| [1to20.xlsx](data/1to20.xlsx) | 1:20 | 382 | 7,640 |

## Install dependencies

The analysis scripts use Python 3.13.5. From the repository root, install the pinned packages in a fresh environment.

```bash
python -m pip install -r requirements.txt
```

## Run

All reference labels and predictor outputs are read from the five workbooks. The split files supply training row order and provenance. They do not contact prediction servers. Generated files are written to `results/`.

```bash
python scripts/prepare.py
python scripts/construct.py
python scripts/benchmark.py
python scripts/ensemble.py
```

1. **Prepare the data.** Verify the workbook checksums and export each worksheet as a compressed, tab-separated table.
2. **Construct the datasets.** Rebuild the benchmark, temporal and training FASTA files from the recorded selections.
3. **Select the ensemble members.** Rank predictors by Matthews correlation coefficient (MCC) for each benchmark. Intersect the five top-ten lists for 10–25 AA to obtain the nine members in `members.tsv`.
4. **Train and evaluate.** Calculate voting weights, fit one RF_Meta model per training ratio and compare EqualVote, WeightedVote and RF_Meta across all five test ratios. See `weights.tsv`, `ensemble.tsv.gz`, `performance.tsv` and `mean_mcc.tsv`.

To run the optional paired bootstrap comparisons after these steps, use `python scripts/paired_bootstrap.py`. The script writes `balanced_pairs.tsv` and `temporal_pairs.tsv`.

## Trained model

[RF_Meta 1:5](model/rf5.npz) uses the nine predictor outputs. After the preparation step, run the following command on the temporal sheet exported from [1to5.xlsx](data/1to5.xlsx).

```bash
python model/predict.py results/temporal/1to5.tsv.gz results/rf5.tsv
```

For another tab-separated input file, use the same ID, sequence and nine predictor column names. The output retains the sequence ID and sequence and adds the AMP probability and predicted label. The desktop application accepts raw sequences and FASTA files.

## Release

Download **PeptideCheck 1.0.0** from [GitHub Releases](https://github.com/IBHFLab/ALB/releases). No separate Python environment is required.

- **Windows x64** — Extract `PeptideCheck-1.0.0-win32-x64.zip` and double-click `PeptideCheck.exe` inside the extracted folder.
- **Ubuntu or Debian x64** — Install `peptidecheck_1.0.0_amd64.deb` with the system package installer, then open **PeptideCheck** from the applications menu.
- **Linux x64 portable** — Open a terminal in the download directory and run the following commands.

```bash
tar -xzf PeptideCheck-1.0.0-linux-x64.tar.gz
cd PeptideCheck-linux-x64
./PeptideCheck
```
