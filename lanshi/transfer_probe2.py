from pickup import read
from report import alias_map
import pandas as pd, numpy as np
def grid(hist,q):
    x=hist.copy()
    tm=x.分钟.to_numpy()
    y=x.y.to_numpy()
    z=x.区.to_numpy()
    b=x.品牌.astype('category').cat.codes.to_numpy()
    mat=[]
    for clk,reg in q[['分钟','区']].itertuples(index=False,name=None):
        dt=(tm-clk+720)%1440-720
        lag=np.maximum(0,y+dt*np.minimum(y/480,1))
        ks=np.argsort(lag)
        un=[]
        for h in (0,30,75):
            base=np.exp(-np.abs(dt)/h) if h else (tm//60==clk//60).astype(float)
            if not base.any(): base=np.exp(-np.abs(dt)/40)
            for boost in (1,3):
                w=base*np.where(z==reg,boost,1)
                for balance in (-.5,0,.5,1):
                    p=w*(1+np.bincount(b,weights=w)[b])**-balance
                    ps=p[ks]
                    sw=np.cumsum(ps)-ps/2
                    qs=np.interp([.4,.5,.6],sw/ps.sum(),lag[ks])
                    un.extend([qs[1],np.mean(qs)])
        mat.append(un)
    return np.array(mat)
d,_=read();ids=alias_map(d)
d=d[d.end<'2026-08-01']
allv=[]
for k,name in ids['品牌'].items():
    v=[]
    for m in ['2026-06','2026-07']:
        h=d[(d.end<pd.Timestamp(m+'-01')) & (d.品牌!=k)]
        q=d[(d.月==m) & (d.品牌==k)]
        base=q.小时.map(h.groupby('小时').y.median()).fillna(h.y.median()).to_numpy()
        pred=np.column_stack([base,grid(h,q)])
        v.append(np.abs(pred-q.y.to_numpy()[:,None]))
    print(name,np.round(np.vstack(v).mean(0),1))
    allv+=v
print('avg',np.round(np.vstack(allv).mean(0),1))

