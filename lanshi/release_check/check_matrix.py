"""Optional offline Edge parity sweep. Inputs are anonymous aliases; logs contain aggregate errors only."""
import itertools
import json
import numpy as np
import pandas as pd
from playwright.sync_api import sync_playwright
from pickup import read,ROOT,OUT
from modeling import enrich,Monthly
from report import alias_map

def compare(page,d,rich,ids,day,items):
    start=min(pd.Timestamp(day).to_period('M').start_time,pd.Timestamp('2026-12-01'))
    model=Monthly(rich[rich.end<start]) if start>=pd.Timestamp('2026-04-01') else None
    maximum=0
    for i in range(0,len(items),128):
        part=items[i:i+128]
        q=pd.DataFrame(part,columns=['key','区','品牌','clock'])
        q['t']=pd.to_datetime(day+' '+q.clock)
        b=enrich(d,q)
        point=model.predict(b,explain=False).下单 if model else b.相似中位
        margin=model.q if day>='2026-06' else 0
        low=np.minimum(point,np.maximum(0,b.相似下分位-margin))
        high=np.maximum(point,b.相似上分位+margin)
        expected=np.column_stack([point,low,high,b.历史同址])
        args=[[day,h,ids['品牌'][brand],ids['区'][zone],ids['key'].get(key,'')] for key,zone,brand,h in part]
        got=page.evaluate("""args=>args.map(params=>{
            const r=estimate(...params);
            if(!Number.isFinite(r.share)||r.share<0||r.share>1.000001)throw Error('invalid support')
            return [r.下单,r.lo,r.hi,r.n];
        })""",args)
        delta=float(np.max(np.abs(np.asarray(got,dtype=float)-expected)))
        if not np.isfinite(delta) or delta>.000001:
            raise AssertionError((day,i,delta))
        maximum=max(maximum,delta)
    return dict(date=day,cases=len(items),max_delta=maximum)

def main():
    d,_=read()
    rich=enrich(d,d)
    ids=alias_map(d)
    addresses=list(d.drop_duplicates('key')[['key','区']].itertuples(index=False,name=None))
    brands=list(ids['品牌'])
    cases=[(key,zone,brand,h) for (key,zone),brand,h in itertools.product(
        addresses,brands,['08:00','16:59','17:00','17:01','23:59'])]
    cold=[('',zone,brand,h) for zone,brand,h in itertools.product(
        ids['区'],brands,['00:00','07:59','13:00','16:30','17:30','20:00','23:59'])]
    days=['2026-03-17','2026-04-01','2026-05-31','2026-06-01','2026-07-31',
          '2026-08-01','2026-09-01','2026-10-01','2026-11-02','2026-12-01','2027-01-01','2261-12-31']
    records=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        page=browser.new_page(offline=True)
        page.goto((ROOT/'揽时.html').as_uri())
        for day in days:
            records.append(compare(page,d,rich,ids,day,cold))
            print(records[-1],flush=True)
        records.append(compare(page,d,rich,ids,'2026-10-20',cases))
        print(records[-1],flush=True)
        browser.close()
    (OUT/'matrix.json').write_text(json.dumps(records,indent=2),encoding='utf8')

if __name__=='__main__':main()
