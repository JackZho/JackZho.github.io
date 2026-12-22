"""Test strict month-start site/brand/hour history medians."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from clock_model import build_frame
from pickup import CATEGORIES, read

FEATURES = ['网点品牌小时中位', '网点品牌小时样本', '网点小时中位', '网点小时样本']


def add_features(data):
    frame = build_frame(data)
    pieces = []
    for month, batch in frame.groupby('月'):
        start = pd.Timestamp(month + '-01')
        h = data[data.end < start]
        out = batch.copy()
        for name, keys in [('网点品牌小时', ['site', '品牌', '小时']),
                           ('网点小时', ['site', '小时'])]:
            stats = h.groupby(keys, observed=True).y.agg(['median', 'size'])
            idx = pd.MultiIndex.from_frame(out[keys])
            med = stats['median'].reindex(idx).to_numpy()
            cnt = stats['size'].reindex(idx).fillna(0).to_numpy()
            base = h.y.median()
            out[f'{name}中位'] = np.where(cnt >= 5, med, base)
            out[f'{name}样本'] = cnt
        pieces.append(out)
    return pd.concat(pieces).sort_index()


def run():
    data, _ = read()
    frame = add_features(data)
    base_cols = ['品牌', '区', '分钟', '相似中位']
    variants = {
        'base': base_cols,
        'group': base_cols + FEATURES,
        'group+clock': base_cols + FEATURES + [
            '网点终点sin', '网点终点cos', '网点品牌终点sin', '网点品牌终点cos',
            '网点长尾率', '网点跨日率'],
    }
    for name, cols in variants.items():
        parts = []
        for month in ['2026-08', '2026-09', '2026-10']:
            start = pd.Timestamp(month + '-01')
            train = frame[frame.end < start].dropna(subset=['相似中位'])
            test = frame[frame['月'] == month]
            model = CatBoostRegressor(iterations=120, depth=5, learning_rate=.06,
                                      loss_function='MAE', random_seed=19, verbose=False,
                                      allow_writing_files=False, thread_count=4,
                                      one_hot_max_size=48)
            cats = [c for c in cols if c in CATEGORIES]
            model.fit(Pool(train[cols], train.y, cat_features=cats))
            tree = model.predict(Pool(test[cols], cat_features=cats))
            pred = np.maximum(0, .75 * test.相似中位 + .25 * tree)
            parts.append(pd.Series(pred, index=test.index))
        pred = pd.concat(parts).sort_index()
        target = frame.loc[pred.index, 'y']
        print(name, round(float((target - pred).abs().mean()), 2))
    # Rule-only check with strict history medians.
    for col in ['网点品牌小时中位', '网点小时中位']:
        rule = frame.loc[frame['月'].isin(['2026-08', '2026-09', '2026-10']), col]
        target = frame.loc[rule.index, 'y']
        print('rule', col, round(float((target - rule).abs().mean()), 2))


if __name__ == '__main__':
    run()
