"""Build portable in-browser analysis. Only fields on the allow list enter the UI."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from district import city
from quality import stability, write_audit
from scenario import Simulator

ROOT=Path(__file__).resolve().parent
ALIASES=[('site','网点','S'),('key','地址','A'),('品牌','品牌','B'),('区','区','R')]
SAFE=['月','地址状态','网点状态','高峰','场景','负荷','质量','品牌','区','网点','地址',
      '时间','实际','预计','开始','结束','异常','贡献值','底值','下单','派单','基线','小时基线',
      'y','lo','hi','旧下单','旧下界','旧上界','无地址','相似中位','新版树']

def number(frame,aliases):
    f=frame.copy()
    for src,key,prefix in ALIASES:
        f[key]=f[src].map(aliases[src])
        if f[key].isna().any():
            raise ValueError(f'编号缺失 {key}')
    for key,minutes in [('时间',0),('实际',f.y),('预计',f.下单),('开始',f.lo),('结束',f.hi)]:
        f[key]=(f.t+pd.to_timedelta(minutes,unit='m')).dt.strftime('%m-%d %H:%M')
    return f

def html_json(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')

def alias_map(d):
    # Preserve all existing dashboard IDs before allocating IDs for earlier history.
    ordered=pd.concat([d[d.月>='2026-08'],d[d.月<'2026-08']])
    return {src:{val:f'{prefix}{i:03}' for i,val in enumerate(ordered[src].unique(),1)}
            for src,_,prefix in ALIASES}

def archive_rows():
    from pickup import read
    d,_=read()
    aliases=alias_map(d)
    f=pd.DataFrame({key:d[src].map(aliases[src]) for src,key,_ in ALIASES})
    f['下单']=d.t.dt.strftime('%Y-%m-%d %H:%M')
    f['揽件']=d.end.dt.strftime('%Y-%m-%d %H:%M')
    f['耗时']=d.y.round(1)
    return f.to_dict('records')

def assemble(safe,simulations,boot,bench):
    def read(name):
        return (ROOT/name).read_text(encoding='utf-8')
    substitutions={'__STYLE__':read('workbench.css'),'__CITY__':city(),
                   '__SIM__':html_json(simulations),'__BOOT__':html_json(boot),
                   '__BENCH__':html_json(bench),'__APP__':read('workbench.js'),
                   '__ARCHIVE__':html_json(archive_rows()),'__DATA__':html_json(safe)}
    html=read('board.html')
    for key,value in substitutions.items():
        html=html.replace(key,value)
    return html

def build(v,full,audit,out,bench=None):
    import dossier
    out.mkdir(exist_ok=True,parents=True)
    assert v.t.is_monotonic_increasing and v.index.is_unique
    assert np.isfinite(v[['下单','派单','lo','hi','基线']]).all().all()
    assert v.下单.between(v.lo,v.hi).all()
    aliases={src:{val:f'{p}{i:03}' for i,val in enumerate(v[src].unique(),1)}
             for src,_,p in ALIASES}
    short=number(v,aliases)
    import portable
    portable.prepare(v)
    portable.publish()
    dossier.render(short,number(full,aliases),audit,out,bench)
    import slides
    slides.render(short,bench,ROOT/'答辩演示.html')
    (out/'audit.json').write_text(html_json(audit),encoding='utf-8')


