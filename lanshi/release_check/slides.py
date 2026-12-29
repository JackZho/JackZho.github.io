"""Generate a self-contained defense deck from the same aliased backtest frame."""
from __future__ import annotations

from html import escape
from pathlib import Path

import json
import numpy as np
import pandas as pd

from district import city
from quality import stability

ROOT = Path(__file__).resolve().parent


def _num(value, digits=1):
    return f'{float(value):,.{digits}f}'


def _pct(value, digits=1):
    return f'{float(value)*100:.{digits}f}%'


def _table(headers, rows, highlight=None):
    head = ''.join(f'<th>{escape(str(h))}</th>' for h in headers)
    body = ''
    for row in rows:
        cls = ' class="active"' if highlight is not None and str(row[0]) == str(highlight) else ''
        cells = ''.join(f'<td>{escape(str(c))}</td>' for c in row)
        body += f'<tr{cls}>{cells}</tr>'
    return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def render(v, bench, out=None):
    out = Path(out) if out else ROOT / '答辩演示.html'
    v = v.copy()
    v['cross'] = v.t.dt.date != v.end.dt.date
    v['inside'] = v.y.between(v.lo, v.hi)
    v['late'] = v.y > v.hi
    stab = stability(v)
    mae = lambda frame, key='下单': float((frame.y - frame[key]).abs().mean())
    gain = 1 - mae(v) / mae(v, '基线')

    a, b = [v[v.小时 == h] for h in (16, 17)]
    point = bench.get('point', [])
    best = point[0] if point else {'name': '现行融合模型', 'metrics': {'mae': mae(v), 'rmse': 0, 'p90': 0}}
    intervals = bench.get('intervals', [])
    capacity = bench.get('capacity', {})
    strategies = capacity.get('strategies', [])
    top = capacity.get('top_sites', [])
    tuning = bench.get('hyperparameters', [])
    ablations = bench.get('ablations', [])

    slides = []

    def slide(label, title, body, note=''):
        slides.append(f'''<section class="slide"><div class="eyebrow">揽时　/　{label}</div>
<h1>{title}</h1><div class="body">{body}</div>
{f'<div class="note">{note}</div>' if note else ''}</section>''')

    slide('封面', '把“等多久”变成可解释的时段',
          f'''<div class="cover"><div>{city()}</div>
<div class="metric"><b>{len(v):,}</b><span>逐月回测记录</span></div>
<div class="metric"><b>{mae(v):.1f}</b><span>平均绝对误差 / 分钟</span></div>
<div class="metric"><b>{gain:.1%}</b><span>相对品牌时段基线改善</span></div></div>''',
          '赛题　基于收寄地址与网点数据的快递上门揽件时间智能预测')

    slide('问题界定', '下午五点，是今天还是明天？',
          f'''<div class="hero"><div><b>{_pct(b.cross.mean())}</b><span>17 时下单跨日揽件</span></div>
<div><b>{_pct(a.cross.mean())}</b><span>16 时下单跨日揽件</span></div>
<div><b>{len(a)} / {len(b)}</b><span>两个时段回测条数</span></div></div>
{_table(['下单小时','样本','跨日占比','等待中位数/小时'],[
 ['16 时',len(a),_pct(a.cross.mean()),_num(a.y.median()/60)],
 ['17 时',len(b),_pct(b.cross.mean()),_num(b.y.median()/60)]],'17 时')}
<p class="read">变化在相邻两个小时之间出现，决定了用户告知与客服核查都要显示时间范围，而不是一个孤立时刻。</p>''',
          '跨日按自然日计算。品牌构成也随时段变化，不能据此断言 17 时是统一截单时间。')

    slide('数据治理', '先决定哪些记录能进入训练',
          f'''<div class="hero"><div><b>4,400</b><span>原始记录</span></div>
<div><b>636</b><span>十列完全重复</span></div>
<div><b>3,764</b><span>主分析样本</span></div></div>
{_table(['处理','观察','决定'],[
 ['重复','2026-09 占 564 / 636','主样本去重；保留全部行再训练一次作敏感性复算'],
 ['时间','9 月初仍有 44 行已下单未揽件','按揽件完成时刻冻结历史，不按下单日切分'],
 ['地址','103 行可见信息有限','保留质量标记，不猜测脱敏门牌'],
 ['标识','11 个网点对应多地址','仅作类别聚合，不反推身份或位置']])}''',
          '没有订单主键，同秒、同品牌、同地址的多行可能对应同批寄件；报告按下单组等权复核。')

    slide('验证设计', '每月回到月初，只看已经发生的结果',
          f'''<div class="route"><span>3—5 月</span><i></i><span>6—7 月</span><i></i><span>8—10 月</span></div>
<p class="read">月初未完成的历史订单不进入标签。网点按月初定义，地址按截至前天已完成的历史判断。</p>
{_table(['复核口径','结果','含义'],[
 ['按行',f'{stab["rows"]:,} 行',f'平均少错 {stab["mean_gain"]:.1f} 分钟'],
 ['按下单组',f'{stab["groups"]:,} 组',f'少错 {stab["per_group_base"]-stab["per_group_mae"]:.1f} 分钟'],
 ['按日重抽',f'{stab["days"]} 天',f'95% 区间 {stab["ci_low"]:.1f}—{stab["ci_high"]:.1f} 分钟'],
 ['按 7 日区组','循环重抽',f'95% 区间 {stab["block_low"]:.1f}—{stab["block_high"]:.1f} 分钟']])}''',
          '研发阶段已查看这三个月数据，属于历史回测，不是外部盲测。')

    slide('方法', '以相似订单为主，回归树修正估计',
          f'''<div class="formula">等待分钟 = 取件时刻 − 下单时刻　｜　预计上门 = 下单时刻 + 非负预测等待</div>
{_table(['环节','做法','为什么'],[
 ['相似历史核','同批只计首件，近时近址加权，跨 17 时降权','同址同品牌的历史等待最直接'],
 ['树模型','CatBoost 绝对误差损失，只用下单时可见特征','补足冷启动与非线性组合'],
 ['融合','90% 历史核 + 10% 树模型','17 时附近优先参考同品牌同区历史'],
 ['区间','滚动误差第 80 百分位 + 分位数校准对照','给出可核查的时间范围']])}''',
          '派单信息只作为条件对照，用户侧预测不使用快递员与网点事后分配。')

    slide('模型对照', '同一批订单，哪种方法平均偏差更小？',
          f'''{_table(['方法','MAE','RMSE','P90'],[
 [x['name'],_num(x['metrics']['mae']),_num(x['metrics']['rmse']),_num(x['metrics']['p90'])] for x in point[:8]],best['name'])}
<p class="read">LightGBM 与 XGBoost 在同一套冻结快照上逐月回测。现行融合模型仍最优，因此保留它作为最终方案。</p>''',
          '三项误差均以分钟计。P90 表示约九成记录的绝对误差未超过该值。')

    slide('消融与调参', '移除时间与地址特征，误差如何变化？',
          f'''<div class="two">{_table(['特征集合','MAE'],[
 [x['name'],_num(x['metrics']['mae'])] for x in ablations])}
{_table(['模型','最优 MAE','关键参数'],[
 [x['library'],_num(x['mae']),str(x['params'])[:38]+'…'] for x in tuning[:4]])}</div>
<p class="read">移除品牌基线误差上升 {ablations[2]['metrics']['mae']-ablations[0]['metrics']['mae']:.1f} 分钟；移除时刻特征上升 {ablations[3]['metrics']['mae']-ablations[0]['metrics']['mae']:.1f} 分钟。</p>''',
          '消融试验针对树模型。融合预测中的地址还通过历史检索权重发挥作用。')

    slide('预测区间', '覆盖率与宽度必须一起看',
          f'''{_table(['方法','覆盖率','平均宽度/h','晚于上界','区间评分/h'],[
 [x['name'],_pct(x['coverage']),_num(x['width_hours'],2),_pct(x['late']),_num(x['score_hours'],2)] for x in intervals],'现行滚动窗口')}
<p class="read">分位数回归经自适应校准后覆盖率接近 80%，但窗口更宽。对用户的 ETA 仍用现行窗口；对内部核查队列可用校准边界降低漏报。</p>''',
          '区间是历史误差的经验边界，不是服务承诺；按小时拆分后仍有覆盖缺口。')

    trial=json.loads((ROOT/'private'/'robustness.json').read_text(encoding='utf8'))
    transfer=json.loads((ROOT/'private'/'transfer.json').read_text(encoding='utf8'))
    slide('窗口取舍', '晚到少了 41 笔，提前多了 64 笔',
          f'''{_table(['告知方式','早于下界','晚于上界','落入窗口','平均宽度 / 小时'],[
          [name,round(r['n']*(1-r['hit']-r['late'])),round(r['n']*r['late']),_pct(r['hit']),_num(r['width'],2)] for name,r in trial['laterWindows'].items()])}
<p class="read">分侧校准分别估计上下界偏差，平均窗口增加约 13 分钟。需要提前到场的客户可能错过更早到达的揽件员，故默认保留整体覆盖率较高的统一校准。</p>''',
          '两种方案复用同一批点预测。上门预测页面可切换告知窗口。')
    slide('泛化检验', '完全移除品牌历史后，误差超过小时基线',
          f'''{_table(['留出维度','回测条数','小时基线 / 分','融合 MAE / 分','窗口覆盖率'],[
          [r['dim'],r['n'],_num(r['base']),_num(r['mae']),_pct(r['coverage'])] for r in transfer if r['code']=='合计'])}
<p class="read">逐个留出品牌、区域或网点，排除其全部历史后重新训练、校准并检索。新品牌应先积累本地履约记录，单独验证窗口覆盖。</p>''',
          '各维度独立汇总，每条订单在同一维度只计一次。')
    holdout=ROOT/'private'/'address_holdout.json'
    if holdout.is_file():
        strict=json.loads(holdout.read_text(encoding='utf8'))
        slide('地址价值', '重复寄件较多的地址贡献了更多误差改善',
              f'''{_table(['原分组','记录','常规 MAE','移除同址历史','差值 / 分钟'],[
              [k,r['rows'],_num(r['standard'],2),_num(r['excluded'],2),_num(r['delta'],2)]
              for k,r in [('全部',strict['total']),*strict['by_status'].items()]])}
<p class="read">对 {strict['total']['addresses']} 个地址逐一重新训练。按订单平均，移除同址历史后误差增加 {strict['total']['delta']:.2f} 分钟。按地址等权，增加 {strict['equal_key_delta']:.2f} 分钟。</p>''',
              '每个地址的所有订单均从对应轮次的训练、校准和相似检索中排除。')
    slide('分层诊断', '近周完成量与晚到比例没有单调关系',
          f'''{_table(['负荷层','记录','等待中位','MAE','晚于上界','覆盖率'],[
 [x['load'],x['rows'],_num(x['median_wait'],0),_num(x['mae']),_pct(x['late_rate']),_pct(x['coverage'])] for x in strategies])}
<p class="read">近周 9 单以上组晚于上界率 {_pct(strategies[-1]['late_rate'])}，共 {strategies[-1]['rows']} 条。先核对排班和预约记录，再考虑增加特征。</p>''',
          '负荷是月初前 7 天完成量的代理变量，不等于真实人手或排班。')

    slide('运营落地', '把核查名单缩到可执行的网点',
          f'''{_table(['网点','记录','等待中位','晚于上界','跨日率','风险分'],[
 [x['site'],x['rows'],_num(x['median_wait'],0),_pct(x['late_rate']),_pct(x['cross_rate']),_num(x['risk_score'])] for x in top[:5]],top[0]['site'] if top else '')}
{_table(['上界后等待','触发条数','减少条数'],[
 [f'{m} 分钟',int((v.y>v.hi+m).sum()),int(v.late.sum()-(v.y>v.hi+m).sum())] for m in [0,30,60,120]],'60 分钟')}''',
          '风险分由晚于上界率、跨日率与误差百分位等权合成，不是绩效排名。回放不估计干预效果。')

    slide('离线演示', '打开揽时.html，现场试算一笔寄件',
          f'''{_table(['操作','现场演示','关注结果'],[
 ['上门预测','输入 A023 或选择仅按区域','同址记录、历史权重、预计时段'],
 ['按问题试算','下午四点和五点下单分别什么时候上门？','时间轴和跨日提示'],
 ['切换告知窗口','统一校准与分侧校准','点预测保持不变，窗口边界改变'],
 ['网点诊断','选择傍晚和晚于上界，点异常笔数','订单详情与历史参照'],
 ['模型验证','查看迁移实验与校准对照','对新市场的适用范围']])}
<p class="read">推理在浏览器内完成，现场无需安装 Python。完整复算需授权工作簿。</p>''',
          '问答使用本地规则解析。请只使用脱敏编号。')

    slide('边界与问答', '哪些结论需要进一步验证？',
          f'''{_table(['追问','回答要点'],[
 ['模型是否泄漏？','树按月冻结，相似池仅用前天及更早完成的记录'],
 ['17 时是否截单？','结构差异仍存在，但不能反推企业制度或因果效应'],
 ['收益是否验证？','给出人工核查与来电成本试算，单价为假设，未上线'],
 ['数据是否合规？','加密标识仅作类别；结果只展示编号与汇总，不解密不识别个人']])}
<div class="closing">在 {len(v):,} 条逐月回测记录上，误差从 {mae(v,"基线"):.1f} 降至 {mae(v):.1f} 分钟；区间、分层与网点画像说明误差来自哪里。</div>''',
          '使用结束后按赛事要求清理原始数据、模型文件、逐单回放与缓存。')

    css = '''
:root{--ink:#112e41;--teal:#087d70;--orange:#d07b36;--paper:#f4f7f6;--line:#d8e2e0;--muted:#607686}
*{box-sizing:border-box}body{margin:0;background:#dce5e3;color:var(--ink);font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif}
.slide{position:relative;width:min(1180px,94vw);aspect-ratio:16/9;margin:26px auto;padding:52px 64px;background:var(--paper);box-shadow:0 18px 50px #1b3a4230;overflow:hidden}
.slide:first-child{background:var(--ink);color:#fff}
.eyebrow{font-size:12px;letter-spacing:.28em;color:var(--teal);font-weight:700}.slide:first-child .eyebrow{color:#e2a45f}
h1{font-size:34px;line-height:1.2;margin:12px 0 26px;font-weight:600;letter-spacing:-.02em}
.body{font-size:14px;line-height:1.6}.note{position:absolute;bottom:26px;left:64px;right:64px;border-top:1px solid var(--line);padding-top:12px;font-size:11px;color:var(--muted)}
.slide:first-child .note{border-color:#ffffff33;color:#b9cbd0}
.cover{display:flex;align-items:flex-end;gap:46px;min-height:320px}.cover>div:first-child{font-size:13px;color:#a8c0c6;margin-right:auto}
.metric{display:flex;flex-direction:column;gap:8px;border-left:1px solid #ffffff33;padding-left:20px}.metric b{font-size:34px;color:#e2a45f;font-weight:600}.metric span{font-size:12px;color:#b9cbd0}
.hero{display:flex;gap:18px;margin-bottom:22px}.hero>div{flex:1;background:#fff;border:1px solid var(--line);padding:18px 20px}.hero b{display:block;font-size:30px;color:var(--teal);font-weight:600}.hero span{font-size:12px;color:var(--muted)}
table{border-collapse:collapse;width:100%;background:#fff;font-size:12px}th,td{padding:9px 12px;text-align:left;border-bottom:1px solid var(--line)}th{color:var(--muted);font-weight:600;background:#eaf0ee}tr.active td{background:#e7f3ef;color:#075e55;font-weight:600}
.read{margin:18px 0 0;padding-left:14px;border-left:3px solid var(--orange);font-size:13px}
.route{display:flex;align-items:center;gap:10px;margin:10px 0 20px}.route span{padding:8px 18px;background:#fff;border:1px solid var(--line);font-size:12px}.route i{flex:1;height:1px;background:var(--line)}
.formula,.code{padding:16px 20px;background:#12313d;color:#d8ece8;font-family:Consolas,monospace;font-size:13px;margin-bottom:18px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}.closing{margin-top:18px;font-size:15px;font-weight:600;color:var(--teal)}
#counter{position:fixed;right:18px;bottom:14px;background:#112e41e8;color:#fff;padding:6px 12px;border-radius:20px;font-size:12px;z-index:9}
#counter button{cursor:pointer;border:0;color:white;background:transparent;font-size:17px;padding:3px 10px}
@media(max-width:1100px){.slide{aspect-ratio:auto;padding:32px;min-height:80vh;overflow:auto}.note{position:static;margin-top:24px}.body{overflow:auto}.cover,.hero,.two{display:block}h1{font-size:26px}}
@media print{.slide{display:block!important;page-break-after:always;box-shadow:none;margin:0;width:100%;aspect-ratio:auto;height:100vh}#counter{display:none}}
'''
    html = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>揽时 · 答辩演示</title>
<style>{css}</style><body>{''.join(slides)}<div id="counter"><button id="prev" aria-label="上一页">←</button><span></span><button id="next" aria-label="下一页">→</button></div>
<script>
const s=[...document.querySelectorAll('.slide')];let i=0;
function show(){{s.forEach((x,j)=>x.style.display=j===i?'block':'none');document.querySelector('#counter span').textContent=(i+1)+' / '+s.length;window.scrollTo(0,0)}}
document.addEventListener('keydown',e=>{{if(['ArrowRight','PageDown',' '].includes(e.key)){{i=Math.min(s.length-1,i+1);show()}}if(['ArrowLeft','PageUp'].includes(e.key)){{i=Math.max(0,i-1);show()}}}});
document.getElementById('prev').onclick=()=>{{i=Math.max(0,i-1);show()}};
document.getElementById('next').onclick=()=>{{i=Math.min(s.length-1,i+1);show()}};
const initial=Number(location.hash.slice(1));if(initial>=1&&initial<=s.length)i=initial-1;
show();
</script></body></html>'''
    out.write_text(html, encoding='utf-8')
    return out


if __name__ == '__main__':
    import json
    from report import number
    from pickup import read, evaluate
    from pathlib import Path
    data, _ = read()
    frame = evaluate(data)
    aliases = {src: {val: f'{prefix}{idx:03}' for idx, val in enumerate(frame[src].unique(), 1)}
               for src, _, prefix in [('site', '网点', 'S'), ('key', '地址', 'A'),
                                      ('品牌', '品牌', 'B'), ('区', '区', 'R')]}
    aliased = number(frame, aliases)
    bench = json.loads((ROOT / 'private' / 'model_benchmark.json').read_text(encoding='utf-8'))
    print(render(aliased, bench))

