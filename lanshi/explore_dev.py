import sys
sys.path.insert(0,'.')
from pickup import *
from report import alias_map
import itertools
d=read()[0];d=d[d.end<'2026-08-01'].copy()
for k in ['品牌','区','key']:d[k]=pd.factorize(d[k])[0]
dev=d[d.月>='2026-06']
h=d.sort_values('end',kind='stable').drop_duplicates(['品牌','key','t'])
sec=lambda x:x.values.astype('datetime64[s]').astype(np.int64)
a=sec(h.t);e=sec(h.end);y=h.y.values; brand=h.品牌.values;region=h.区.values;key=h.key.values;minutes=h.分钟.values
def generate():
 for t,m,b,z,k in zip(sec(dev.t),dev.分钟,dev.品牌,dev.区,dev.key):
    n=e.searchsorted(t//86400*86400-86400)
    delta=(minutes[:n]-m+720)%1440-720
    age=(t-a[:n])/86400
    ca=brand[:n]==b;zo=region[:n]==z;ke=key[:n]==k
    u=minutes[:n];v=y[:n]
    diff=(u>=1020)!=(m>=1020)
    edge=abs(m-1020)
    lift=np.ones(n)
    if 480<=m<1200:
     if edge<30:lift+=30*(ca&zo)*np.exp(-np.abs(delta)/60)*(1-edge/30)
     last=np.flatnonzero(ca&zo&(u>=480)&(u<1200))[-5:]
     if (v[last]<60).sum()>=2:lift[ca&zo&(v<60)]*=10
    yield m,delta,age,ca,zo,ke,u,v,diff,edge,lift
objs=list(generate())
def sim(params):
 out=[]
 for m,delta,age,ca,zo,ke,u,v,diff,edge,lift in objs:
    r=[]
    for w0,reg,ad,band,decay,cliff,al,rapid in params:
     delay=v+delta*np.minimum(1,v/al)
     w=np.exp(-abs(delta)/band-age/decay)*np.where(ca,1,w0)*np.where(zo,1,reg)*np.where(ke,ad,1)*np.where(v>1560,.1,1)
     if 780<m<1200:w*=np.where(diff,(.1+.2*max(0,1-edge/60)) if cliff<0 else cliff,1.)
     if rapid:w*=lift
     idx=np.argsort(delay,kind='stable')
     c=np.cumsum(w[idx])
     r.append(max(0,np.interp(.5*c[-1],c,delay[idx])))
    out.append(r)
 return np.array(out)
def show(params):
 arr=sim(params)
 err=np.abs(arr-dev.y.values[:,None])
 groups=dev.groupby(['品牌','key','t']).ngroup().values
 print('MAE  GroupMAE June July brands')
 for p,e in zip(params,err.T):
    print(' '.join(str(round(x,2)) for x in [e.mean(),pd.Series(e).groupby(groups).mean().mean(),*pd.Series(e).groupby(dev.月.values).mean().tolist(),*pd.Series(e).groupby(dev.品牌.values).mean().tolist()]),p,flush=True)
if __name__=='__main__':
 base=(.02,.06,4,140,30,-1,480,1)
 params=[base]
 for k,ps in enumerate([[.0001,.002,.1,.5],[.001,.01,.025,.15,.5],[1,2,8,16,64],[100,180,250],[10,60,180],[.001,.01,.03,.1,.3,1],[10,240,720,1200],[0]]):
    for v in ps:params.append(base[:k]+(v,)+base[k+1:])
 show(params)
