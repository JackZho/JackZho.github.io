"""Compare local-history tree reproduction with the official Monthly model."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from clock_model import build_frame, _fit_predict, CLOCK
from modeling import Monthly, enrich
from pickup import read, evaluate

data, _ = read()
current = evaluate(data)
frame = build_frame(data)

for month in ['2026-08', '2026-09', '2026-10']:
    start = pd.Timestamp(month + '-01')
    train = frame[frame.end < start].dropna(subset=['相似中位'])
    test = frame[frame['月'] == month]
    pred = pd.Series(_fit_predict(train, test, ['品牌', '区', '分钟', '相似中位']),
                     index=test.index)
    official = current.loc[test.index, '新版树']
    print(month,
          'local same', np.allclose(frame.loc[test.index, '相似中位'],
                                    current.loc[test.index, '相似中位']),
          'tree mae diff', round(float(np.abs(pred - official).mean()), 2),
          'tree corr', round(float(pred.corr(official)), 3),
          'train rows', len(train), 'official train',
          int((current.月 < month).sum()))
