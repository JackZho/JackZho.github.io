"""Leave one carrier, site or district out of both tree fitting and reference retrieval."""
import json
import numpy as np
import pandas as pd
from modeling import Monthly, enrich
from pickup import read, OUT
from report import alias_map

def withheld(d, column, value):
    train=d.loc[d[column]!=value]
    test=d.loc[d[column].eq(value)&d.月.ge('2026-08')]
    if test.empty:
        return pd.DataFrame()
    assert not train[column].eq(value).any()
    rich=enrich(train,train)
    batch=enrich(train,test)
    parts=[]
    for month,b in batch.groupby('月'):
        h=rich.loc[rich.end<pd.Timestamp(month+'-01')]
        out=Monthly(h).predict(b)
        out['小时对照']=out.小时.map(h.groupby('小时').y.median()).fillna(h.y.median())
        parts.append(out)
    return pd.concat(parts)

def run():
    d,_=read()
    ids=alias_map(d)
    result=[]
    for col in ['品牌','区','site']:
        label='网点' if col=='site' else col
        folds=[]
        for val,code in ids[col].items():
            v=withheld(d,col,val)
            if v.empty:continue
            folds.append(v)
            if col!='site' or len(v)>=30:
                result.append(summary(label,code,v))
            if col=='site' and len(folds)%10==0:print('已复核网点',len(folds),flush=True)
        all_rows=pd.concat(folds)
        assert all_rows.index.is_unique and set(all_rows.index)==set(d[d.月>='2026-08'].index)
        result.append(dict(summary(label,'合计',all_rows),groups=len(folds)))
    OUT.mkdir(exist_ok=True)
    (OUT/'transfer.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
    return result

def summary(col,code,v):
    return dict(dim=col,code=code,n=len(v),mae=float((v.y-v.下单).abs().mean()),
                base=float((v.y-v.小时对照).abs().mean()),coverage=float(v.y.between(v.lo,v.hi).mean()),
                width=float(np.mean(v.hi-v.lo)/60))

if __name__=='__main__':
    for row in run():
        if row['code']=='合计':print(row)

