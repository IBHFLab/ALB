"""Score all 20 panels and intersect their five 10–25 AA top-ten sets."""
from study import BANDS, CFG, MEMBERS, RATIOS, evaluate, matrices, panel, pd, save


def main():
    rows, top = [], []
    for band in BANDS:
        for k in RATIOS:
            models, y, labels, scores = matrices(panel(band, k))
            table = pd.DataFrame([
                dict(group=band, ratio=k, predictor=m,
                     **evaluate(y, labels[:, j], scores[:, j]))
                for j, m in enumerate(models)])
            table['rank'] = table.MCC.rank(ascending=False, method='min').astype(int)
            table = table.sort_values('MCC', ascending=False, kind='stable')
            rows.append(table)
            if band == '10-25':
                top.append(set(table.head(CFG['top']).predictor))
    all_rows = pd.concat(rows, ignore_index=True)
    selected = set.intersection(*top)
    if selected != set(MEMBERS):
        raise ValueError(f'Unexpected intersection: {selected}')
    save(all_rows, 'benchmark.tsv')
    save(pd.DataFrame({'Model': MEMBERS}), 'members.tsv')
    print(len(all_rows), 'benchmark results calculated.', ', '.join(MEMBERS))


if __name__ == '__main__':
    main()
