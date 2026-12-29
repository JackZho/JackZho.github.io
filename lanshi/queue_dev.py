import sys
sys.path.insert(0,'.')
from evidence import *
from catboost import CatBoostRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
def queue(d,v):
 h=d.sort_values('end',kind='stable').drop_duplicates(['品牌','key','t'])
 sec=lambda x:x.values.astype('datetime64[s]').astype(np.int64)
 a=sec(h.t);e=sec(h.end);y=h.y.values; brand=h.品牌.values;region=h.区.values;key=h.key.values;minutes=h.分钟.values
 for t,m,b,z,k,p in zip(sec(v.t),v.分钟,v.品牌,v.区,v.key,v.下单):
    delta=(t-a)/60
    ca=brand==b;zo=region==z;ke=key==k
    feats={}
    for name,mask in [('brand',ca),('zone',zo),('flow',ca&zo),('addr',ke)]:
     mask=mask&(a<t)
     pending=mask&(e>=t)
     done=mask&(e<t)
     for hrs in [2,6,24,48]:
        recent=delta<=hrs*60
        active=pending&recent
        closed=done&recent
        feats[name+'p'+str(hrs)]=int(active.sum())
        feats[name+'c'+str(hrs)]=int(closed.sum())
        feats[name+'w'+str(hrs)]=np.max(delta[active],initial=0)
        feats[name+'u'+str(hrs)]=int(np.sum((e>=t-hrs*3600)&done))
     feats[name+'time']=min(4320,(t-np.max(e[done],initial=0))/60)
    yield feats
def run(d):
 v,_=baseline(d,['2026-05','2026-06','2026-07'])
 f=pd.DataFrame(queue(d,v),index=v.index)
 y=(v.y-v.下单).clip(-720,720)
 core=v[['下单','相似中位','附近跨日率','历史同址','分钟','相似下分位','相似上分位']]
 out=[]
 for name,feat in [('all',f),('route',f.filter(regex='flow|addr')),('zone',f.filter(regex='zone|brand')),('extended',f.join(core)),('plus',f.filter(regex='flow|addr').join(core))]:
    for mode in ['ridge','tree','mae','base']:
     est=[]
     for m in ['2026-06','2026-07']:
        train=v.end<pd.Timestamp(m);test=v.月==m
        if mode=='ridge':model=make_pipeline(StandardScaler(),Ridge(alpha=3000))
        elif mode!='base':model=CatBoostRegressor(loss_function='MAE' if mode=='mae' else 'RMSE',iterations=55,depth=3,learning_rate=.04,random_seed=19,thread_count=2,verbose=False,allow_writing_files=False)
        if mode!='base':
            model.fit(feat[train],y[train]); pred=model.predict(feat[test])
        else:pred=0
        est.append((v[test].下单+pred).clip(lower=0))
     p=pd.concat(est)
     r=error(v.loc[p.index],p)
     out.append([name,mode,r['mae'],r['group'],*r['month'].values(),r['rmse']])
 return pd.DataFrame(out)
if __name__=='__main__':
 d=read()[0];print(run(d[d.end<'2026-08-01']).round(2).sort_values(2).head(14).to_string())
