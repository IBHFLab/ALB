"""Optional paired MCC comparisons for the balanced and temporal panels."""
from itertools import combinations

from study import BANDS, CFG, OUT, RATIOS, matrices, mcc, np, panel, pd, read, save

B = CFG['bootstrap']['replicates']


def counts(x, rng):
    # Preserve the joint decision vector when resampling a sequence.
    patterns, n = np.unique(x, axis=0, return_counts=True)
    draws = rng.multinomial(len(x), n / len(x), size=B)
    return np.vstack([x.sum(axis=0), draws @ patterns.astype(float)])


def compare(groups, filename):
    rows = []
    maxima = np.zeros(B)
    for group, (names, scores) in groups.items():
        for a, b in combinations(range(len(names)), 2):
            if scores[0, a] < scores[0, b]:
                a, b = b, a
            delta = scores[:, a] - scores[:, b]
            se = delta[1:].std(ddof=1)
            if se > 1e-12:
                maxima = np.maximum(maxima, abs(delta[1:] - delta[0])/se)
            rows.append([group, names[a], names[b], delta[0],
                         *np.quantile(delta[1:], [.025, .975]), se])
    critical = np.quantile(maxima, .95, method='higher')
    for row in rows:
        value, se = row[3], row[-1]
        adjusted = ((1 + np.sum(maxima >= abs(value)/se))/(B+1)
                    if se > 1e-12 else 1.)
        row.extend([value-critical*se, value+critical*se, adjusted])
    columns = 'Group A B Delta low high SE sim_low sim_high p_adj'.split()
    save(pd.DataFrame(rows, columns=columns), filename)


def main():
    rng = np.random.default_rng(CFG['bootstrap']['seed'])
    groups = {}
    for band in BANDS:
        names, y, x, _ = matrices(panel(band, 1))
        n = int(y.sum())
        groups[band] = names, mcc(counts(x[y == 1], rng), counts(x[y == 0], rng), n, n)
    compare(groups, 'balanced_pairs.tsv')

    base = read(OUT/'temporal_inputs.tsv.gz').set_index('ID')
    predictions = read(OUT/'ensemble.tsv.gz')
    ratios = [f'1:{k}' for k in RATIOS]
    decisions = {name: base[name+'_Label'] for name in CFG['feature_order']}
    for ratio in ratios:
        df = predictions[predictions.Training == ratio].set_index('ID').loc[base.index]
        decisions['EqualVote'] = df.EqualVote_Label
        for method in ['WeightedVote', 'RF_Meta']:
            decisions[method+'_'+ratio] = df[method+'_Label']
    x = pd.DataFrame(decisions).to_numpy(int)
    names = list(decisions)
    pos = base.Label.to_numpy() == 1
    tp = counts(x[pos], rng)
    fp = np.zeros_like(tp)
    groups = {}
    n = 0
    # Each nested negative stratum enters once and is shared across larger panels.
    for i, ratio in enumerate(ratios):
        stratum = (~pos) & (base.Ratios.to_numpy() == ','.join(ratios[i:]))
        fp += counts(x[stratum], rng)
        n += int(stratum.sum())
        groups[ratio] = names, mcc(tp, fp, int(pos.sum()), n)
    groups['mean'] = names, np.mean([m for _, m in groups.values()], axis=0)
    compare(groups, 'temporal_pairs.tsv')


if __name__ == '__main__':
    main()
