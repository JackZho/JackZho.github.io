from pickup import *

def more(b,h):
    b=snapshot(b,h)
    def aug(x):
        x=x.copy()
        x['区域品牌']=x.区+'-'+x.品牌
        x['时段']=x.小时.map(lambda a:'日' if a<15 else ('黄昏' if a<18 else '夜'))
        x['区域时段']=x.区域品牌+x.时段
        x['地址品牌']=x.key+'-'+x.品牌
        x['终点']=x.end.dt.hour*60+x.end.dt.minute
        x['偏移']=x.分钟+x.y-(x.小时>=17)*1440
        x['截单']=(x.t.dt.dayofweek+1*(x.小时>=17))%7
        x['收件日']=x.截单.isin([5,6]).astype(int)
        x['钟摆']=np.sin(x.分钟*np.pi/720)
        x['文本数字']=x.addr.str.count('[0-9]')
        return x
    b,h=aug(b),aug(h)
    for k in ['区域品牌','区域时段','地址品牌']:
        g=h.groupby(k)
        b[k+'钟']=b[k].map(g.终点.median())
        b[k+'偏']=b[k].map(g.偏移.median())
        b[k+'量']=b[k].map(g.size()).fillna(0)
    return b

g1=['品牌','区','分钟']
g2=g1+['星期','周末','可见长度','门牌提示','场景']
g3=g2+['区域品牌']
g4=g3+['截单','收件日','文本数字','钟摆']
g5=g4+['区域品牌钟','区域时段偏','地址品牌钟','地址品牌量']
g6=g1+['区域品牌','区域品牌钟','区域时段偏']
g7=g4+['地址品牌量','地址品牌钟']
g8=CORE+['区域品牌','区域品牌钟','区域时段偏']
def pred(tr,b,cols,depth=6,its=220,rate=.06,loss='MAE',off=False):
    cats=[col for col in cols if col in CATEGORIES+['区域品牌','区域时段','地址品牌']]
    model=CatBoostRegressor(iterations=its,depth=depth,learning_rate=rate,loss_function=loss,
                        random_seed=19,verbose=False,allow_writing_files=False,thread_count=4,
                        one_hot_max_size=48)
    model.fit(Pool(tr[cols],tr.偏移 if off else tr.y,cat_features=cats))
    p=model.predict(Pool(b[cols],cat_features=cats))
    return np.maximum(0, p-(b.分钟-1440*(b.小时>=17)) if off else p)

def prep():
    d,_=read()
    batches=[]
    for month,b in d.groupby('月'):
        start=pd.Timestamp(month+'-01')
        h=d[d.end<start]
        batches.append(more(b,h))
    return pd.concat(batches)

if __name__=='__main__':
    x=prep()
    for i,cols in enumerate([g1,g2,g3,g4,g5,g6,g7,g8]):
        for off in [False,True]:
            result=[]
            for m,b in x[x.月>='2026-06'].groupby('月'):
                tr=x[x.end<pd.Timestamp(m+'-01')]
                err=(pred(tr,b,cols,off=off)-b.y).abs()
                result.append(err)
            print(i+1,off,[round(v.mean(),1) for v in result],round(pd.concat(result[2:]).mean(),1))
