"""Rolling validation. Pick one challenger before opening later results.
No label is used to build a same-day prediction or same-month interval.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from pickup import OUT,read
from modeling import Monthly,local_history,LOCAL

OPTIONS={'当前方案':{},'缩短时间带宽':dict(bandwidth=90),'扩大时间带宽':dict(bandwidth=200),
         '加快近期衰减':dict(decay=15),'放缓近期衰减':dict(decay=60),
         '强化长尾降权':dict(tail_weight=.025),'减弱长尾降权':dict(tail_weight=.4),
         '提前完全对齐':dict(alignment_minutes=300),'推迟完全对齐':dict(alignment_minutes=720)}
INTERVALS=['统一校准','按新老地址','按傍晚分层','分侧校准']

def forecast(d,months,params):
    b=d.copy()
    b[LOCAL]=local_history(d,d,**params)
    b['时段组']=b.小时.between(16,18)
    b['地址组']=b.历史同址.gt(0)
    parts=[]
    for month in months:
        start=pd.Timestamp(month+'-01')
        train=b[b.end<start]
        test=b[b.月.eq(month)]
        out=Monthly(train).predict(test)
        cal=train[train.月.ge('2026-05')].copy()
        cal['偏差']=np.maximum(cal.相似下分位-cal.y,cal.y-cal.相似上分位)
        # Small strata fall back to the pooled quantile.
        for idx,col in enumerate(['地址组','时段组'],1):
            grp=cal.groupby(col).偏差
            offsets=grp.quantile(.8,interpolation='higher').clip(lower=0).where(grp.size()>=60)
            q=out[col].map(offsets).fillna(out.尺度)
            out[f'l{idx}']=np.minimum(out.下单,(out.相似下分位-q).clip(lower=0))
            out[f'h{idx}']=np.maximum(out.下单,out.相似上分位+q)
        lower=max(0,(cal.相似下分位-cal.y).quantile(.9,interpolation='higher'))
        upper=max(0,(cal.y-cal.相似上分位).quantile(.9,interpolation='higher'))
        out['l3']=np.minimum(out.下单,(out.相似下分位-lower).clip(lower=0))
        out['h3']=np.maximum(out.下单,out.相似上分位+upper)
        parts.append(out)
    return pd.concat(parts)

def metrics(v,i=0):
    y=v.y
    err=(v.下单-y).abs()
    l,h=(v.lo,v.hi) if not i else (v[f'l{i}'],v[f'h{i}'])
    assert (l<=v.下单).all() and (h>=v.下单).all()
    score=h-l+10*((l-y).clip(lower=0)+(y-h).clip(lower=0))
    return dict(n=len(v),mae=float(err.mean()),p90=float(err.quantile(.9,interpolation='higher')),
                hit=float(y.between(l,h).mean()),width=float((h-l).mean()/60),score=float(score.mean()/60),
                late=float((y>h).mean()),tail=float(err[y>1440].mean()),
                month={m:float(e.mean()) for m,e in err.groupby(v.月)})

def run():
    d,_=read()
    dev=d[d.end<'2026-08-01']
    result={'dev':{},'windows':{}}
    for key,p in OPTIONS.items():
        v=forecast(dev,['2026-06','2026-07'],p)
        result['dev'][key]=metrics(v)
        if not p:
            result['windows']={name:metrics(v,i) for i,name in enumerate(INTERVALS)}
        print(key,result['dev'][key]['mae'],flush=True)
    candidate=min(list(OPTIONS)[1:],key=lambda key:result['dev'][key]['mae'])
    candidate_i=min(range(1,4),key=lambda i:result['windows'][INTERVALS[i]]['score'])
    result.update(challenger=candidate,interval=INTERVALS[candidate_i],options=OPTIONS)
    # Freeze selection before assessing the later period. Always report both.
    (OUT/'selection.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    months=['2026-08','2026-09','2026-10']
    base=forecast(d,months,{})
    candidate_rows=forecast(d,months,OPTIONS[candidate])
    result['later']={'当前方案':metrics(base),candidate:metrics(candidate_rows)}
    result['laterWindows']={'统一校准':metrics(base),INTERVALS[candidate_i]:metrics(base,candidate_i)}
    # Frozen offsets for browser inference, with no order identifiers.
    b=d.copy()
    b[LOCAL]=local_history(d,d)
    result['offsets']={}
    for start in pd.date_range('2026-06','2026-12',freq='MS'):
        cal=b[(b.end<start)&(b.月>='2026-05')]
        result['offsets'][str(start)[:7]]=[
            max(0,float(err.quantile(.9,interpolation='higher')))
            for err in (cal.相似下分位-cal.y,cal.y-cal.相似上分位)]
    result['altStatus']=np.select([base.y>base.h3,base.y<base.l3],['超时','提前'],'区间内').tolist()
    # Resample whole order dates. Positive values favour the challenger.
    diff=(base.下单-base.y).abs()-(candidate_rows.下单-base.y).abs()
    daily=diff.groupby(base.t.dt.normalize()).agg(['sum','size'])
    ids=np.random.default_rng(19).integers(0,len(daily),(5000,len(daily)))
    gain=daily['sum'].values[ids].sum(axis=1)/daily['size'].values[ids].sum(axis=1)
    result['gain95']=np.quantile(gain,[.025,.975]).tolist()
    (OUT/'robustness.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
    print(result['later'],result['laterWindows'],result['gain95'])
    return result

if __name__=='__main__':run()
