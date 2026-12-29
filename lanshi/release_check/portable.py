"""Export numerical splits and anonymous category tests for a standalone browser."""
import json
import numpy as np
import pandas as pd
from pickup import read, evaluate, OUT, ROOT
from report import alias_map, number, SAFE, assemble, html_json
from modeling import Monthly, enrich
from quality import write_audit, stability
from scenario import Simulator

def forest(model,d,ids):
    path=OUT/'forest.tmp.json'
    model.tree.save_model(str(path),format='json')
    obj=json.loads(path.read_text(encoding='utf8'))
    path.unlink()
    # Probe the split bits to replace categorical hashes with display codes.
    leaves=model.tree.calc_leaf_indexes(d[model.cols])
    trees=[]
    for i,t in enumerate(obj['oblivious_trees']):
        tests=[]
        for bit,s in enumerate(t['splits'] or []):
            if s['split_type']=='FloatFeature':
                tests.append([2+s['float_feature_index'],s['border']])
            else:
                assert s['split_type']=='OneHotFeature'
                k=s['cat_feature_index']
                col=model.cols[k]
                vals=d.loc[(leaves[:,i]>>bit)&1==1,col].unique()
                assert len(vals)==1
                tests.append([k,ids[col][vals[0]]])
        trees.append([tests,t['leaf_values']])
    return [obj['scale_and_bias'][1][0],float(model.q or 0) if np.isfinite(model.q) else 0,trees]

def reference_counts(history, orders):
    """与推理共用按完成时间排序、同秒组限权后的历史池。仅提供描述统计。"""
    parts=[]
    for day, batch in orders.groupby(orders.t.dt.normalize()):
        eligible=history[history.end<day-pd.Timedelta(days=1)]
        frame=pd.DataFrame(index=batch.index)
        for name,keys in [('同址',['key']),('同区同品牌',['区','品牌'])]:
            stats=eligible.groupby(keys).y.agg(['size','median'])
            indexed=batch[keys].join(stats,on=keys)
            frame[name+'组数']=indexed['size'].fillna(0).astype(int)
            frame[name+'原始中位']=indexed['median']
        parts.append(frame)
    result=pd.concat(parts).sort_index()
    if not result.同址组数.eq(orders.历史同址).all():
        raise ValueError('地址参照统计与模型历史池不一致')
    return result

def prepare(v=None):
    import transfer, robustness, boundary
    transfer.run()
    robustness.run()
    boundary.run()
    d,a=read()
    ids=alias_map(d)
    (OUT/'audit.json').write_text(html_json(a),encoding='utf8')
    v=evaluate(d) if v is None else v.copy()
    write_audit(v,OUT)
    rich=enrich(d,d)
    models={}
    for month in pd.date_range('2026-04','2026-12',freq='MS'):
        models[str(month)[:7]]=forest(Monthly(rich[rich.end<month]),rich,ids)
    h=d.sort_values('end',kind='stable').drop_duplicates(['品牌','key','t'])
    seconds=lambda s:(s-pd.Timestamp('1970-01-01')).dt.total_seconds().astype(int)
    pool=list(zip(h.index.tolist(),seconds(h.t),seconds(h.end)))
    refs=reference_counts(h,v)
    v=v.join(refs)
    # Copy only derived features. Never serialize rider or office identifiers.
    v['周型']=np.where(v.周末,'周末','周一至五')
    v['地貌']=np.select([v.场景=='乡镇',v.场景.isin(['街路','住宅'])],['乡镇词','街路住宅词'],'未判定')
    for m,b in v.groupby('月'):
        start=pd.Timestamp(m)
        past=d[d.end<start]
        week=past[past.end>=start-pd.Timedelta(days=7)]
        v.loc[b.index,'人员负荷']=np.where(b.rider.map(week.rider.value_counts()).fillna(0)>=5,'近周≥5单','近周<5单')
        for label,series in [('网点均值',past.groupby('site').y.mean()),('网点P90',past.groupby('site').y.quantile(.9))]:
            v.loc[b.index,label]=b.site.map(series)
    cols='周型 地貌 人员负荷 网点均值 网点P90 可见长度 遮盖数 门牌提示 星期 网点近周量 网址历史 快递员中位 历史同址'.split()
    rows=json.loads(number(v,ids)[SAFE+cols+['同址原始中位','同区同品牌组数','同区同品牌原始中位']].to_json(orient='records',force_ascii=False,double_precision=7))
    memo=(OUT/'数据审计.md').read_text(encoding='utf8')
    bundle=[rows,Simulator().presets(ids),stability(v),json.loads((OUT/'model_benchmark.json').read_text(encoding='utf8')),models,pool,memo,a]
    (OUT/'bundle.json').write_text(html_json(bundle),encoding='utf8')

def publish():
    rows,sim,boot,bench,*extra=json.loads((OUT/'bundle.json').read_text(encoding='utf8'))
    experiment=json.loads((OUT/'robustness.json').read_text(encoding='utf8'))
    sensitivity=OUT/'boundary.json'
    if sensitivity.is_file():
        experiment['boundary']=json.loads(sensitivity.read_text(encoding='utf8'))
    audit_file=OUT/'address_holdout.json'
    if audit_file.is_file():
        strict=json.loads(audit_file.read_text(encoding='utf8'))
        total=strict['total']
        if total['rows']!=len(rows) or not np.isclose(total['standard'],np.mean([abs(row['y']-row['下单']) for row in rows]),atol=1e-6,rtol=0):
            raise ValueError('逐地址实验结果过期，请运行 address_holdout.py 重新复核')
        experiment['strict']=strict
    if len(experiment['altStatus'])!=len(rows):
        raise ValueError('分侧校准样本量与回测不一致')
    for row,status in zip(rows,experiment.pop('altStatus')):
        row['分侧判定']=status
    scores=json.loads((OUT/'transfer.json').read_text(encoding='utf8'))
    bench={'point':[dict(name=r['name'],metrics=r['metrics']) for r in bench['point']], 'capacity':bench['capacity']}
    board=assemble(rows,sim,boot,bench).replace('__ENGINE__','const experiment='+html_json(experiment)+';const transfer='+html_json(scores)+';const [models,pool,memo,audit]='+html_json(extra)+';\n'+(ROOT/'local.js').read_text(encoding='utf8'))
    for path in [ROOT/'揽时.html',OUT/'揽时.html']:
        path.write_text(board,encoding='utf8')

if __name__=='__main__':
    import sys
    if '--layout' not in sys.argv: prepare()
    if (ROOT/'local.js').exists(): publish()


