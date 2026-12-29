import sys
sys.path.insert(0,'.')
from evidence import *
from itertools import combinations
d=read()[0];d=d[d.end<'2026-08-01'].copy()
b,_=baseline(d,['2026-05','2026-06','2026-07'])
b['mid']=b.相似中位
b['phase']=(b.mid+b.分钟)//180
b['pclock']=((b.mid+b.分钟)%1440)//180
b['am']=b.分钟>=1020
b['class']=pd.cut(b.mid,[-1,120,300,600,960,1200,1e6],labels=False)
b['tod']=b.分钟//240
b['width']=pd.cut(risk(b),[-1,60,150,300,600,1e5],labels=False)
b['seen']=b.历史同址>0
b['delta']=b.y-b.下单
b['left']=b.相似下分位-b.y
b['right']=b.y-b.相似上分位
b['conf']=pd.cut(b.附近跨日率,[-1,.05,.3,.7,.95,1],labels=False)
features=['phase','pclock','am','class','tod','品牌','区','width','seen','conf','小时']
res=[]
for keys in [[]]+[[k] for k in features]+[list(k) for k in combinations(features,2)]:
 parts=[]
 for m in ['2026-06','2026-07']:
    c=b[b.end<pd.Timestamp(m)]
    f=b[b.月==m].copy()
    c=c.assign(g='x');f['g']='x'
    g=c.groupby(keys or ['g'])
    stats=g.delta.median().rename('adjust').to_frame()
    for col in ['left','right']:
        stats[col+'q']=g[col].quantile(.90).clip(lower=0)
    stats['shrink']=g.size()/(g.size()+25)
    f=f.join(stats,on=keys or ['g'])
    f['p']=f.下单+(f.shrink*f.adjust).fillna(0)
    f['lo']=np.minimum(f.下单,(f.相似下分位-(f.leftq*f.shrink).fillna(0)-c.left.quantile(.9)*(1-f.shrink.fillna(0))).clip(lower=0))
    f['hi']=np.maximum(f.下单,f.相似上分位+(f.rightq*f.shrink).fillna(0)+c.right.quantile(.9)*(1-f.shrink.fillna(0)))
    parts.append(f)
 v=pd.concat(parts)
 err=error(v,v.p)
 res.append(dict(keys='+'.join(keys),mae=err['mae'],group=err['group'],j=err['month']['2026-06'],j2=err['month']['2026-07'],score=(v.hi-v.lo+10*((v.lo-v.y).clip(lower=0)+(v.y-v.hi).clip(lower=0))).mean()/60,hit=v.y.between(v.lo,v.hi).mean(),width=(v.hi-v.lo).mean()/60))
z=pd.DataFrame(res)
for k in ['score','mae']:print(z.sort_values(k).head(8).round(3).to_string())
