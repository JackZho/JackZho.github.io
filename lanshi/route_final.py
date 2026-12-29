from route_align import *
def chosen(d,v):
    h=d.sort_values('end',kind='stable').drop_duplicates(['品牌','key','t'])
    sec=lambda x:x.values.astype('datetime64[s]').astype(np.int64)
    a=sec(h.t);e=sec(h.end);brand=h.品牌.values;region=h.区.values;minutes=h.分钟.values
    rows=[]
    for t,m,b,z,basic in zip(sec(v.t),v.分钟,v.品牌,v.区,v.下单):
        n=e.searchsorted(t//86400*86400-86400)
        keep=np.flatnonzero(brand[:n]==b)
        age=(t-a[keep])/86400
        dt=(minutes[keep]-m+720)%1440-720
        move=((e[keep]-t)/60-basic+720)%1440-720
        w=np.exp(-age/30-abs(move)/180-abs(dt)/200)*(basic+move>0)*np.where(region[keep]==z,16,1)
        idx=move.argsort()
        sw=np.cumsum(w[idx])
        shift=np.interp(.5*sw[-1],sw-w[idx]/2,move[idx])
        rows.append(basic+.5*shift)
    return pd.Series(rows,index=v.index)
if __name__=='__main__':
    source=read()[0]
    for months,d in [(['2026-06','2026-07'],source[source.end<'2026-08-01']),(['2026-08','2026-09','2026-10'],source)]:
        v,_=baseline(d,months)
        p=chosen(d,v)
        print(error(v,v.下单),error(v,p),paired(v,v.下单,p))
