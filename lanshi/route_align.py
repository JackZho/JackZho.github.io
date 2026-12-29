import sys
sys.path.insert(0,'.')
from evidence import *
def project(d,v):
    h=d.sort_values('end',kind='stable').drop_duplicates(['品牌','key','t'])
    sec=lambda x:x.values.astype('datetime64[s]').astype(np.int64)
    a=sec(h.t);e=sec(h.end);y=h.y.values; brand=h.品牌.values;region=h.区.values;key=h.key.values;minutes=h.分钟.values
    rows=[]
    for t,m,b,z,k,basic,med in zip(sec(v.t),v.分钟,v.品牌,v.区,v.key,v.下单,v.相似中位):
        n=e.searchsorted(t//86400*86400-86400)
        keep=np.flatnonzero(brand[:n]==b)
        u=minutes[keep];dur=y[keep];age=(t-a[keep])/86400
        dt=(u-m+720)%1440-720
        # Wrap completion from a historical 24-hour clock to the nearest plausible service day.
        move=((e[keep]-t)/60-basic+720)%1440-720
        gap=abs(move)
        x=region[keep]==z; q=key[keep]==k
        near=basic+move
        idx=move.argsort()
        row={'base':basic}
        for rad in [60,180,360]:
            w=np.exp(-age/30-gap/rad)*(near>0)
            for adj,w0 in enumerate([w,w*np.exp(-abs(dt)/200)]):
                for boost in [0,1,4]:
                    ww=w0*np.where(x,1 if boost==0 else 16,1)*np.where(q,1 if boost==0 else boost,1)
                    if not ww.sum():continue
                    sw=np.cumsum(ww[idx])
                    center=np.interp(.5*sw[-1],sw-ww[idx]/2,move[idx])
                    row[f'med{rad}-{adj}-{boost}']=basic+center
                    row[f'avg{rad}-{adj}-{boost}']=basic+np.average(move,weights=ww)
        rows.append(row)
    return pd.DataFrame(rows,index=v.index).fillna(v.下单)
def compare_all(v,p):
    err=(p.sub(v.y,axis=0)).abs()
    gains=err.rsub(err.base,axis=0)
    rpt=gains.groupby(v.月).mean().T
    rpt['gain']=gains.mean()
    rpt['group']=gains.groupby([v.品牌,v.key,v.t]).mean().mean()
    rpt['low']=rpt.min(axis=1)
    print(rpt.sort_values('gain',ascending=False).head(10).round(2))
    print("passes",rpt[rpt.low>0].sort_values('gain',ascending=False).head(5))
if __name__=='__main__':
    d=read()[0];d=d[d.end<'2026-08-01'].copy()
    v,_=baseline(d,['2026-06','2026-07'])
    p=project(d,v)
    compare_all(v,p)
    compare_all(v,p.add(v.下单,axis=0)/2)
