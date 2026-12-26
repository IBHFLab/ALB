"""Fit only on pre-recorded benchmark members and evaluate all 75 combinations."""
import sys

from sklearn.ensemble import RandomForestClassifier
from study import (CFG, MEMBERS, OUT, ROOT, RATIOS, evaluate, matrices, mcc,
                   np, training_panel, pd, read, save, verify)

sys.path.insert(0, str(ROOT / 'model'))
from predict import predict


def fit(k, df):
    models, y, labels, scores = matrices(df)
    idx = [models.index(m) for m in MEMBERS]
    labels = labels[:, idx]
    p = int(y.sum())
    quality = mcc(labels[y == 1].sum(0), labels[y == 0].sum(0), p, len(y)-p)
    weights = quality.clip(min=0)
    weights /= weights.sum()
    forest = RandomForestClassifier(**CFG['forest']).fit(scores[:, idx], y)
    return quality, weights, forest


def export(forest):
    trees = [e.tree_ for e in forest.estimators_]
    roots = np.r_[0, np.cumsum([t.node_count for t in trees])[:-1]]
    offset = np.repeat(roots, [t.node_count for t in trees])
    def join(key):
        return np.concatenate([getattr(t, key) for t in trees])
    def child(key):
        raw = join(key)
        return np.where(raw < 0, np.arange(len(raw)), raw+offset).astype('i4')
    np.savez_compressed(OUT / 'rf5.npz', root=roots.astype('i4'),
                        f=np.maximum(join('feature'), 0).astype('u1'), t=join('threshold'),
                        left=child('children_left'), right=child('children_right'),
                        prob=join('value')[:, 0, 1], depth=max(t.max_depth for t in trees))


def main():
    assert read(OUT/'members.tsv').Model.tolist() == MEMBERS
    base = read(OUT/'temporal_inputs.tsv.gz')
    y = base.Label.to_numpy(int)
    labels = base[[m+'_Label' for m in MEMBERS]].to_numpy(int)
    values = base[[m+('_Label' if m in CFG['binary'] else '_Score')
                   for m in MEMBERS]].to_numpy(float)
    weights, tables, stats = [], [], []
    for k in RATIOS:
        ratio = f'1:{k}'
        train = training_panel(k)
        if set(base.Sequence).intersection(train.Sequence):
            raise ValueError('Temporal data present in training subset')
        quality, w, forest = fit(k, train)
        weights.extend(dict(Ratio=ratio, Model=m, MCC=q, Weight=v)
                       for m, q, v in zip(MEMBERS, quality, w))
        prob = forest.predict_proba(values)[:, 1]
        if k == 5:
            np.testing.assert_allclose(predict(base), prob, atol=1e-12, rtol=0)
            export(forest)
        votes = {'EqualVote': labels.mean(axis=1), 'WeightedVote': labels @ w,
                 'RF_Meta': prob}
        result = base[['ID', 'Ratios', 'Label']].copy()
        result['Training'] = ratio
        for method, score in votes.items():
            decision = (score >= CFG['rf_cutoff'] if method == 'RF_Meta'
                        else score > .5 + CFG['vote_epsilon']).astype(int)
            result[method+'_Score'] = score
            result[method+'_Label'] = decision
            for test in RATIOS:
                take = base.Ratios.str.split(',').map(lambda v: f'1:{test}' in v).to_numpy()
                stats.append(dict(Training=ratio, Test=f'1:{test}', Method=method,
                                  **evaluate(y[take], decision[take], score[take])))
        tables.append(result)
    table = pd.concat(tables, ignore_index=True)
    w = pd.DataFrame(weights)
    save(w, 'weights.tsv')
    save(table, 'ensemble.tsv.gz')
    for k in RATIOS:
        ref = read(OUT/f'temporal/1to{k}.tsv.gz')
        ratio = f'1:{k}'
        matched = table[(table.Training == ratio) &
                        table.Ratios.str.split(',').map(lambda v: ratio in v)]
        verify(matched, ref, ['ID'], [c for c in matched if c.endswith(('_Score','_Label'))])
    metrics = pd.DataFrame(stats).rename(columns={'Sn': 'Recall'})
    save(metrics, 'performance.tsv')
    save(metrics.groupby(['Training','Method'], sort=False).MCC.mean().reset_index(),
         'mean_mcc.tsv')
    print('Verified the matched predictions in all five workbooks.')


if __name__ == '__main__':
    main()
