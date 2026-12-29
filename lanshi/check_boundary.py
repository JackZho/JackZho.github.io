import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from pickup import read
from modeling import prepare
import pandas as pd
d,_=read()
when=pd.Timestamp('2026-10-20')
ids=d[d.end<when-pd.Timedelta(days=1)].drop_duplicates(['品牌','key'])[['品牌','区','key']]
rows=[]
for t in ['15:59','16:00','16:29','16:30','16:59','17:00','17:01','17:29','17:30','17:31','17:59','18:00']:
 rows.append(ids.assign(t=pd.Timestamp('2026-10-20 '+t),clock=t))
frame=pd.concat(rows,ignore_index=True)
result=prepare(d)(frame)
frame['wait']=result.下单
frame['cross']=frame.t.dt.normalize().ne((frame.t+pd.to_timedelta(frame.wait,unit='m')).dt.normalize())
for a,b in [('15:59','16:00'),('16:29','16:30'),('16:59','17:00'),('17:00','17:01'),('17:29','17:30'),('17:30','17:31'),('17:59','18:00')]:
 x=frame[frame.clock==a].reset_index(drop=True)
 y=frame[frame.clock==b].reset_index(drop=True)
 diff=y.wait-x.wait+1
 print(a,b,len(diff),round(diff.median(),2),round(diff.abs().quantile(.9),2),sum(diff.abs()>60),sum(x.cross!=y.cross))
