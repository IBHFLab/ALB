"""Shared definitions for the archived ALB panels."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/study.json').read_text())
RATIOS = CFG['ratios']
MEMBERS = CFG['feature_order']
BANDS = CFG['bands']
OUT = ROOT / 'results'


def read(path):
    return pd.read_csv(ROOT / path, sep='\t', float_precision='round_trip',
                       keep_default_na=False)


def save(table, name):
    OUT.mkdir(exist_ok=True)
    table.to_csv(OUT / name, sep='\t', index=False, lineterminator='\n')


def panel(band, k):
    return read(OUT/f'benchmark/{band}_1to{k}.tsv.gz')


def training_panel(k):
    # Row 1 contains the header. Row numbers refer to the verified source workbook.
    order = read('data/splits/training.tsv.gz')
    rows = order.loc[order.Ratio == f'1:{k}', 'ExcelRow'].to_numpy(int) - 2
    data = panel('10-25', k)
    if not len(rows) or min(rows) < 0 or max(rows) >= len(data) or len(set(rows)) != len(rows):
        raise ValueError(f'Invalid training membership for 1:{k}')
    return data.iloc[rows].reset_index(drop=True)


def matrices(df):
    """Retain native decisions when available, including rounded scores."""
    keys = [m for m in df.columns[3:] if not m.endswith('__label')
            and m != 'TriNet_standard']
    decisions = [m+'__label' if m+'__label' in df else m for m in keys]
    names = [m.replace('TriNet_left', 'TriNet') for m in keys]
    scores = df[keys].to_numpy(float)
    if not np.isfinite(scores).all():
        raise ValueError('Non-finite predictor output')
    return names, df.Label.to_numpy(int), (df[decisions].to_numpy(float) >= .5).astype(int), scores


def mcc(tp, fp, p, n):
    den = np.sqrt((tp+fp)*(p+n-tp-fp)*float(p)*n)
    return (n*tp-p*fp)/np.where(den > 0, den, 1)


def evaluate(y, label, score):
    tp, fp = (int(label[y == a].sum()) for a in (1, 0))
    p, n = int(y.sum()), int(len(y)-y.sum())
    return dict(TP=tp, FP=fp, TN=n-fp, FN=p-tp, MCC=mcc(tp, fp, p, n),
                ACC=(tp+n-fp)/(p+n), Precision=tp/max(1, tp+fp),
                Sn=tp/p, Sp=1-fp/n, F1=2*tp/(p+tp+fp), FPR=fp/n,
                AUROC=roc_auc_score(y, score), AUPRC=average_precision_score(y, score))


def verify(actual, reference, keys, columns, atol=1e-12):
    a, b = [d.set_index(keys, verify_integrity=True).sort_index() for d in (actual, reference)]
    pd.testing.assert_index_equal(a.index, b.index)
    np.testing.assert_allclose(a[columns].to_numpy(float), b[columns].to_numpy(float),
                               rtol=0, atol=atol)
