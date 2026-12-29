"""Event-time kernel and CatBoost blend for local ETA replay."""
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

LOCAL=['相似下分位','相似中位','相似上分位','历史同址','附近跨日率']

def local_history(history,batch,address=True,legacy=False,*,adaptive=True,regional=True,rapid=True,bandwidth=140.,decay=30.,tail_weight=.1,alignment_minutes=480.,transition=0):
    """每单只看前天及以前已取件的历史。零权重的未来行也不得进入分位数插值。"""
    h=history.sort_values('end',kind='stable')
    # 只对历史参照池限权，训练目标和评估样本均保留。按完成时间排序后，
    # 每组最早完成的一条在截止时即可确定，不需要知道该组最终有几件。
    if not legacy:
        h=h.drop_duplicates(['品牌','key','t'])
    end=h.end.to_numpy()
    minutes=h.分钟.to_numpy()
    duration=h.y.to_numpy()
    carrier=h.品牌.to_numpy()
    district=h.区.to_numpy()
    key=h.key.to_numpy()
    order=h.t.to_numpy()
    out=[]
    for t,clock,brand,region,addr in batch[['t','分钟','品牌','区','key']].itertuples(index=False,name=None):
        n=end.searchsorted((t.normalize()-pd.Timedelta(days=1)).to_datetime64())
        if not n:
            out.append((np.nan,np.nan,np.nan,0,np.nan))
            continue
        delta=(minutes[:n]-clock+720)%1440-720
        # 短等待更接近固定耗时，长等待更接近固定揽件时刻。
        # 仅使用截止日前已完成的历史耗时，当前订单不需要标签。
        adjust=adaptive and not legacy
        alignment=np.minimum(1.,duration[:n]/alignment_minutes) if adjust else .85
        delay=duration[:n]+alignment*delta
        # Removing a common age offset preserves relative weights and avoids underflow.
        anchor=min(t.to_datetime64(),end[n-1]+np.timedelta64(365,'D'))
        age=(anchor-order[:n])/np.timedelta64(1,'D')
        if legacy: bandwidth,decay=80,60
        w=np.exp(-np.abs(delta)/bandwidth-age/decay)*np.where(carrier[:n]==brand,1,.02)
        if adjust:
            w*=np.where(duration[:n]>26*60,tail_weight,1.)
        # 下午使用软边界。17时是经验分界，不能当作网点的正式截单时间。
        edge=abs(clock-1020)
        localized=adjust and regional and address
        if not legacy and 780 < clock < 1200:
            penalty=.1+.2*max(0,1-edge/60) if localized else .1
            if transition>0:
                # Blend the two sides gradually. At the boundary both have equal prior weight.
                p=float(np.clip(.5+(clock-1020)/(2*transition),0,1))
                p=p*p*(3-2*p)
                w*=penalty+(1-penalty)*np.where(minutes[:n]>=1020,p,1-p)
            else:
                w*=np.where((minutes[:n]>=1020)==(clock>=1020),1.,penalty)
        if localized and 480<=clock<1200:
            zone=(carrier[:n]==brand)&(district[:n]==region)
            # 临近分界时，局部相近时刻的履约记录更有参考价值。
            if edge<30:
                w*=1+30*zone*np.exp(-np.abs(delta)/60)*(1-edge/30)
            # 截止日前按完成时间排列的最近五次日间寄件。
            if rapid:
                last=np.flatnonzero(zone&(minutes[:n]>=480)&(minutes[:n]<1200))[-5:]
                if (duration[last]<60).sum()>=2:
                    w*=np.where(zone&(duration[:n]<60),10.,1.)
        same=key[:n]==addr
        if address:
            w*=np.where(district[:n]==region,1,.06)*np.where(same,1,.25)
        idx=np.argsort(delay,kind='stable')
        c=np.cumsum(w[idx])
        q=np.maximum(0,np.interp([.3,.5,.7],c/c[-1],delay[idx]))
        cross=np.average(delay+clock>=1440,weights=w)
        out.append((*q,int(same.sum()),cross))
    return pd.DataFrame(out,columns=LOCAL,index=batch.index)

def enrich(history,batch,address=True):
    b=batch.copy()
    b['分钟']=b.t.dt.hour*60+b.t.dt.minute
    b[LOCAL]=local_history(history,b,address)
    b['地址状态']=np.where(b.历史同址>0,'老地址','新地址')
    return b

class Monthly:
    """月初冻结树和校准量，日间只更新相似样本池。"""
    def __init__(self,train,address=True,tree_weight=.10):
        self.tree_weight=tree_weight
        tr=train.dropna(subset=['相似中位'])
        self.cats=['品牌','区'] if address else ['品牌']
        self.cols=self.cats+['分钟','相似中位']
        self.center=tr.相似中位.mean()
        self.tree=CatBoostRegressor(iterations=120,depth=5,learning_rate=.06,loss_function='MAE',
                            random_seed=19,verbose=False,allow_writing_files=False,thread_count=4,
                            one_hot_max_size=48)
        self.tree.fit(Pool(tr[self.cols],tr.y,cat_features=self.cats))
        cal=tr[tr.月>='2026-05']
        err=np.maximum(cal.相似下分位-cal.y,cal.y-cal.相似上分位)
        self.q=max(0,err.quantile(.8,interpolation='higher'))

    def predict(self,batch,explain=True):
        b=batch.copy()
        pool=Pool(b[self.cols],cat_features=self.cats)
        b['新版树']=self.tree.predict(pool,thread_count=4)
        local=1-self.tree_weight
        b['下单']=local*b.相似中位+self.tree_weight*b.新版树
        if (b.下单<0).any():
            raise ValueError('出现负等待时间，请检查训练分布')
        if not explain:
            return b
        b['尺度']=self.q
        b['lo']=np.minimum(b.下单,np.maximum(0,b.相似下分位-self.q))
        b['hi']=np.maximum(b.下单,b.相似上分位+self.q)
        # 直接项在相似中位特征上中心化，再叠加树的 SHAP 分解。
        sh=self.tree.get_feature_importance(pool,type='ShapValues',thread_count=4)*self.tree_weight
        sh[:,-1]+=local*self.center
        sh[:,self.cols.index('相似中位')]+=local*(b.相似中位.to_numpy()-self.center)
        if not np.allclose(sh.sum(axis=1),b.下单):
            raise ValueError('贡献分解与预测不一致')
        b['底值']=sh[:,-1]
        b['贡献值']=pd.DataFrame(sh[:,:-1],columns=self.cols).to_dict('records')
        b['贡献']=b.贡献值.map(lambda r:' · '.join(f'{k} {r[k]:+.0f}' for k in sorted(r,key=lambda j:-abs(r[j]))[:3]))
        return b

def prepare(d,month='2026-10'):
    """同月情景推演，仅需时间、品牌、区和脱敏地址匹配键。"""
    start=pd.Timestamp(month+'-01')
    h=d[d.end<start]
    model=Monthly(enrich(h,h))
    def predict(raw_batch):
        if not raw_batch.t.dt.to_period('M').eq(start.to_period('M')).all():
            raise ValueError('试算时间必须在模型对应月份内')
        b=raw_batch[['t','品牌','区','key']].copy()
        result=model.predict(enrich(d,b))
        return result.drop(columns=['品牌','区','key'])
    return predict


