"""Use only outcomes observed before August for development."""
import pandas as pd
from pickup import read
from modeling import enrich, Monthly
d=read()[0]
d=d[d.end<'2026-08-01']
b=enrich(d,d)
parts=[]
for m in ['2026-06','2026-07']:
    parts.append(Monthly(b[b.end<pd.Timestamp(m)]).predict(b[b.月==m]))
v=pd.concat(parts)
for w in [0,.05,.1,.15,.2,.3]:
    e=(v.y-(1-w)*v.相似中位-w*v.新版树).abs()
    print(w,len(v),e.mean(),e.groupby(v.月).mean().tolist())
