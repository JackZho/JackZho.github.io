"""Ad-hoc analysis of long-tail waits. Not part of the deliverable pipeline."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pickup import evaluate, read

ROOT = Path(__file__).resolve().parents[2]
data, _ = read()
frame = evaluate(data)
frame['date'] = frame.t.dt.date
frame['endhour'] = frame.end.dt.hour

long = frame[frame.y > 1440]
print('long rows', len(long))
print('by date')
print(long.groupby('date').size().sort_values(ascending=False).head(12).to_string())
print('\nby brand')
print(long['品牌'].value_counts().to_string())
print('\nby site')
print(long['site'].value_counts().head(12).to_string())
print('\nby address')
print(long['key'].value_counts().head(12).to_string())

for day in ['2026-08-20', '2026-08-11']:
    day = pd.Timestamp(day).date()
    part = frame[frame.date == day]
    print(f'\n=== {day} rows={len(part)} ===')
    print(part.groupby('品牌').agg(n=('y', 'size'), med=('y', 'median'),
                                    over24=('y', lambda x: (x > 1440).sum())).round(0).to_string())
    print('hour counts', part.小时.value_counts().sort_index().to_dict())
    print('site counts', part.site.value_counts().head(8).to_dict())
    print('endhour counts', part.endhour.value_counts().sort_index().to_dict())
    print('wait quantiles', part.y.quantile([0, .25, .5, .75, 1]).round(0).to_dict())
    print('prediction error', (part.y - part.下单).abs().quantile([.5, .9]).round(0).to_dict())
