"""Coordinate-descent tuning of the local-history kernel used by the fusion model."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pickup import read

BASE = dict(decay=80, age=60, brand=.02, address=.25, district=.06, coef=.85, blend=.75)
GRID = {
    'decay': [40, 60, 80, 120, 200],
    'age': [20, 40, 60, 100, 180],
    'brand': [.01, .02, .05, .15, .4],
    'address': [.1, .25, .5, 1.0],
    'district': [.02, .06, .2, .5],
    'coef': [.6, .85, 1.0, 1.2],
    'blend': [.6, .7, .75, .8, .9],
}


def local_median(data, p):
    h = data.sort_values('end', kind='stable')
    end = h.end.to_numpy()
    minutes = h.分钟.to_numpy()
    duration = h.y.to_numpy()
    carrier = h.品牌.to_numpy()
    district = h.区.to_numpy()
    key = h.key.to_numpy()
    order = h.t.to_numpy()
    out = []
    for t, clock, brand, region, addr in data[['t', '分钟', '品牌', '区', 'key']].itertuples(index=False, name=None):
        n = end.searchsorted((t.normalize() - pd.Timedelta(days=1)).to_datetime64())
        if not n:
            out.append(np.nan)
            continue
        delta = (minutes[:n] - clock + 720) % 1440 - 720
        delay = duration[:n] + p['coef'] * delta
        age = (t.to_datetime64() - order[:n]) / np.timedelta64(1, 'D')
        w = np.exp(-np.abs(delta) / p['decay'] - age / p['age'])
        w *= np.where(carrier[:n] == brand, 1, p['brand'])
        w *= np.where(district[:n] == region, 1, p['district'])
        w *= np.where(key[:n] == addr, 1, p['address'])
        idx = np.argsort(delay)
        c = np.cumsum(w[idx])
        out.append(np.interp(.5, c / c[-1], delay[idx]))
    return pd.Series(out, index=data.index, name='相似中位')


def score(data, p):
    local = local_median(data, p)
    frame = data.join(local)
    parts = []
    for month in ['2026-08', '2026-09', '2026-10']:
        start = pd.Timestamp(month + '-01')
        train = frame[frame.end < start].dropna(subset=['相似中位'])
        test = frame[frame['月'] == month]
        cols = ['品牌', '区', '分钟', '相似中位']
        model = CatBoostRegressor(iterations=120, depth=5, learning_rate=.06,
                                  loss_function='MAE', random_seed=19, verbose=False,
                                  allow_writing_files=False, thread_count=4,
                                  one_hot_max_size=48)
        model.fit(Pool(train[cols], train.y, cat_features=['品牌', '区']))
        tree = model.predict(Pool(test[cols], cat_features=['品牌', '区']))
        pred = np.maximum(0, p['blend'] * test.相似中位 + (1 - p['blend']) * tree)
        parts.append(pd.Series(pred, index=test.index))
    pred = pd.concat(parts).sort_index()
    return float((data.loc[pred.index, 'y'] - pred).abs().mean())


def run():
    data, _ = read()
    current = dict(BASE)
    best = score(data, current)
    print('baseline', round(best, 2), current)
    for _ in range(2):
        for key, values in GRID.items():
            for value in values:
                trial = dict(current, **{key: value})
                value_score = score(data, trial)
                if value_score < best - .01:
                    best, current = value_score, trial
                    print('improve', round(best, 2), key, value)
    print('final', round(best, 2), current)


if __name__ == '__main__':
    run()
