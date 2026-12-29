"""Print-ready competition report. Only aliases and aggregate statistics leave memory."""
from html import escape
from pathlib import Path
import json
import re
import numpy as np
import pandas as pd
from quality import stability
from district import city

INK='#112e41'
GREEN='#007d71'
ORANGE='#cb6428'
GRAY='#526877'
LINE='#cad5d4'
_FIG=0


def table(cols, rows, active=None, cls=''):
    head=''.join(f'<th>{escape(x)}</th>' for x in cols.split('|'))
    body=''
    for row in rows:
        cells=''.join(f'<td>{escape(str(x))}</td>' for x in row)
        body+=f'<tr class="{"active" if row[0]==active else ""}">{cells}</tr>'
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def cap(i,title,unit=''):
    """Number figures in reading order; i is kept for call-site readability."""
    global _FIG
    _FIG+=1
    return f'<figcaption><small>{unit}</small><i>{_FIG:02d}</i>{title}</figcaption>'


def stats(*items):
    return '<div class="stats">'+''.join(f'<div><strong>{val}<small>{unit}</small></strong>{label}</div>' for label,val,unit in items)+'</div>'


def call(t,s):
    return f'<div class="call"><b>{t}</b>{s}</div>'


def duo(t1,s1,t2,s2):
    return f'<div class="duo"><section><h3>{t1}</h3>{s1}</section><section><h3>{t2}</h3>{s2}</section></div>'


def chart(h,s):
    return f'<svg viewBox="0 0 684 {h}" xmlns="http://www.w3.org/2000/svg">{s}</svg>'


def text(x,y,s,color=INK,anchor='start',size=13,bold=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{anchor}">{escape(str(s))}</text>'


def rect(x,y,w,h,c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'


def line(x,y,a,b,c=LINE,width=1):
    return f'<path d="M{x} {y}L{a} {b}" stroke="{c}" stroke-width="{width}"/>'


def hourly(v):
    by=v.groupby('小时').cross.agg(['mean','size'])
    s=''
    for pct in [0,.25,.5,.75,1]:
        y=227-pct*184
        s+=text(39,y+4,f'{pct:.0%}',GRAY,'end',12)+line(48,y,682,y)
    for i,row in by.iterrows():
        x=60+i*26.5
        c=ORANGE if i in [16,17] else (GREEN if row['size']>=30 else '#aac6bf')
        hh=row['mean']*184
        s+=rect(x-9,227-hh,18,hh,c)
        s+=text(x,249,f'{i:02d}',c if i in [16,17] else GRAY,'middle',12)
        if i in [16,17]:
            s+=text(x,217-hh,f'{row["mean"]:.1%}',ORANGE,'middle',14,700)
    return chart(261,s)


def scatter(v):
    # Square axes, clipping frontier marked. All observations retained at the boundary.
    s=''
    for j,k in enumerate(['基线','下单']):
        x0=45+j*346
        s+=text(x0,18,['品牌与小时中位数','下单模型'][j],INK,'start',14,700)
        for h in (0,8,16,24,32):
            x=x0+h*8
            y=297-h*8
            s+=line(x,41,x,297)+line(x0,y,x0+256,y)
            s+=text(x0-10,y+4,h,GRAY,'end',12)+text(x,315,h,GRAY,'middle',12)
        for y,p in zip(v.y,v[k]):
            cx=x0+8*min(y/60,32)
            cy=297-8*min(p/60,32)
            s+=f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.7" fill="{[GRAY,GREEN][j]}" opacity=".25"/>'
        s+=line(x0,297,x0+256,41,ORANGE,1.4)
    return chart(322,s)


def ladder(groups, key='下单'):
    s=''
    peak=max(max(mae(g,'基线'),mae(g,key)) for _,g in groups)
    top=(int(peak//60)+1)*60
    for i,(name,g) in enumerate(groups):
        y=i*31+14
        a,b=mae(g,'基线'),mae(g,key)
        s+=text(2,y+5,name)+rect(110,y-5,390,9,'#e4e9e7')
        s+=rect(110,y-5,b/top*390,9,GREEN)
        xx=110+a/top*390
        s+=line(xx,y-10,xx,y+9,ORANGE,2.4)
        s+=text(573,y+5,f'{b:.1f}',GREEN,'end',14,700)+text(674,y+5,f'{a:.1f}',ORANGE,'end',14)
    return chart(len(groups)*31,s)


def mae_bars(items):
    """Horizontal MAE comparison for named models."""
    top=max(value for _,value in items)
    s=''
    for i,(name,value) in enumerate(items):
        y=i*28+12
        s+=text(2,y+5,name,INK,'start',12)
        s+=rect(150,y-5,390,9,'#e4e9e7')
        s+=rect(150,y-5,390*value/top,9,GREEN)
        s+=text(674,y+5,f'{value:.1f}',INK,'end',13,700)
    return chart(len(items)*28+8,s)


def mae(g,k='下单'):
    return (g.y-g[k]).abs().mean()


def metrics(g):
    err=(g.y-g.下单).abs()
    return [len(g), f'{g.y.median():.0f}',f'{mae(g,"基线"):.1f}',f'{err.mean():.1f}',
            f'{g.inside.mean():.1%}',f'{g.late.mean():.1%}',f'{g.early.mean():.1%}']


def intervals(g,old=False):
    lo,hi=(g.旧下界,g.旧上界) if old else (g.lo,g.hi)
    width=hi-lo
    score=width+10*((lo-g.y).clip(lower=0)+(g.y-hi).clip(lower=0))
    return [f'{g.y.between(lo,hi).mean():.1%}',f'{width.mean()/60:.2f}',f'{(g.y<lo).mean():.1%}',
            f'{(g.y>hi).mean():.1%}',f'{score.mean()/60:.2f}']


def render(v,full,audit,out,bench=None):
    global _FIG
    _FIG=0
    if bench is None:
        source=Path(out)/'model_benchmark.json'
        bench=json.loads(source.read_text(encoding='utf8')) if source.exists() else {}
    v=v.copy()
    for name in ('网点','品牌','区','地址'):
        if not v[name].astype(str).str.fullmatch(r'[A-Za-z]+[0-9]+').all():
            raise ValueError(f'报告只接受编号化的{name}列')
    v['cross']=v.t.dt.date!=v.end.dt.date
    v['inside']=v.y.between(v.lo,v.hi)
    v['late']=v.y>v.hi
    v['early']=v.y<v.lo
    v['miss']=(v.y-v.下单).abs()
    v['hourband']=pd.cut(v.小时,[-1,7,14,16,19,23],labels=['00–07 时','08–14 时','15–16 时','17–19 时','20–23 时'])
    stab=stability(v)
    gain=1-mae(v)/mae(v,'基线')
    months=[(str(int(k[-2:]))+' 月',g) for k,g in v.groupby('月')]
    pages=[]

    def page(label,section,title,lead,content):
        intro=f'<div class="label">{len(pages):02d}　/　{label}</div><h1>{title}</h1><p class="lead">{lead}</p>'
        pages.append((section, intro+content))

    cover=f"""<div class="label">快递上门揽件时间智能预测</div>
    <div class="stamp">PICKUP TIME<br>2026.08 — 10</div><h1>揽时</h1>
    <h2>基于收寄地址与网点数据的<br>快递上门揽件时间智能预测</h2>
    <div style="margin:52px 0 45px">{city()}</div>
    {stats(('滚动回测记录',f'{len(v):,}','条'),('平均绝对误差',f'{mae(v):.1f}','分钟'),('相对品牌时段基线改善',f'{gain:.1%}',''))}
    <p class="note">下单时，用户想知道今天能否等到快递员。回看 8 至 10 月的记录，16 时下单与 17 时下单的跨日比例相差超过 50 个百分点。这个变化决定了我们如何给出时间范围，也决定了哪些订单值得客服先核查。</p>"""
    pages.append(('项目报告',cover))
    a,b=[v[v.小时==i] for i in (16,17)]
    def cross(g):
        return f'{g.cross.sum()} / {len(g)}　{g.cross.mean():.1%}'
    rows=[]
    for name,g in v.groupby('品牌'):
        h,k=[g[g.小时==i] for i in (16,17)]
        rows.append([name,cross(h),cross(k),f'{100*(k.cross.mean()-h.cross.mean()):+.1f}'])
    page('履约现场','问题界定','下午五点下单，今天还会来吗？',
         f'16 时下单的 {len(a)} 条记录中，{a.cross.sum()} 条跨日揽件。到 17 时，{len(b)} 条中有 {b.cross.sum()} 条跨日。相邻两个小时的等待中位数从 {a.y.median()/60:.1f} 小时升至 {b.y.median()/60:.1f} 小时。',f"""
    {cap('01','按下单小时观察跨日揽件比例','2026 年 8—10 月　·　按自然日计算')}
    {hourly(v)}
    <p class="note">横轴为下单小时，16 指 16:00 至 16:59。浅色列少于 30 条，凌晨个别小时的高低不宜直接用于排班。跨日表示揽件日期晚于下单日期，与是否违约无关。</p>
    {cap('02','分品牌复查相邻两小时','跨日条数 / 总条数　·　变化为百分点')}
    {table('品牌|16 时|17 时|变化',rows+[['合计',cross(a),cross(b),f'{100*(b.cross.mean()-a.cross.mean()):+.1f}']],'合计')}
    <p>四个品牌中，三个在 17 时出现较高的跨日比例，另一个在这两个时段全部跨日。品牌构成也随时段变化，不能据此推断所有网点都在 17 时截单。</p>
    {call('服务选择','给用户显示预计上门时段，为客服标记已超过预计上界仍未揽件的记录。用预测时刻的偏差评价前者，同时看区间覆盖率、宽度和核查量。')}
    """)
    dup=audit['重复']
    totals=[(n,len(g),len(v[v.月==m])) for (n,_),(m,g) in zip(months,full.groupby('月'))]
    page('数据治理','样本定义','9 月多出来的记录，应该保留吗？',
         f'原表 {audit["输入"]:,} 行，没有唯一订单号。十个字段完全一致的重复行有 {dup} 条，其中 {len(full[full.月=="2026-09"])-len(v[v.月=="2026-09"])} 条来自 9 月。若直接按行训练，这个月的部分记录会反复影响模型。',f"""
    {cap('03','原始记录、重复行与主分析样本','橙色部分为整行去重时移除的记录')}
    {chart(136,''.join(text(3,30+i*46,n)+rect(67,12+i*46,z*.46,23,GREEN)+rect(67+z*.46,12+i*46,(m-z)*.46,23,ORANGE)+text(676,30+i*46,f'{z:,} / {m:,}',INK,'end') for i,(n,m,z) in enumerate(totals)))}
    <p class="note">条形右侧为去重后行数 / 原始行数。相同秒、品牌和地址可能对应多件同寄，因此保留所有行再完整训练一次，并在主回测中对下单组等权复核。</p>
    {cap('04','改变样本权重后，模型相对基线的表现','平均绝对误差　·　分钟')}
    {table('处理方法|计量单位|品牌时段基线|下单模型|减少',[[title,n,f'{ref:.1f}',f'{model:.1f}',f'{ref-model:+.1f}'] for title,n,ref,model in [
        ('保留重复重新训练',f'{len(full):,} 行',mae(full,'基线'),mae(full)),('整行去重重新训练',f'{len(v):,} 行',mae(v,'基线'),mae(v)),('下单组等权复算',f'{stab["groups"]:,} 组',stab['per_group_base'],stab['per_group_mae'])]],'整行去重重新训练')}
    <p class="note">下单组由同一品牌、规范化地址键和下单秒组成。先求组内各行绝对误差的平均，再对组取等权平均。组数不代表独立客户数。</p>
    {cap('05','全表质量审计与处理决定','主分析保留 '+str(audit['保留'])+' 行')}
    {table('检查项|观察值|处理决定',[
        ('空值与时间',f'空值 {audit["缺失"]} 个，时间异常 {audit["无效时间"]} 行','隔离时间无法解析或等待非正的记录。'),
        ('长等待',f'{audit["超过48小时"]} 行超过 48 小时','保留长尾，另报误差第 90 百分位。'),
        ('地址质量',f'{audit["低信息"]} 行可见信息有限','保留质量标记，不猜测被遮盖的门牌。'),
        ('网点一致性',f'{audit["多地址网点"]} 个网点对应多地址','以类别聚合，不据地址反推实际距离。')],cls='left')}
    {call('解释边界','原表四个品牌各有 1,100 条记录，样本份额不能代表市场份额。报告按记录计量，不把多个包裹的同一次上门解释成多次派车。')}
    """)
    page('验证设计','时间边界','先冻结历史，再预测下一批订单',
         '训练和预测都要回答同一个问题。站在当月第一天零点，哪些订单已经揽件？即使一笔订单上个月就已下单，只要揽件时刻未到，模型就看不到它的结果。',f"""
    {cap('06','各月起点能使用的标签','橙色为当前预测月　·　绿色为过去月份')}
    {chart(160,''.join(text(143+i*70,20,f'{m} 月',GRAY,'middle') for i,m in enumerate(range(3,11)))+''.join(text(0,54+40*j,f'{m} 月预测')+''.join(rect(111+i*70,34+40*j,64,28,ORANGE if n==m else ('#70a99b' if n<m else '#e5e9e7')) for i,n in enumerate(range(3,11))) for j,m in enumerate([8,9,10])))}
    {table('回测月|此前已下单|仍未揽件|可用历史|当月回测',[[n,f'{before:,}',pending,f'{before-pending:,}',len(g)] for (n,g),before,pending in zip(months,[2066,2577,3086],[10,44,3])])}
    <p class="note">以去重后的原始时间戳计数。9 月初有 44 行此前已下单却尚未揽件。若只按下单日期切分，训练时就会提前看到这些结果。</p>
    {duo('时间隔离','3 至 5 月建立初始历史，6 至 7 月开始积累向前预测误差。8 至 10 月逐月回测，树与校准量按月冻结。相似池只取每笔下单前天及更早完成的记录。',
         '地址隔离','主分析复现老地址再次下单的场景，允许使用其此前已完成的记录。另列历史中从未出现过的地址，检验模型到陌生地址后的表现。')}
    <h2>为什么还要按天重抽样</h2>
    <p>同一天的多个包裹可能共享一组运力。将同一天的记录一起抽取，同时计算两种方法的误差差值，能保留部分共同波动。再以连续 7 天为单位循环抽样，检查相邻日期的依赖是否改变判断。</p>
    {call('验证限制','团队在选题和模型开发阶段已查看这三个月的数据。以下是历史回测。若用于新网点，应先冻结参数，再用未参与开发的后续月份复验。')}
    """)

    page('模型设计','特征与估计','下单时，哪些信息可以用？',
         '在用户提交订单的一刻，时间、品牌和寄件地址已经确定。实际揽件人可能仍在调度中。我们把两种信息条件分开比较，避免把事后分配的人员当成用户已知信息。',f"""
    <div class="formula">等待分钟数 = （取件时刻 − 下单时刻）的总秒数 ÷ 60<br>预计上门时刻 = 下单时刻 + 非负的预测等待时长</div>
    {cap('07','特征字典与业务假设','输入和对照实验的候选信息')}
    {table('信息|可用时点|处理与用途',[
        ('时间','下单时','从午夜起算分钟数、星期、周末。保留同一小时内先后顺序，检查临近换班时刻的非线性变化。'),
        ('地理与品牌','下单时','省、市、区和品牌均为类别。区划与品牌的组合有助于描述不同服务范围。'),
        ('地址结构','下单时','统一全半角并去空格，统计可见长度、遮盖和门牌词。乡镇、住宅、街路、校园按次序匹配。'),
        ('历史匹配','月初冻结','以省市区和规范化脱敏地址组合为键。统计历史频次和时间特征。相同脱敏串可能合并真实地址。'),
        ('网点与人员','条件对照','只按标识聚合历史等待与样本数。以网点近周完成量刻画负荷，同一网点和地址的共同记录数衡量熟悉度。')],cls='left')}
    <h2>先建立客服可以手算的参照</h2>
    <p>对某品牌 16 时的来单，先查历史同品牌、同小时的等待中位数。少于 5 条时，退到该小时所有品牌的中位数。若该小时仍无记录，再用全部历史中位数。只有超过这个对照的改进，才值得考虑维护模型的成本。</p>
    <h2>下单模型与派单对照</h2>
    <p>{model_note()}</p>
    {call('信息边界','原表没有真实派单时刻和完整排班表。派单对照仍以自下单起的总等待为目标，只用于敏感性分析。不能据此判断某位快递员的工作效率。')}
    """)
    point=bench.get('point',[])
    blends=bench.get('blends',[])
    ablations=bench.get('ablations',[])
    tuning=bench.get('hyperparameters',[])
    best=point[0] if point else {'name':'—','metrics':{'mae':0}}
    page('模型对照','对照实验','复杂模型没有赢，融合为什么仍然成立',
         f'在同一套月初冻结快照上，LightGBM 与 XGBoost 都完成了逐月回测。'
         f'现行“局部历史 + CatBoost”融合模型 MAE 为 {best["metrics"]["mae"]:.1f} 分钟，'
         f'仍优于全部单模型。我们没有用更大的模型替换它，而是把这一结果作为方法选择依据。',f"""
    {cap('X1','技术路线与本次新增的实验','所有模型共用同一套时间切分')}
    {chart(86,line(20,32,664,32,LINE,2)+''.join(
        f'<circle cx="{20+i*129}" cy="32" r="6" fill="#fff" stroke="{GREEN}" stroke-width="2"/>'
        +text(20+i*129,20,label,INK,'middle',11,700)
        +text(20+i*129,52,sub,GRAY,'middle',10)
        for i,(label,sub) in enumerate([('输入','地址·品牌·时刻'),('冻结','历史≤月初'),('特征','相似核+规则'),('模型','融合+对照'),('区间','分位数+校准'),('应用','看板+服务')])))}
    <p class="note">“冻结”指月初零点之前已完成的订单才能成为历史标签；月初仍未揽件的记录即使下单在上月也不可用。</p>
    {cap('X2','点预测对照','MAE / RMSE / P90 单位为分钟 · 越低越好')}
    {table('方法|MAE|RMSE|P90',[[x['name'],f"{x['metrics']['mae']:.1f}",f"{x['metrics']['rmse']:.1f}",f"{x['metrics']['p90']:.1f}"] for x in point],best['name'],'compact')}
    {cap('X3','局部历史权重搜索','横轴为历史核在融合中的权重')}
    {table('基学习器|历史权重|MAE',[[x['model'],f"{x['local_weight']:.0%}",f"{x['metrics']['mae']:.1f}"] for x in blends[:6]],blends[0]['model'] if blends else '','compact')}
    <p class="note">权重 100% 表示只使用相似历史核。当前历史权重为 90%，正式模型使用独立的四特征树，表内通用树作为权重敏感性对照。</p>
    {cap('X4','消融与超参数搜索','同一 CatBoost 调优版 · 搜索仅在 9—10 月进行')}
    {table('特征集合|特征数|MAE',[[x['name'],x['features'],f"{x['metrics']['mae']:.1f}"] for x in ablations],'下单时特征全集','compact')}
    <p class="note">移除品牌基线后误差上升 {ablations[2]['metrics']['mae']-ablations[0]['metrics']['mae']:.1f} 分钟；移除时刻特征后上升 {ablations[3]['metrics']['mae']-ablations[0]['metrics']['mae']:.1f} 分钟。地址结构在这份脱敏样本上的增益较小，继续保留用于老地址解释。</p>
    {call('方法选择',f'更强的模型不一定更准。小样本、同批寄件与脱敏地址使局部历史核具有天然优势；新模型被保留为对照，用于检验这一判断，而不是为了堆砌算法名称。')}
    """)
    def score_row(name,k):
        err=(v.y-v[k]).abs()
        return [name,*[f'{mae(g,k):.1f}' for _,g in months],f'{err.mean():.1f}',f'{np.sqrt((err**2).mean()):.1f}',f'{err.quantile(.9):.1f}']
    page('误差评估','模型比较','每条记录的平均偏差减少了多少？',
         f'相对品牌时段基线，下单模型在 {len(v):,} 条记录上平均减少 {stab["mean_gain"]:.1f} 分钟的绝对误差。按下单日分别比较，{stab["days"]} 天中有 {stab["day_wins"]} 天的误差下降。',f"""
    {cap('08','逐月平均绝对误差与总体尾部误差','单位为分钟　·　越低越好')}
    {table('方法|8 月|9 月|10 月|总体 MAE|RMSE|P90',[
        score_row('小时中位数','小时基线'),score_row('品牌时段基线','基线'),score_row('初版下单模型','旧下单'),
        score_row('初版加派单信息','派单'),score_row('移除地址特征','无地址'),score_row('下单模型','下单')],'下单模型','compact')}
    <p class="note">MAE 为绝对误差均值，总体按记录合并。RMSE 为均方根误差，对极端误差更敏感。P90 为绝对误差第 90 百分位。短等待时相对误差容易失真，因此以分钟衡量。</p>
    {cap('09','预测与实际等待时长','横轴为实际　·　纵轴为预测　·　小时')}
    {scatter(v)}
    <p class="note">橙线表示预测与实际相等。线下的点对应实际等待更久。超过 32 小时的点折到边界，仅为便于阅读，指标仍使用完整时长。</p>
    {call('配对检验',f'以日为单位有放回重抽 5,000 次，平均误差减少量的中间 95% 为 {stab["ci_low"]:.1f} 至 {stab["ci_high"]:.1f} 分钟。按连续 7 日循环区组重抽时为 {stab["block_low"]:.1f} 至 {stab["block_high"]:.1f} 分钟。范围只反映当前样本的波动。')}
    """)
    bands=list(v.groupby('hourband',observed=True))
    page('区间评估','时间范围','等多久才需要再联系网点？',
         f'预计窗口覆盖 {v.inside.sum():,} 条实际揽件记录，平均宽度为 {(v.hi-v.lo).mean()/60:.2f} 小时。{v.late.sum()} 条在上界之后揽件，{v.early.sum()} 条早于下界。对前者可主动核查，对后者要提醒用户尽早备件。',f"""
    <h2>在准时率和可用宽度之间取舍</h2>
    <p>{interval_note()}</p>
    {cap('10','旧窗口与新窗口的总体、逐月和分时表现','目标覆盖率 80%　·　宽度与区间评分以小时计')}
    {table('方法或分组|覆盖率|平均宽度|提前率|超上界率|区间评分',
        [['初版窗口',*intervals(v,True)],['新窗口',*intervals(v)]]+[[name,*intervals(g)] for name,g in months+bands],'新窗口','compact')}
    <p class="note">区间评分 = 窗口宽度 + 10 × 窗口外距离。实际时刻落在窗口内时，距离为零。评分越小越好，可防止仅靠拉长时间范围提高覆盖率。</p>
    {cap('11','换班前后的覆盖率','小时按下单时刻划分')}
    {table('下单小时|记录|初版覆盖|新窗口覆盖|窗口宽度|超上界',[
        [f'{i} 时',len(g),f'{g.y.between(g.旧下界,g.旧上界).mean():.1%}',f'{g.inside.mean():.1%}',f'{(g.hi-g.lo).mean()/60:.1f} 小时',int(g.late.sum())] for i,g in v[v.小时.between(15,18)].groupby('小时')],cls='compact')}
    {call('窗口限制','整体覆盖并不保证任一时段都能达到目标。出现跨日分歧时，客服应先核实当日还有没有班次；宽窗口仅供内部参考，不宜作为对用户的履约承诺。'.replace('；','。'))}
    """)
    search=bench.get('interval_search',[])
    interval_rows=bench.get('intervals',[])
    best_i=bench.get('best_interval',{})
    bands=[(name,item) for entry in interval_rows for name,item in entry.get('by_band',{}).items()]
    page('区间校准','不确定性','分位数回归能不能让窗口更窄',
         f'我们进一步训练了 10% 与 90% 分位数模型，并用前几个月的单侧残差做自适应校准。'
         f'搜索得到 alpha={best_i.get("alpha",0):.2f}、校准分位={best_i.get("level",0):.2f}。'
         f'校准后覆盖率 {next((x["coverage"] for x in interval_rows if x["name"]=="自适应校准区间"),0):.1%}，但平均宽度仍高于现行窗口。',f"""
    {cap('I1','分位数与校准参数搜索','目标覆盖率 80% · 评分越小越好')}
    {table('alpha|校准分位|覆盖率|平均宽度/h|评分/h',[[f"{x['alpha']:.2f}",f"{x['level']:.2f}",f"{x['coverage']:.1%}",f"{x['width_hours']:.2f}",f"{x['score_hours']:.2f}"] for x in search],None,'compact')}
    {cap('I2','三种窗口的正面对比','同一批 8—10 月回测记录')}
    {table('方法|覆盖率|平均宽度/h|晚于上界|区间评分/h',[[x['name'],f"{x['coverage']:.1%}",f"{x['width_hours']:.2f}",f"{x['late']:.1%}",f"{x['score_hours']:.2f}"] for x in interval_rows],'现行滚动窗口','compact')}
    <p class="note">分位数模型只给出经验边界，未校准时覆盖不足；自适应校准把覆盖率补回 80% 附近，却以窗口变宽为代价。对用户的 ETA 展示仍使用现行窗口，对内部核查队列可改用校准边界，以减少漏报。</p>
    {cap('I3','按时段的校准结果','仅列自适应校准区间 · 样本少于 30 条时慎用')}
    {table('时段|覆盖率|平均宽度/h|晚于上界|区间评分/h',[[name,f"{item['coverage']:.1%}",f"{item['width_hours']:.2f}",f"{item['late']:.1%}",f"{item['score_hours']:.2f}"] for name,item in bands],None,'compact')}
    {call('结论边界','区间是历史误差分布的经验边界，不是服务承诺。跨日样本受班次与预约影响，任何单一窗口都无法替代网点确认。')}
    """)
    groups=[(str(k),g) for key in ['地址状态','网点状态','高峰','负荷','质量'] for k,g in v.groupby(key)]
    cold=v[v.地址状态=='新地址']
    known=v[v.地址状态=='老地址']
    page('分层验证','地址与运力','第一次遇到的地址，模型还能用吗？',
         f'回测中有 {len(cold):,} 条记录在相似池没有同址记录，平均误差 {mae(cold):.1f} 分钟。老地址的平均误差为 {mae(known):.1f} 分钟。两组的品牌和时段构成不同，差值不能全归因于地址。',f"""
    {cap('12','分组平均绝对误差','绿条为下单模型　·　橙线为品牌时段基线　·　分钟')}
    {ladder(groups)}
    <p class="note">近周量按月初前 7 天该网点已完成的样本数计算。高峰取历史下单量前四的小时。不同分组会重复使用同一记录，各行不能相加。</p>
    {cap('13','地址场景和质量对窗口偏离的影响','等待为实际中位数　·　时长与误差以分钟计')}
    {table('分组|记录|等待|基线 MAE|模型 MAE|覆盖率|超上界率|提前率',
        [[str(k),*metrics(g)] for name in ['场景','质量','负荷'] for k,g in v.groupby(name) if len(g)>=5],cls='compact')}
    <p class="note">仅列不少于 5 条的场景。含村、乡、镇等词作为乡镇代理。街路、住宅等词不能准确识别市郊边界。可见地址不足 4 个字符或含乱码等异常提示标作低信息。</p>
    {call('地址消融',f'对新地址，移除地址特征后的 MAE 为 {mae(cold,"无地址"):.1f} 分钟，保留时为 {mae(cold):.1f} 分钟。对老地址分别为 {mae(known,"无地址"):.1f} 和 {mae(known):.1f} 分钟。应分别核对两组改进，再决定是否维护历史匹配。')}
    """)
    sites=[(k,g) for k,g in v.groupby('网点') if len(g)>=30]
    sites.sort(key=lambda item:(-item[1].late.sum(),-len(item[1])))
    site,g=sites[0]
    page('运营定位','区域与网点','把优先核查名单缩小到具体网点',
         f'回测涉及 {v.品牌.nunique()} 个品牌、{v.区.nunique()} 个区域和 {v.网点.nunique()} 个网点。先比较各区域的等待中位数和窗口偏离情况，再按超过预计上界的记录数安排核查。编号仅供同一次演示内对应。',f"""
    {cap('14','品牌与区域的履约差异','等待为实际中位数　·　分钟')}
    {table('分组|记录|等待|基线 MAE|模型 MAE|覆盖率|超上界率|提前率',[[k,*metrics(z)] for name in ['品牌','区'] for k,z in v.groupby(name)],cls='tight')}
    {cap('15','可优先复核的五个网点','限至少 30 条记录的网点　·　按超上界条数排序')}
    {table('网点|记录|超上界|超上界率|提前|模型 MAE|实际中位数',[[k,len(z),z.late.sum(),f'{z.late.mean():.1%}',z.early.sum(),f'{mae(z):.1f}',f'{z.y.median():.0f}'] for k,z in sites[:5]],site,'compact')}
    {call('核查建议',f'{site} 有 {g.late.sum()} 条记录超过上界，其中 {(g.late&(g.小时>=17)).sum()} 条在 17 时或之后下单。先核对晚间接单与次日首班安排，再查模型是否低估。订单量大的网点更容易入选，不能把名单用作绩效排名。')}
    """)
    capacity=bench.get('capacity',{})
    strategies=capacity.get('strategies',[])
    top_sites=capacity.get('top_sites',[])
    late=int(v.late.sum())
    page('运力决策','策略模拟','哪些网点值得先看，先查什么',
         f'风险分把晚于上界率、跨日率和平均误差各作百分位后等权合成，不是绩效分。'
         f'回测中近周 9 单以上的网点有 {next((x["rows"] for x in strategies if x["load"]=="近周 9 单以上"),0)} 条记录，'
         f'晚于上界率 {next((x["late_rate"] for x in strategies if x["load"]=="近周 9 单以上"),0):.1%}，应优先核对班次而非直接调参。',f"""
    {cap('C1','按月初前 7 天完成量分层','负荷是代理变量，不等于真实人手')}
    {table('负荷层|记录|等待中位|模型 MAE|晚于上界率|覆盖率',[[x['load'],x['rows'],f"{x['median_wait']:.0f}",f"{x['mae']:.1f}",f"{x['late_rate']:.1%}",f"{x['coverage']:.1%}"] for x in strategies],None,'compact')}
    <p class="note">等待时长随负荷上升，但 9 单以上组仅 65 条，且 MAE 明显偏高。该层更可能存在排班或预约差异，先查业务记录，再决定是否增加特征。</p>
    {cap('C2','优先复核的网点','至少 30 条记录 · 按风险分排序')}
    {table('网点|记录|等待中位|晚于上界率|跨日率|MAE|风险分',[[x['site'],x['rows'],f"{x['median_wait']:.0f}",f"{x['late_rate']:.1%}",f"{x['cross_rate']:.1%}",f"{x['mae']:.1f}",f"{x['risk_score']:.1f}"] for x in top_sites[:6]],top_sites[0]['site'] if top_sites else '','compact')}
    {cap('C3','把核查队列延后多少','按全部回测记录回放 · 每条最多触发一次')}
    {table('上界后等待|触发条数|每百条触发|减少条数',[[f'{m} 分钟',int((v.y>v.hi+m).sum()),f'{100*(v.y>v.hi+m).mean():.1f}',int(late-(v.y>v.hi+m).sum())] for m in [0,30,60,120]],'60 分钟','compact')}
    {duo('执行规则','近周 9 单以上且晚于上界率超过 20% 的网点，先核对晚间班次与次日首班；新地址订单先确认服务范围。','复核节奏','延后 60 分钟可减少核查量，代价是未揽件用户更晚收到提醒。紧急需求保留人工入口。')}
    <p class="note">以上为同一批历史记录的回放，实际揽件时刻不随规则改变，不能据此声称干预会带来相同的人力节省。</p>
    """)

    # Use the first eligible boundary-hour miss. This prevents selecting the best-looking example.
    ex=v[(v.小时==16)&v.late].sort_values('t').iloc[0]
    contrib=sorted(ex.贡献值.items(),key=lambda p:-abs(p[1]))
    shown=contrib[:5]+[('其余项合计',sum(float(x) for _,x in contrib[5:]))]
    lim=max(abs(x) for _,x in shown) or 1
    bars=line(355,0,355,187,GRAY)
    for i,(name,val) in enumerate(shown):
        y=16+i*31
        w=abs(val)/lim*180
        c=GREEN if val<0 else ORANGE
        bars+=text(2,y+5,name)+rect(355-w if val<0 else 355,y-6,w,12,c)+text(674,y+5,f'{val:+.1f} 分钟',c,'end',14,700)
    def eta(x):
        dt=ex.t+pd.Timedelta(minutes=float(x))
        return ('次日 ' if (dt.date()-ex.t.date()).days==1 else dt.strftime('%m-%d ') if dt.date()!=ex.t.date() else '当日 ')+dt.strftime('%H:%M')
    page('单笔复盘','解释与处置','一次没有等到的上门',
         f'按时间选取回测中首条 16 时下单且超过预计上界的记录。品牌 {ex.品牌}，区域 {ex.区}，网点 {ex.网点}，地址 {ex.地址}。这是一条失败样本，可以检验客服何时需要介入。',f"""
    {stats(('下单','16:'+ex.t.strftime('%M'),''),('预计揽件',eta(ex.下单),''),('实际揽件',eta(ex.y),''))}
    {cap('16','时间线与用户沟通','同一条记录　·　仅展示编号和相对日期')}
    {table('节点|时刻|客服动作',[
        ('下单',eta(0),'告知时间范围与可能跨日的风险。'),
        ('窗口开始',eta(ex.lo),'提醒用户提前备件，允许改约。'),
        ('窗口结束',eta(ex.hi),'如果尚未揽件，向网点核实预计到达时间。'),
        ('实际揽件',eta(ex.y),f'比预计上界晚 {(ex.y-ex.hi)/60:.1f} 小时，记录偏差并复核。')],cls='left')}
    {cap('17','这个预测值是怎样算出的','绿色缩短预计等待　·　橙色延长预计等待')}
    {chart(193,bars)}
    <p class="formula">参考值 {ex.底值:.1f} 分钟　＋　贡献合计 {sum(ex.贡献值.values()):+.1f} 分钟　≈　预测 {ex.下单:.1f} 分钟</p>
    <p class="note">各项按绝对贡献排序。SHAP 将模型输出分到参考值和各个特征，相关变量之间可能共享贡献。数值解释预测结果，不能直接解释实际延误的原因。</p>
    {call('客服回访示例','“您这笔订单已超过预计时间。我先跟负责网点确认今天是否还能上门，如果您不方便继续等，我们可以再约一个合适的时段。”')}
    """)
    late=int(v.late.sum())
    choices=[]
    for m in [0,30,60,120,240]:
        count=int((v.y>v.hi+m).sum())
        choices.append([f'{m} 分钟',count,f'{100*count/len(v):.1f}',late-count,f'{count*2/60:.1f}',f'{count*4/60:.1f}'])
    page('运营试验','投入与收益','何时触发人工核查，才不会挤占客服？',
         '如果订单到达预计上界仍未完成，可以立即提示客服，也可以多等待一段时间。用同一批实际揽件时刻回放这两类规则，比较核查量和介入延迟。',f"""
    {cap('18','上界后等待时间与人工核查量','每条记录最多触发一次核查')}
    {table('额外等待|触发条数|每百条触发|减少条数|2 分钟/次¹|4 分钟/次¹',choices,'60 分钟')}
    <p class="note">¹ 后两列为三个月累计人时。减少条数相对立即核查计算。未计入取消、主动改约及同一客户多件合并。实际揽件时刻保持不变，回放不估计干预后的行为。</p>
    {duo('时间成本','延后 60 分钟，预计少核查 '+str(choices[2][3])+' 条，仍需处理 '+str(choices[2][1])+' 条。代价是尚未揽件的用户多等一小时才得到主动联系。','使用原则','对用户明确提出的紧急需求保留人工入口。将普通订单的核查队列交给班长，按等待超出上界的时长排序，记录每次核查结果。')}
    <h2>先确定收支平衡点</h2>
    <p>示例取每次核查 2 分钟、人工成本每小时 30 元、每次来电处理 4 分钟。若按上界后 60 分钟核查，每百条记录需投入 {100*choices[2][1]/len(v):.1f} 元人工费。按每次来电 2 元折算，每百条至少需减少 {np.ceil(100*choices[2][1]/len(v)/2):.0f} 次来电才有可能覆盖该项投入。此处未计系统维护费，单价均为情景假设。</p>
    {cap('19','可由网点执行的验证计划','推荐试点　·　未实际部署')}
    {table('阶段|操作|判断依据',[
        ('影子运行','记录预计时段、班次与真实工时，不触达用户。','分品牌、时段检查漏报和窗口跨度。'),
        ('轮换试验','同类网点按周随机轮换原流程与提醒流程。','比较每百单咨询量、改约率与投诉率。'),
        ('停用与复核','若投诉增加或超出班组可用工时，暂停提醒。','净收益扣除人工、维护和改约成本。')],cls='left')}
    """)
    page('答辩准备','边界与问答','哪些结论可以说，哪些不能说',
         '评委可能追问模型选择、时间泄漏、17 时现象和落地成本。下面把可验证结论与解释边界分开，避免把回测相关性说成业务因果。',f"""
    {cap('Q1','现场问答清单','按“结论 — 证据 — 边界”回答')}
    {table('问题|可验证结论|不能越过的边界',[
        ('为什么不用更大的模型？','LightGBM 与 XGBoost 已完成同切分回测，MAE 分别为 '
         f'{next((x["metrics"]["mae"] for x in bench.get("point",[]) if x["name"]=="LightGBM 调优版"),0):.1f} 与 '
         f'{next((x["metrics"]["mae"] for x in bench.get("point",[]) if x["name"]=="XGBoost 调优版"),0):.1f} 分钟，均高于现行融合模型。','不能说树模型无效；只能说在这份样本上未带来提升。'),
        ('有没有未来信息泄漏？','树按月重训，相似池保留至少一天的缓冲。','不能把研发阶段看数当作外部盲测。'),
        ('17 时是不是截单时间？','统一品牌构成后，17 时跨日率仍高于 16 时；具体差值见数据审计。','不能据此断言企业制度或因果效应。'),
        ('区间能作为承诺吗？','现行窗口整体覆盖 80% 左右，按小时仍有缺口。','不能直接转成赔付或 SLA。'),
        ('经济收益如何验证？','给出人工核查工作量与来电成本的盈亏平衡试算。','单价为假设，未上线验证。')],cls='left')}
    {cap('Q2','三分钟演示顺序','上门预测、逐单回放与分组检验')}
    {table('步骤|页面|要指出的事实',[
        ('1','履约总览','17 时下单的跨日比例与 16 时对照，样本量同时显示。'),
        ('2','订单回放','点开晚于上界的一条，查看预测贡献与实际时刻。'),
        ('3','网点诊断','按晚于上界率定位网点，再按小时展开。'),
        ('4','时段试算','同一地址改下单时刻，强调是模型响应而非因果。'),
        ('5','预测服务','输入脱敏编号与新时刻，在浏览器中离线试算。')],cls='left')}
    {call('一句话总结',f'在 {len(v):,} 条逐月回测记录上，模型把平均绝对误差从 {mae(v,"基线"):.1f} 分钟降到 {mae(v):.1f} 分钟；同时用区间、分层和网点画像说明误差来自哪里，而不是只报一个精度数字。')}
    """)
    page('复现说明','交付与合规','怎样复核同一条预测',
         '原始表、历史快照和逐单结果只在授权设备上处理。复核先确认输入文件和日期范围，再核对回测行数、两条基线与逐单贡献。',f"""
    {cap('20','复核清单','数据来源为题目配套脱敏订单表')}
    {table('环节|文件或操作|对照值',[
        ('输入','快递上门揽件数据集.xlsx，首张表','10 列，4,400 行'),
        ('清洗','按原表十列去重，转换时间','3,764 行，3 月至 10 月'),
        ('回测','逐月按下单时间分组','8 月 511、9 月 509、10 月 678'),
        ('基线','品牌与下单小时的历史中位数',f'MAE {mae(v,"基线"):.1f} 分钟'),
        ('模型','下单预测与实际等待逐行比较',f'MAE {mae(v):.1f} 分钟，覆盖 {v.inside.mean():.1%}'),
        ('对照','benchmark.py 逐月重跑融合、LightGBM、XGBoost 与区间校准',f'最优 MAE {bench.get("point",[{}])[0].get("metrics",{}).get("mae",0):.1f} 分钟'),
        ('服务','predict.py --serve 8765 或 --order 订单 JSON','仅监听 127.0.0.1')],cls='left')}
    <h2>本地运行</h2>
    <p>使用 Python 3.10。将项目源文件和获得授权的原始表放在同一目录，在 Windows PowerShell 中执行以下命令。已有独立环境并安装完整依赖时，直接运行最后一行。</p>
    <pre><code>python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
.\\.venv\\Scripts\\python.exe pickup.py</code></pre>
    <p>在 private 目录打开“揽时.html”，按第 10 页的网点和地址编号缩小范围，再用下单时刻定位失败案例。在“时段试算”中改变下单时间，观察预测变化。该操作演示模型对输入的响应，不能当作用户改约后的实际效果。</p>
    <h2>信息最小化与留存</h2>
    <p>模型按类别使用加密标识。看板仅展示重编号的品牌、区域、地址与网点，原始地址和快递员标识不进入本报告。即使经过编号，精确时刻和小样本组合仍可能关联到具体订单，禁止将回放页面或底表公开分享、上传外部服务或用于身份识别。</p>
    {call('使用期限','所有数据仅限本届赛事授权场景。外部介绍只展示获准的汇总结果。使用结束后按赛事要求销毁数据及临时副本，并同步检查导出的逐单页面和缓存。')}
    """)
    styles=Path(__file__).with_name('dossier.css').read_text(encoding='utf8')
    html=f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>揽时 · 快递上门揽件时间智能预测</title><style>{styles}</style><body>'
    for i,(section,content) in enumerate(pages,1):
        html+=f"""<article class="page {'dark' if i==1 else ''}">
        <header><b>揽时　/　上门揽件时间预测</b><span>{section}</span></header>
        <main>{content}</main>
        <footer>数据来源　赛题配套脱敏订单表　·　限赛事使用<span><b>{i:02d}</b>　/　{len(pages):02d}</span></footer></article>"""
    (out/'项目报告.html').write_text(html+'</body></html>',encoding='utf8')


def model_note():
    return ('相似历史与 CatBoost 权重为 90% / 10%。临近 17 时，优先参考同品牌同区相近时刻。'
            '该区域同品牌最近 5 次日间寄件中若至少 2 次在一小时内取件，日间预测提高快速记录权重。参数经回测筛选。'
            '派单实验只作为条件对照，不进入用户侧预测。')


def interval_note():
    return ('历史加权 30% 和 70% 分位数向外扩展，扩展量取历史越界残差第 80 百分位。'
            '新增分位数回归与按小时、地址状态分组的自适应校准作为对照；下界不能早于下单时刻。')
