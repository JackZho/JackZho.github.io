"""Time-only interventions for eight anonymized October examples."""
import argparse
import json
from datetime import datetime
import pandas as pd

DATES = ['2026-10-09','2026-10-17','2026-10-20']
TIMES = [f'{h:02d}:00' for h in range(24)]


def templates(d):
    # Select by inputs only. Replay *before* their actual order date.
    rows = d[d.t >= '2026-10-30'].drop_duplicates(['品牌','key'])
    return rows.groupby('品牌',sort=False).head(2).sort_values('t').reset_index(drop=True)


class Simulator:
    def __init__(self,d=None):
        from pickup import prepare, read
        d = read()[0] if d is None else d
        self.templates = templates(d)
        self.predict = prepare(d)

    def run(self, jobs):
        batch = self.templates.iloc[[idx for idx,_,_ in jobs]].copy().reset_index(drop=True)
        batch['t'] = [datetime.strptime(day+' '+hr,'%Y-%m-%d %H:%M') for _,day,hr in jobs]
        if not ((batch.t>='2026-10-01') & (batch.t<'2026-10-30')).all():
            raise ValueError('支持 2026 年 10 月 1 至 29 日')
        # Neither fulfillment labels nor dispatcher assignments go to the scoring path.
        batch['y'],batch['end'],batch['site'],batch['rider'],batch['office']=0.,pd.NaT,'unknown','unknown',''
        forecast=self.predict(batch)
        assert len(jobs)==len(forecast) and forecast.index.equals(batch.index)
        assert forecast.下单.between(forecast.lo,forecast.hi).all()
        fields=['下单','lo','hi','底值','贡献值']
        return json.loads(forecast[fields].to_json(orient='records',force_ascii=False,double_precision=6))

    def query(self,idx,day,hour):
        if type(idx) is not int or not 0<=idx<len(self.templates):
            raise ValueError('没有该样本')
        hours=sorted(set(TIMES+[hour]))
        return dict(zip(hours,self.run([(idx,day,time) for time in hours])))

    def presets(self, aliases):
        items=[]
        for _,row in self.templates.iterrows():
            label=' · '.join([aliases['key'][row.key],aliases['品牌'][row.品牌],row.场景])
            items.append({'label':label,'results':{day:{} for day in DATES}})
        jobs=[(idx,day,time) for idx in range(len(items)) for day in DATES for time in TIMES]
        for (idx,day,hr),result in zip(jobs,self.run(jobs)):
            items[idx]['results'][day][hr]=result
        return {'items':items,'dates':DATES}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--time',default='2026-10-20 16:00')
    cli.add_argument('--case',type=int,default=1)
    args=cli.parse_args()
    day,hour=args.time.split()
    results=Simulator().query(args.case-1,day,hour)
    for time in sorted({hour,'16:00','17:00'}):
        r=results[time]
        def stamp(key):
            return (pd.Timestamp(day+' '+time)+pd.Timedelta(minutes=r[key])).strftime('%m-%d %H:%M')
        print(time,'预计上门',stamp('下单'),'窗口',stamp('lo'),'至',stamp('hi'))

