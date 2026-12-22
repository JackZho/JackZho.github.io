"""Check sparsity of site/brand/hour grouping before adding features."""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pickup import read

d, _ = read()
for keys in [['品牌', '小时'], ['site', '品牌'], ['site', '品牌', '小时'], ['site', '小时']]:
    g = d.groupby(keys, observed=True).y.agg(['size', 'median'])
    print('\n', keys, 'groups', len(g), 'rows covered with n>=5',
          int(g.loc[g['size'] >= 5, 'size'].sum()), '/', len(d))
    print(g['size'].describe(percentiles=[.5, .75, .9, .95]).round(1).to_dict())
