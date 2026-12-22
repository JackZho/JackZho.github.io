"""Optimistic, leaky lower bounds: how low could MAE be with perfect grouping?"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pickup import evaluate, read

data, _ = read()
v = evaluate(data)
v['cross'] = v.t.dt.date != v.end.dt.date
v['long'] = v.y > 1440
v['date'] = v.t.dt.date

def mae(pred):
    return float((v.y - pred).abs().mean())

def group_median(keys):
    med = v.groupby(keys, observed=True).y.transform('median')
    return med.fillna(v.y.median())

checks = {
    'global median': v.y.median(),
    'brand+hour median': group_median(['品牌', '小时']),
    'site+brand median': group_median(['site', '品牌']),
    'site+brand+hour median': group_median(['site', '品牌', '小时']),
    'site+brand+hour+date median': group_median(['site', '品牌', '小时', 'date']),
    'perfect cross-day median': v.groupby('cross', observed=True).y.transform('median'),
    'perfect long-tail median': v.groupby('long', observed=True).y.transform('median'),
    'perfect date median': v.groupby('date', observed=True).y.transform('median'),
}
for name, pred in checks.items():
    print(f'{name:32s} {mae(pred):7.1f}')

# If the 145 long-tail rows were known perfectly and the rest used current model.
perfect_tail = np.where(v['long'], v.y, v.下单)
print(f'{"perfect long-tail oracle":32s} {mae(perfect_tail):7.1f}')
perfect_cross = np.where(v['cross'], v.y, v.下单)
print(f'{"perfect cross-day oracle":32s} {mae(perfect_cross):7.1f}')
