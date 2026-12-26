"""Rebuild FASTA panels from the frozen selections. No random draws."""
from study import BANDS, RATIOS, OUT, panel, read, training_panel


def write_fasta(df, name):
    folder = OUT/'fasta'
    folder.mkdir(parents=True, exist_ok=True)
    with (folder/name).open('w', encoding='utf8', newline='\n') as stream:
        for r in df.itertuples():
            stream.write(f'>{r.ID} label={r.Label}\n{r.Sequence}\n')


def main():
    positive = read('data/splits/positive_screen.tsv.gz')
    negative = read('data/splits/negative_draws.tsv.gz')
    accepted = set(positive.loc[positive.Include == 1, 'ID'])
    temporal = read(OUT/'temporal_inputs.tsv.gz')
    if accepted != set(temporal.loc[temporal.Label == 1, 'ID']):
        raise ValueError('Check positive IDs')
    if set(negative.ID) != set(temporal.loc[temporal.Label == 0, 'ID']):
        raise ValueError('Check negative IDs')
    for band, count in BANDS.items():
        low, high = map(int, band.split('-'))
        fixed = None
        for k in RATIOS:
            df = panel(band, k)
            positives = set(df.loc[df.Label == 1, 'Sequence'])
            if fixed is None:
                fixed = positives
            if len(positives) != count or fixed != positives or len(df) != count*(1+k):
                raise ValueError(f'Check the composition of {band} at 1:{k}')
            if not df.Sequence.str.len().between(low, high).all():
                raise ValueError('Sequence outside the designated band')
            write_fasta(df, f'{band}_1to{k}.fasta')
    for k in RATIOS:
        ratio = f'1:{k}'
        subset = temporal[temporal.Ratios.str.split(',').map(lambda x: ratio in x)]
        official = read(OUT/f'temporal/1to{k}.tsv.gz')
        if set(subset.Sequence) != set(official.Sequence) or len(subset) != 382*(k+1):
            raise ValueError(f'Check the frozen temporal selection for {ratio}')
        write_fasta(official, f'temporal_1to{k}.fasta')
        train = training_panel(k)
        if set(train.Sequence) & set(temporal.Sequence):
            raise ValueError('Training and temporal panels overlap.')
        write_fasta(train, f'training_1to{k}.fasta')


if __name__ == '__main__':
    main()
