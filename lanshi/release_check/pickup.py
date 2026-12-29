"""Local competition pipeline. All durations in minutes."""
from pathlib import Path
import os
import json
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool
from modeling import Monthly, enrich, prepare

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'private'
CATEGORIES = ['品牌','省','市','区','场景']
HISTORY = {'地址':'key','网点':'site','快递员':'rider','品牌':'品牌'}

SOURCE=['快递品牌','省','市','区','寄件地址（脱敏）','快递员id','网点id','下单时间','取件时间','网点地址（脱敏）']

def read(dedup=True):
    # Allow a read-only original workbook outside a clean reproduction directory.
    path=Path(os.getenv('LANSHI_WORKBOOK',ROOT/'快递上门揽件数据集.xlsx'))
    return preprocess(pd.read_excel(path),dedup)

def preprocess(raw,dedup=True):
    """按重复、时间、核心字段、地址依次隔离。计数互斥，保留原始表。"""
    if list(raw)!=SOURCE:
        raise ValueError('源表十列名称或顺序不符，请核对数据字典')
    d = (raw.drop_duplicates() if dedup else raw).copy()
    removed=len(raw)-len(d)
    d.columns=['品牌','省','市','区','addr','rider','site','t','end','office']
    for k in ['t','end']:
        # 未声明单位的数值不可直接按纳秒解释为 1970 年时间戳。
        values=d[k].mask(d[k].map(lambda v:isinstance(v,(int,float,np.number))))
        d[k]=pd.to_datetime(values,errors='coerce',format='mixed')
    unreadable=int(d[['t','end']].isna().any(axis=1).sum())
    d['y']=(d.end-d.t).dt.total_seconds()/60
    reversed_time=int(d.y.le(0).sum())
    d=d.dropna(subset=['t','end']).query('y>0').sort_values('t').reset_index(drop=True)
    for k in ['品牌','省','市','区','addr','office','site','rider']:
        d[k]=d[k].fillna('').astype(str).str.normalize('NFKC').str.replace(r'\s+','',regex=True)
    missing=d[['品牌','省','市','区']].eq('').any(axis=1)
    d=d.loc[~missing].copy()
    a=d.addr.str.replace('*','',regex=False)
    # 无可用文本时不能将同区所有占位符视为同一住址。
    placeholder=a.str.fullmatch(r'[\W_]*|无|不详|暂无|空|null|none|n/a',case=False)
    corrupted=a.str.contains('�|乱码|未知')
    d=d.loc[~(placeholder|corrupted)].copy().reset_index(drop=True)
    d['key']=d.省.str.cat([d.市,d.区,d.addr],sep='|')
    a=d.addr.str.replace('*','',regex=False)
    d['可见长度']=a.str.len()
    d['遮盖数']=d.addr.str.count(r'\*')
    d['门牌提示']=a.str.contains('号|栋|楼|室').astype(int)
    d['场景']=np.select([a.str.contains(p) for p in ['村|乡|镇','小区|公寓|苑','路|街|巷','学校|大学']],['乡镇','住宅','街路','校园'],'其他')
    d['质量']=np.where(a.str.len()<4,'低信息','常规')
    d['分钟']=d.t.dt.hour*60+d.t.dt.minute
    d['星期']=d.t.dt.weekday
    d['周末']=(d.星期>=5).astype(int)
    d['小时']=d.t.dt.hour
    d['月']=d.t.dt.to_period('M').astype(str)
    audit=dict(输入=len(raw),重复=int(raw.duplicated().sum()),去重删除=removed,无效时间=unreadable+reversed_time,
               无法解析=unreadable,非正等待=reversed_time,缺核心字段=int(missing.sum()),
               地址占位=int(placeholder.sum()),地址异常=int(corrupted.sum()),
               跨省市名=int((d.groupby('市').省.nunique()>1).sum()),
               跨市区名=int((d.groupby('区').市.nunique()>1).sum()),
               跨品牌网点=int((d.groupby('site').品牌.nunique()>1).sum()),
               跨品牌人员=int((d.groupby('rider').品牌.nunique()>1).sum()),
               保留=len(d),缺失=int(raw.isna().sum().sum()),低信息=int((d.质量=='低信息').sum()),
               多地址网点=int((d.groupby('site').office.nunique()>1).sum()),超过48小时=int((d.y>2880).sum()))
    if sum(audit[k] for k in ['去重删除','无效时间','缺核心字段','地址占位','地址异常','保留'])!=len(raw):
        raise ValueError('数据清洗各阶段计数不守恒')
    return d,audit

def snapshot(batch,h):
    # Frozen at month start. No same-month outcomes or post-order assignments in core model.
    b=batch.copy()
    for name,k in HISTORY.items():
        g=h.groupby(k).y
        b[name+'中位']=b[k].map(g.median())
        b[name+'样本']=b[k].map(g.size()).fillna(0)
    b['网点近周量']=b.site.map(h[h.end>=b.t.min().to_period('M').start_time-pd.Timedelta(days=7)].site.value_counts()).fillna(0)
    b['网址历史']=pd.MultiIndex.from_frame(b[['site','key']]).map(h.groupby(['site','key']).size()).fillna(0)
    b['地址状态']=np.where(b.地址样本>0,'老地址','新地址')
    b['网点状态']=np.where(b.网点样本>0,'已见网点','新网点')
    b['高峰']=np.where(b.小时.isin(h.小时.value_counts().head(4).index),'高峰','平峰')
    b['负荷']=np.where(b.网点近周量>=5,'近周≥5单','近周<5单')
    hour=b.小时.map(h.groupby('小时').y.median()).fillna(h.y.median())
    ref=h.groupby(['品牌','小时']).y.agg(['median','size'])
    b['基线']=b.join(ref[ref['size']>=5],on=['品牌','小时'])['median'].fillna(hour)
    b['小时基线']=hour
    return b

CORE=CATEGORIES+['分钟','星期','周末','可见长度','遮盖数','门牌提示','品牌中位','品牌样本','地址中位','地址样本','基线']
PLUS=CORE+['网点中位','网点样本','快递员中位','快递员样本','网点近周量','网址历史']

def fit(tr,b,cols):
    def pool(df,train=False):
        return Pool(df[cols],df.y if train else None,cat_features=CATEGORIES)
    m=CatBoostRegressor(iterations=220,depth=5,learning_rate=.055,loss_function='MAE',
                        random_seed=19,verbose=False,allow_writing_files=False,thread_count=4)
    m.fit(pool(tr,True))
    test=pool(b)
    pred=m.predict(test)
    shap=m.get_feature_importance(test,type='ShapValues',thread_count=4)
    assert np.allclose(shap.sum(axis=1),pred)
    return np.maximum(0,pred),pd.DataFrame(shap[:,:-1],columns=cols,index=b.index)

def backtest_frame(d):
    """Month-start snapshots for all folds, indexed by the original order row."""
    batches=[]
    for month,b in d.groupby('月'):
        start=pd.Timestamp(month+'-01')
        x=snapshot(b,d[d.end<start])
        x['_fold']=month
        batches.append(x)
    return pd.concat(batches).sort_index()


def evaluate(d):
    batches=[]
    rich=enrich(d,d)
    blind=enrich(d,d,address=False)
    for month,b in d.groupby('月'):
        start=pd.Timestamp(month+'-01')
        h=d[d.end<start]
        assert (h.t<start).all()
        x=snapshot(b,h)
        if month>='2026-06':
            train=pd.concat(batches)
            tr=train[train.end<start]
            x['旧下单'],_=fit(tr,x,CORE)
            x['派单'],_=fit(tr,x,PLUS)
            # Only previously resolved, out-of-time residuals calibrate future windows.
            if month>='2026-08':
                residual=(tr.y-tr.旧下单).abs().dropna()
                q=np.quantile(residual,.8,method='higher')
                x['旧下界']=(x.旧下单-q).clip(lower=0)
                x['旧上界']=x.旧下单+q
                model=Monthly(rich.loc[h.index])
                result=model.predict(rich.loc[b.index])
                x[result.columns]=result
                no_addr=Monthly(blind.loc[h.index],address=False)
                x['无地址']=no_addr.predict(blind.loc[b.index],explain=False).下单
                x['校准样本']=int((h.月>='2026-05').sum())
                x['训练样本']=int(rich.loc[h.index].相似中位.notna().sum())
                x['异常']=np.select([x.y>x.hi,x.y<x.lo],['超时','提前'],'区间内')
        batches.append(x)
    return pd.concat(batches).dropna(subset=['lo'])

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    d,audit=read()
    print(audit)
    v=evaluate(d)
    from report import build
    from benchmark import run_benchmark
    bench=run_benchmark(backtest_frame(d),v,OUT)
    full=evaluate(read(False)[0])
    build(v,full,audit,OUT,bench)
    (OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False),encoding='utf8')
    for key in ['小时基线','基线','下单','派单']:
        print(key,(v.y-v[key]).abs().groupby(v.月).mean())
    print(v.groupby('月').异常.value_counts(normalize=True))


