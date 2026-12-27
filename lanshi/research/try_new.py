import sys
sys.path.insert(0,'.')
from pickup import *
from modeling import *
d,_=read()
h=d.sort_values('end',kind='stable')
counts=h.groupby(['品牌','key','t']).cumcount().to_numpy()+1
addr=d.key.astype('category')
ids=addr.cat.codes
A=ids.loc[h.index].to_numpy()
import re
keys=[re.sub('[*0-9|]','',x.split('|')[-1]) for x in addr.cat.categories]
grams=[set(zip(x,x[1:])) for x in keys]
sim=np.array([[len(a&b)/max(1,len(a|b)) for a in grams] for b in grams])
def kernels():
 end=h.end.to_numpy()
 minutes=h.分钟.to_numpy()
 duration=h.y.to_numpy()
 carrier=h.品牌.to_numpy()
 district=h.区.to_numpy()
 key=h.key.to_numpy()
 order=h.t.to_numpy()
 res=[]
 for i,(t,clock,brand,region,addr) in enumerate(d[['t','分钟','品牌','区','key']].itertuples(index=False,name=None)):
    n=end.searchsorted((t.normalize()-pd.Timedelta(days=1)).to_datetime64())
    if not n:
        res.append({});continue
    delta=(minutes[:n]-clock+720)%1440-720
    delay=duration[:n]+.85*delta
    age=(t.to_datetime64()-order[:n])/np.timedelta64(1,'D')
    same=key[:n]==addr
    idx=np.argsort(delay)
    def q(w):
        ix=idx[counts[:n][idx]==1]; c=np.cumsum(w[ix])
        return max(0,np.interp(.5,c/c[-1],delay[ix]))
    gap=np.abs(delta)
    w=np.exp(-gap/80-age/60)*np.where(carrier[:n]==brand,1,.02)*np.where(district[:n]==region,1,.06)*np.where(same,1,.25)
    base=q(w)
    w/=counts[:n]
    s=sim[ids.iloc[i],A[:n]]
    bnd=np.where((minutes[:n]>=1020)==(clock>=1020),1,.25) if 780<clock<1200 else 1
    am=clock<900
    vals=dict(base=base)
    for rate,ageK in [(120,30),(140,30),(120,45)]:
     p=w*np.exp(gap*(1/80-1/rate)+age*(1/60-1/ageK))
     for kind,fac in enumerate([1,.5,.1,.02]):
        vals[f'{rate}-{kind}']=q(p*np.where(bnd==1,1,fac))
    res.append(vals)
 return pd.DataFrame(res)
x=kernels()
for k in x:
 d['相似中位']=x[k]; parts=[]
 for m in ['2026-08','2026-09','2026-10']:
    tr=d[d.end<pd.Timestamp(m+'-01')]
    tr=tr.dropna(subset=['相似中位'])
    mod=CatBoostRegressor(iterations=120,depth=5,learning_rate=.06,loss_function='MAE',random_seed=19,verbose=False,allow_writing_files=False,thread_count=4,one_hot_max_size=48)
    cols=['品牌','区','分钟','相似中位']
    mod.fit(tr[cols],tr.y,cat_features=['品牌','区'])
    b=d[d.月==m]
    parts.append(pd.Series(mod.predict(b[cols]),index=b.index))
 pred=pd.concat(parts)
 e=(d.y-(.75*x[k]+.25*pred)).abs()
 print(k,e.mean().round(2),e.groupby(d.月).mean().round(2).tolist()[-3:],(d.y-x[k]).abs().groupby(d.月).mean().round(2).tolist()[2:5])

