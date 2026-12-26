"""Run the frozen 1:5 forest on named, precomputed member outputs."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE.parent / 'config/study.json').read_text())


def features(frame):
    names = [m+('_Label' if m in CONFIG['binary'] else '_Score')
             for m in CONFIG['feature_order']]
    x = frame[names].to_numpy(np.float32)
    if not np.isfinite(x).all() or (x < 0).any() or (x > 1).any():
        raise ValueError('Nine finite values in [0,1] are required.')
    for i, model in enumerate(CONFIG['feature_order']):
        if model in CONFIG['binary'] and not np.isin(x[:, i], [0, 1]).all():
            raise ValueError(model+' requires a binary label.')
    return x


def predict(frame):
    x = features(frame)
    with np.load(HERE / 'rf5.npz', allow_pickle=False) as archive:
        tree = dict(archive)
    result = np.empty(len(x))
    for start in range(0, len(x), 256):
        block = x[start:start+256]
        rows = np.arange(len(block))[:, None]
        node = tree['root'][None, :]
        for _ in range(int(tree['depth'])):
            left = block[rows, tree['f'][node]] <= tree['t'][node]
            node = np.where(left, tree['left'][node], tree['right'][node])
        result[start:start+len(block)] = tree['prob'][node].mean(axis=1)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error('Choose a separate output file.')
    df = pd.read_csv(args.input, sep='\t', float_precision='round_trip')
    out = df[['ID', 'Sequence']].copy()
    out['RF_Meta_Score'] = predict(df)
    out['RF_Meta_Label'] = (out.RF_Meta_Score >= CONFIG['rf_cutoff']).astype(int)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    out.to_csv(args.output, index=False, sep='\t')
