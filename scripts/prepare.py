"""Export the 25 sheets without changing membership or re-running any predictor."""
import csv
import gzip
import hashlib

from openpyxl import load_workbook
from study import BANDS, OUT, ROOT, RATIOS, read, save


def export(workbook, record):
    sheet = workbook[record.Sheet]
    rows = sheet.values
    header = list(next(rows))
    header[2] = 'Label'
    header = ['TriNet__label' if h == 'TriNet_label' else h for h in header]
    if len(header) != record.Columns:
        raise ValueError(record.Sheet)
    path = OUT / record.Export
    path.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    with gzip.open(path, 'wt', encoding='utf8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        for row in rows:
            sample, raw, label, *values = row
            seq = ''.join(raw.split()).upper()
            if seq in seen or not seq or set(seq)-set('ACDEFGHIKLMNPQRSTVWY'):
                raise ValueError(f'Invalid or duplicate sequence in {record.Sheet}: {sample}')
            if label not in (0, 1):
                raise ValueError(f'Invalid label for {sample}')
            seen.add(seq)
            writer.writerow([sample, seq, label, *values])
    if len(seen) != record.Rows:
        raise ValueError(f'Unexpected number of rows in {record.Sheet}')


def main():
    index = read('data/index.tsv')
    for line in (ROOT/'data/SHA256SUMS.txt').read_text().splitlines():
        digest, name = line.split()
        path = ROOT/'data'/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Workbook checksum failed: {name}')
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            for entry in index[index.Workbook == name].itertuples():
                export(workbook, entry)
        finally:
            workbook.close()
        print('Exported', name)
    # Combine the five fixed temporal subsets using their actual full sequences.
    frames = {k: read(OUT/f'temporal/1to{k}.tsv.gz') for k in RATIOS}
    ids = {k: set(frame.Sequence) for k, frame in frames.items()}
    base = frames[max(RATIOS)].copy()
    for k, frame in frames.items():
        if len(frame) != 382*(1+k) or not ids[k].issubset(set(base.Sequence)):
            raise ValueError(f'Invalid temporal subset 1:{k}')
    base['Ratios'] = [','.join(f'1:{k}' for k in RATIOS if s in ids[k])
                      for s in base.Sequence]
    outputs = [c for c in base if c.startswith(('EqualVote_', 'WeightedVote_', 'RF_Meta_'))]
    save(base.drop(columns=outputs+['Ratio']), 'temporal_inputs.tsv.gz')


if __name__ == '__main__':
    main()
