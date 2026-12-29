from route_align import *
def second(d,v):
    h=d.sort_values('end',kind='stable').drop_duplicates(['品牌','key','t'])
    sec=lambda x:x.values.astype('datetime64[s]').astype(np.int64)
    a=sec(h.t);e=sec(h.end);y=h.y.values; brand=h.品牌.values;region=h.区.values;key=h.key.values;minutes=h.分钟.values
    rows=[]
    for t,m,b,z,k,basic,med in zip(sec(v.t),v.分钟,v.品牌,v.区,v.key,v.下单,v.相似中位):
        n=e.searchsorted(t//86400*86400-86400)
        u=minutes[:n];dur=y[:n];age=(t-a[:n])/86400;ca=brand[:n]==b
        dt=(u-m+720)%1440-720
        x=region[:n]==z; q=key[:n]==k
        delay=dur+dt*np.minimum(1,dur/480)
        w=np.exp(-abs(dt)/140-age/30)*np.where(ca,1,.02)*np.where(x,1,.06)*np.where(q,4,1)*np.where(dur>1560,.1,1)
        edge=abs(m-1020)
        if 780<m<1200:w*=np.where((u>=1020)!=(m>=1020),.1+.2*max(0,1-edge/60),1.)
        if 480<=m<1200:
            if edge<30:w*=1+30*(ca&x)*np.exp(-np.abs(dt)/60)*(1-edge/30)
            last=np.flatnonzero(ca&x&(u>=480)&(u<1200))[-5:]
            if (dur[last]<60).sum()>=2:w[ca&x&(dur<60)]*=10
        idx=delay.argsort(kind='stable')
        def center(ww=w,dy=delay,ord=idx,p=.5,g=0):
            if dy is not delay:ord=dy.argsort(kind='stable')
            q=ww[ord];sw=np.cumsum(q)
            return max(0,basic+.9*(np.interp(p*sw[-1],sw-q*g,dy[ord])-med))
        row={'base':basic}
        for g in [.5,1]:
            row['mid'+str(g)]=center(g=g)
        for r in [40,120,240,480]:
            for adj in [1,3]:
                row[f'huber{r}-{adj}']=center(w*np.exp(-abs(delay-med)/r*adj))
            # Local posterior reweighting by likelihood of source completion hour.
            hh=(e[:n]//3600)%24
            group=np.bincount(hh,weights=ca*x*np.exp(-age/30))
            if r==40:
                for g in [.25,.5,1]:
                    row[f'clock{g}']=center(w*(1+group[hh])**g)
        for cap in [60,120,240,480]:
            row[f'cap{cap}']=center(dy=dur+np.clip(dt,-cap,cap)*np.minimum(1,dur/480))
            row[f'safe{cap}']=center(dy=np.where((dur+dt)>cap,dur+dt,delay))
        # Local redistribution near true hour of query vs far-from-query.
        for g in [.3,1.0,2.0]:
            row[f'damp{g}']=center(w/(1+np.abs(dt)/np.maximum(1,dur)*g))
        rows.append(row)
    return pd.DataFrame(rows,index=v.index)
if __name__=='__main__':
    d=read()[0];d=d[d.end<'2026-08-01'].copy()
    v,_=baseline(d,['2026-06','2026-07'])
    p=second(d,v)
    compare_all(v,p)
    compare_all(v,p.add(v.下单,axis=0)/2)
