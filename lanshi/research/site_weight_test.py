"""Test adding a same-site multiplier to the event-time local history kernel."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pickup import read


def local_history(history, batch, site_weight):
    h = history.sort_values('end', kind='stable')
    end = h.end.to_numpy()
    minutes = h.分钟.to_numpy()
    duration = h.y.to_numpy()
    carrier = h.品牌.to_numpy()
    district = h.区.to_numpy()
    key = h.key.to_numpy()
    order = h.t.to_numpy()
    site = h.site.to_numpy()
    out = []
    for t, clock, brand, region, addr, st in batch[['t', '分钟', '品牌', '区', 'key', 'site']].itertuples(index=False, name=None):
        n = end.searchsorted((t.normalize() - pd.Timedelta(days=1)).to_datetime64())
        if not n:
            out.append((np.nan, 0))
            continue
        delta = (minutes[:n] - clock + 720) % 1440 - 720
        delay = duration[:n] + .85 * delta
        age = (t.to_datetime64() - order[:n]) / np.timedelta64(1, 'D')
        w = np.exp(-np.abs(delta) / 80 - age / 60) * np.where(carrier[:n] == brand, 1, .02)
        w *= np.where(district[:n] == region, 1, .06)
        w *= np.where(key[:n] == addr, 1, .25)
        w *= np.where(site[:n] == st, site_weight, 1)
        idx = np.argsort(delay)
        c = np.cumsum(w[idx])
        out.append((np.interp(.5, c / c[-1], delay[idx]), int((site[:n] == st).sum())))
    result = pd.DataFrame(out, columns=['相似中位', '历史同点'], index=batch.index)
    return result


def run():
    data, _ = read()
    results = {}
    for site_weight in [1, 1.5, 2, 3, 5, 8]:
        # Event-time local features for every row.
        local = []
        for month, batch in data.groupby('月'):
            local.append(local_history(data, batch, site_weight))
        local = pd.concat(local).sort_index()
        parts = []
        for month in ['2026-08', '2026-09', '2026-10']:
            start = pd.Timestamp(month + '-01')
            train = data[data.end < start]
            test = data[data['月'] == month]
            cols = ['品牌', '区', '分钟', '相似中位']
            model = CatBoostRegressor(iterations=120, depth=5, learning_rate=.06,
                                      loss_function='MAE', random_seed=19, verbose=False,
                                      allow_writing_files=False, thread_count=4,
                                      one_hot_max_size=48)
            # Train on the same target as Monthly: y, using local median as a feature.
            tr2 = train.join(local)[cols].dropna()
            te2 = test.join(local)[cols]
            model.fit(Pool(tr2[cols], train.loc[tr2.index, 'y'], cat_features=['品牌', '区']))
            tree = model.predict(Pool(te2[cols], cat_features=['品牌', '区']))
            pred = np.maximum(0, .75 * te2.相似中位 + .25 * tree)
            parts.append(pd.Series(pred, index=test.index))
        pred = pd.concat(parts).sort_index()
        target = data.loc[pred.index, 'y']
        results[site_weight] = round(float((target - pred).abs().mean()), 2)
    print(results)


if __name__ == '__main__':
    run()
