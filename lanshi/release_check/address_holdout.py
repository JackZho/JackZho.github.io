"""Optional strict leave-one-address-out audit. Retrains each fold and publishes aggregate metrics only."""
import json
import time
import numpy as np
import pandas as pd
from pickup import OUT,read,evaluate
from transfer import withheld

def describe(part):
    original=(part.normal-part.y).abs()
    audit=(part.下单-part.y).abs()
    return dict(rows=len(part),addresses=int(part.key.nunique()),standard=float(original.mean()),
                excluded=float(audit.mean()),base=float((part.小时对照-part.y).abs().mean()),
                covered=float(part.y.between(part.lo,part.hi).mean()),
                width=float((part.hi-part.lo).mean()/60),
                delta=float((audit-original).mean()))

def run():
    begin=time.monotonic()
    OUT.mkdir(exist_ok=True)
    d,_=read()
    normal=evaluate(d)
    keys=normal.key.unique()
    pieces=[]
    for idx,key in enumerate(keys,1):
        fold=withheld(d,'key',key)
        assert fold.历史同址.eq(0).all()
        assert fold.index.equals(normal[normal.key==key].index)
        block=fold[['key','月','y','下单','lo','hi','小时对照']].copy()
        block['normal']=normal.loc[fold.index,'下单']
        block['prestate']=normal.loc[fold.index,'地址状态']
        pieces.append(block)
        if idx%25==0 or idx==len(keys):
            print(idx,'/',len(keys),'addresses, elapsed seconds',round(time.monotonic()-begin),flush=True)
    v=pd.concat(pieces).sort_index()
    assert v.index.equals(normal.index)
    delta=(v.下单-v.y).abs()-(v.normal-v.y).abs()
    # Resample whole address groups, preserving repeated rows within each key.
    groups=delta.groupby(v.key).agg(['sum','size'])
    samples=np.random.default_rng(19).integers(0,len(groups),size=(5000,len(groups)))
    gains=groups['sum'].values[samples].sum(axis=1)/groups['size'].values[samples].sum(axis=1)
    result=dict(total=describe(v),by_month={m:describe(p) for m,p in v.groupby('月')},
                by_status={k:describe(p) for k,p in v.groupby('prestate')},
                equal_key_delta=float((groups['sum']/groups['size']).mean()),
                delta95=np.quantile(gains,[.025,.975]).tolist())
    (OUT/'address_holdout.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    print(result)
if __name__=='__main__':run()
