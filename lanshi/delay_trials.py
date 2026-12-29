import sys
sys.path.insert(0,'.')
from evidence import *
import inspect
fn=inspect.getsource(local_history).replace('local_history(','probe(lag,').replace('t.normalize()-pd.Timedelta(days=1)','(t-pd.Timedelta(hours=lag) if lag>=0 else t.normalize()+pd.Timedelta(days=lag+1))')
exec(fn)
d=read()[0]
d=d[d.end<'2026-08-01']
v,b=baseline(d,['2026-06','2026-07'])
for lag in [-4,-3,-2,-1,0,1,3,6,12,18,24,30,36,48]:
 p=probe(lag,d,v).相似中位*.9+.1*v.新版树
 r=error(v,p)
 print(lag,*[round(x,2) for x in [r['mae'],r['group'],*r['month'].values()]],r['dateMiss'])
