"""Sensitivity audit of the proposed 17:00 boundary, using one-minute paired queries."""
import json
import pandas as pd
from modeling import Monthly,local_history,LOCAL
from pickup import read,OUT

def study(d,months,half_width):
    b=d.copy()
    b[LOCAL]=local_history(d,d,transition=half_width)
    outputs=[]
    for month in months:
        start=pd.Timestamp(month+'-01')
        model=Monthly(b[b.end<start])
        outputs.append(model.predict(b[b.月==month],explain=False))
    scores=pd.concat(outputs)
    day=pd.Timestamp(months[-1]+'-20')
    seen=b[b.end<day-pd.Timedelta(days=1)].drop_duplicates(['品牌','key'])[['品牌','key','区']]
    cases=pd.concat([seen.assign(t=day+pd.Timedelta(minutes=m),分钟=m)
                     for m in [1019,1020]],ignore_index=True)
    cases[LOCAL]=local_history(d,cases,transition=half_width)
    predicted=model.predict(cases,explain=False)
    absolute=(predicted.下单+predicted.分钟).to_numpy().reshape(2,-1)
    shift=abs(absolute[1]-absolute[0])
    errors=(scores.y-scores.下单).abs()
    near=errors[(scores.分钟-1020).abs()<=15]
    return dict(mae=float(errors.mean()),n=len(errors),near_n=len(near),near_mae=float(near.mean()),
                combinations=len(seen),jumps=int((shift>60).sum()),
                crossings=int(((absolute[0]>=1440)!=(absolute[1]>=1440)).sum()),
                p90=float(pd.Series(shift).quantile(.90)))

def run():
    d=read()[0]
    past=d[d.end<'2026-08-01']
    dev={}
    for width in [0,2,5,10,15]:
        dev[width]=study(past,['2026-06','2026-07'],width)
        print('dev',width,dev[width],flush=True)
    # Use only development metrics for ranking. Keep the same candidate for the later period.
    stable=[w for w in dev if w and dev[w]['jumps']<=dev[0]['jumps']/2]
    selected=min(stable or [2,5,10,15],key=lambda w:dev[w]['mae'])
    later={w:study(d,['2026-08','2026-09','2026-10'],w) for w in [0,selected]}
    output=dict(development=dev,selected=selected,later=later)
    print('later',later)
    (OUT/'boundary.json').write_text(json.dumps(output,indent=2,allow_nan=False),encoding='utf8')
    return output

if __name__=='__main__':run()
