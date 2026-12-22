"""Test residual learning over the event-time local history kernel."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from clock_model import build_frame
from pickup import CATEGORIES, CORE, read


def run():
    data, _ = read()
    frame = build_frame(data)
    results = {}
    for depth, iters, rate in [(5, 120, .06), (6, 420, .035), (4, 300, .04)]:
        for weight in [0, .25, .5, .75, 1.]:
            parts = []
            for month in ['2026-08', '2026-09', '2026-10']:
                start = pd.Timestamp(month + '-01')
                train = frame[frame.end < start].dropna(subset=['相似中位'])
                test = frame[frame['月'] == month]
                residual = train.y - train.相似中位
                model = CatBoostRegressor(iterations=iters, depth=depth, learning_rate=rate,
                                          loss_function='MAE', random_seed=19, verbose=False,
                                          allow_writing_files=False, thread_count=4,
                                          one_hot_max_size=48)
                model.fit(Pool(train[CORE], residual, cat_features=CATEGORIES))
                delta = model.predict(Pool(test[CORE], cat_features=CATEGORIES))
                pred = test.相似中位 + weight * np.maximum(-600, np.minimum(600, delta))
                parts.append(pd.Series(np.maximum(0, pred), index=test.index))
            pred = pd.concat(parts).sort_index()
            target = frame.loc[pred.index, 'y']
            results[(depth, iters, rate, weight)] = round(float((target - pred).abs().mean()), 2)
    for key, value in sorted(results.items(), key=lambda item: item[1])[:12]:
        print(key, value)


if __name__ == '__main__':
    run()
