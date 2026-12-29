from explore_dev import *
src=read()[0].loc[d.index]
extra=[]
for i in [1,2,3,4,5,7,9,12]:
 extra.append(('prefix'+str(i),src.addr.str.replace('*','',regex=False).str[:i]))
for i in ['场景','可见长度','遮盖数','门牌提示','星期','周末']:extra.append((i,src[i]))
extra=pd.DataFrame({k:pd.factorize(v)[0] for k,v in extra},index=d.index)
other=extra.loc[h.index].values
def candidates():
 for x,(m,delta,age,ca,zo,ke,u,v,diff,edge,lift) in zip(extra.loc[dev.index].values,objs):
    delay=v+delta*np.minimum(1,v/480)
    w=np.exp(-abs(delta)/140-age/30)*np.where(ca,1,.02)*np.where(zo,1,.06)*np.where(ke,4,1)*np.where(v>1560,.1,1)*lift
    if 780<m<1200:w*=np.where(diff,.1+.2*max(0,1-edge/60),1.)
    idx=np.argsort(delay,kind='stable')
    def quant(w,delay=delay,idx=idx):
     c=np.cumsum(w[idx]);return max(0,np.interp(.5*c[-1],c,delay[idx]))
    base=quant(w)
    r={'base':base}
    for k,n in enumerate(extra.columns):
     match=other[:len(u),k]==x[k]
     for fac in [2,4,10]:
        r[n+str(fac)]=quant(w*np.where(match & (~ke if k<12 else True),fac,1))
    for rad in [10,30,60,90,120,180]:
     for days in [7,15,30,60]:
        f=np.minimum(1,abs(delta)/rad)
        w2=w*np.exp(abs(delta)/140-abs(delta)/rad+age/30-age/days)
        r['s'+str(rad)+'_'+str(days)]=quant(w2)
    for days in [5,8,15,25,40,60]:
     for mult in [.2,2,4,8]:
        r['r'+str(days)+'_'+str(mult)]=quant(w*np.where(age<days,mult,1))
    yield r
df=pd.DataFrame(candidates())
for scope,q in [('all',np.ones(len(df),bool)),('am',dev.分钟.values<1020),('pm',dev.分钟.values>=1020)]:
 z=df[q].subtract(dev.y.values[q],axis=0).abs()
 print(scope,z.mean().base)
 print(pd.concat([z.mean(),z.groupby(dev.月.values[q]).mean().T],axis=1).sort_values(0).head(8).round(2))
