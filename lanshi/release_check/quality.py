"""Competition-only checks. All exported evidence is aggregate and identifier-free.

Run this script from the project environment to regenerate private/数据审计.md.
The frame accepted by stability() must contain already computed, out-of-time
predictions. Neither the predictions nor the source row keys are written out.
"""
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
GROUP = ['品牌', 'key', 't']
TRIALS = 5000
SEED = 19


def _day_interval(daily, block, rng):
    """Paired moving-block bootstrap on calendar days, including empty days.

    Weight sampled days by their actual record count to estimate the difference
    between the two record-level MAEs. Wrap blocks around the observed sequence
    so the endpoints have equal probability of being included.
    """
    n = len(daily)
    starts = rng.integers(n, size=(TRIALS, (n + block - 1) // block))
    days = (starts[:, :, None] + np.arange(block)) % n
    days = days.reshape(TRIALS, -1)[:, :n]
    numer = daily['sum'].to_numpy()[days].sum(axis=1)
    denom = daily['size'].to_numpy()[days].sum(axis=1)
    return np.quantile(numer[denom > 0] / denom[denom > 0], [0.025, 0.975]).tolist()


def stability(v):
    """Summarize paired errors without assuming that records are independent."""
    if v.empty or v[GROUP].isna().any().any():
        raise ValueError('缺少时间、品牌、地址键或回测样本')
    if not np.isfinite(v[['y', '下单', '基线']].to_numpy()).all():
        raise ValueError('等待时长或模型输出含空值或无穷大')
    frame = v[GROUP].copy()
    frame['base'] = (v.y - v.基线).abs()
    frame['model'] = (v.y - v.下单).abs()
    frame['gain'] = frame.base - frame.model
    groups = frame.groupby(GROUP, observed=True)[['base', 'model']].mean()
    daily = frame.groupby(pd.Grouper(key='t', freq='D')).gain.agg(['size', 'sum'])
    rng = np.random.default_rng(SEED)
    lo, hi = _day_interval(daily, 1, rng)
    wlo, whi = _day_interval(daily, 7, rng)
    return {
        'rows': len(frame),
        'groups': len(groups),
        'days': int((daily['size'] > 0).sum()),
        'day_wins': int((daily['sum'] > 0).sum()),
        'per_group_mae': float(groups.model.mean()),
        'per_group_base': float(groups.base.mean()),
        'mean_gain': float(frame.gain.mean()),
        'ci_low': lo, 'ci_high': hi,
        'block_low': wlo, 'block_high': whi,
    }

def split_counts(d):
    """Count records and recheck monthly cutoffs independently of model fitting."""
    ledger = []
    for month, batch in d.groupby('月'):
        cutoff = pd.Timestamp(month + '-01')
        history = d.loc[d.end < cutoff]
        pending = d.loc[(d.t < cutoff) & (d.end >= cutoff)]
        if not ((history.t < cutoff).all() and (batch.t >= cutoff).all()):
            raise ValueError('下单时点与月初切分不一致')
        fresh_site = batch.loc[~batch.site.isin(history.site)]
        new = batch.loc[~batch.key.isin(history.key)]
        ledger.append({
            '月份': month,
            '前月已完成': len(history),
            '月初未完成': len(pending),
            '当月': len(batch),
            '下单组': batch.groupby(GROUP).ngroups,
            '新地址行': len(new),
            '新地址数': new.key.nunique(),
            '新网点行': len(fresh_site),
            '新网点数': fresh_site.site.nunique(),
        })
    return pd.DataFrame(ledger).set_index('月份')


def standardized_crossing(v, strata=('品牌',)):
    """Keep the pooled 16–17 h case mix fixed, restricting to shared strata."""
    selected = v.loc[v.小时.isin((16, 17))].copy()
    selected['overnight'] = selected.end.dt.normalize() != selected.t.dt.normalize()
    keys = list(strata)
    agg = (selected.groupby([*keys, '小时'], observed=True).overnight
           .agg(['size', 'mean']).reset_index())
    if keys:
        size = agg.pivot(index=keys, columns='小时', values='size')
        mean = agg.pivot(index=keys, columns='小时', values='mean')
    else:
        size = agg.set_index('小时')[['size']].T.rename(index={'size': 'mean'})
        mean = agg.set_index('小时')[['mean']].T
    if not {16, 17}.issubset(mean.columns) or not {16, 17}.issubset(size.columns):
        raise ValueError('两时段没有共同分层，不能计算标准化跨日率')
    both = mean[[16, 17]].dropna()
    weights = size.loc[both.index, [16, 17]].sum(axis=1)
    if both.empty or weights.sum() == 0:
        raise ValueError('两时段没有共同分层，不能计算标准化跨日率')
    rate = both.mul(weights, axis=0).sum() / weights.sum()
    return int(weights.sum()), float(rate[16]), float(rate[17])


def _table(headers, rows):
    def row(items):
        return '| ' + ' | '.join(map(str, items)) + ' |'
    return '\n'.join([row(headers), row(['---'] * len(headers)), *map(row, rows)])


def _memo(d, raw, v):
    """Only publish summaries. Never print a category value taken from input."""
    monthly = split_counts(d)
    s = stability(v)
    groups = d.groupby(GROUP)
    spread = (groups.end.max() - groups.end.min()).dt.total_seconds()
    unique_cols = ['品牌', '省', '市', '区', 'addr', 'site', 'rider', 't', 'end']
    office_groups = d.groupby(unique_cols).office.nunique()
    normalized = d.duplicated(unique_cols + ['office']).sum()
    raw_month = raw.groupby('月').size()
    repeats = raw_month - monthly.当月
    n_dup = len(raw) - len(d)
    repeated_month = repeats.idxmax()
    n_total = len(d)
    n_site = d.site.nunique()
    address_patterns = ['村|乡|镇', '小区|公寓|苑', '路|街|巷', '学校|大学']
    masked = d.addr.str.replace('*', '', regex=False)
    hints = pd.concat([masked.str.contains(p) for p in address_patterns], axis=1)
    collision = (hints.sum(axis=1) > 1).sum()
    strata = [(g, int((d.场景 == g).sum())) for g in ['乡镇','住宅','街路','校园','其他']]
    cross = v.t.dt.normalize() != v.end.dt.normalize()
    prev = d[d.t < v.t.min().to_period('M').start_time]
    earlier = prev.t.dt.normalize() != prev.end.dt.normalize()
    period = v.t.dt.to_period('M')
    comparisons = []
    for groups_to_fix, name in [
            ((), '原始构成'), (('品牌',), '品牌'), (('品牌','区'), '品牌和区')]:
        n, a, b = standardized_crossing(v, groups_to_fix)
        comparisons.append([name, n, f'{a:.1%}', f'{b:.1%}', f'{(b-a)*100:+.1f}'])
    windows = []
    for hour in range(14, 20):
        past = earlier[prev.小时 == hour]
        mask = v.小时 == hour
        e = v[mask]
        # A lower and an upper miss have different operational consequences.
        if not len(e) or not len(past):
            continue
        windows.append([
            f'{hour}时', f'{past.mean():.1%}', len(e), f'{cross[mask].mean():.1%}',
            f'{(e.y - e.下单).abs().mean():.1f}', f'{e.y.between(e.lo, e.hi).mean():.1%}',
            f'{(e.hi - e.lo).mean():.1f}', int((e.y < e.lo).sum()), int((e.y > e.hi).sum())
        ])
    periods = [(str(m), len(g), f'{g.y.median():.1f}', f'{(g.y>1440).mean():.1%}',
                f'{(g.y - g.基线).abs().mean():.1f}', f'{(g.y - g.下单).abs().mean():.1f}')
               for m,g in v.groupby(period)]
    # Do not infer a real individual from an address or a staff code.
    identities = [
        ('寄件地址带星号', int(d.addr.str.contains(r'\*').sum()), n_total),
        ('网点地址带星号', int(d.office.str.contains(r'\*').sum()), n_total),
        ('地址包含多种场景词', collision, n_total),
        ('网点标识对应多个区', int((d.groupby('site').区.nunique() > 1).sum()), n_site),
        ('网点标识对应多个品牌', int((d.groupby('site').品牌.nunique() > 1).sum()), n_site),
        ('网点标识对应多个地址', int((d.groupby('site').office.nunique() > 1).sum()), n_site),
        ('人员标识跨品牌出现', int((d.groupby('rider').品牌.nunique() > 1).sum()), d.rider.nunique()),
        ('人员标识跨网点出现', int((d.groupby('rider').site.nunique() > 1).sum()), d.rider.nunique()),
        ('同一寄件地址键跨品牌出现', int((d.groupby('key').品牌.nunique() > 1).sum()), d.key.nunique()),
        ('只在一个下单时刻出现的地址键', int((d.groupby('key').t.nunique()==1).sum()), d.key.nunique()),
    ]
    return f"""# 揽时　｜　数据复核记录

**研究范围**　主样本从 {d.t.min():%Y年%m月%d日} 至 {d.t.max():%Y年%m月%d日} 下单，按下单月份回测 {period.min()} 至 {period.max()}。来源为随题提供的十列脱敏明细。以下计数描述这份文件中的记录，无法推断全网业务量或品牌份额。

## 01　为什么同一份数据有多个样本量

| 口径 | 数量 | 使用方式 |
|---|---:|---|
| 源表有效时间记录 | {len(raw):,} | 四个品牌各有 {raw.groupby('品牌').size().min():,} 行，保留全部行进行敏感性复算 |
| 十列完全相同只保留一行 | {n_total:,} | 主样本。规范化后新增完全重复 {normalized} 行 |
| 除网点地址外其余九列相同只保留一行 | {len(office_groups):,} | 诊断口径。发现 {(office_groups>1).sum()} 组网点地址存在不同写法或取值 |
| 品牌、规范化地址键和下单秒均相同归为一组 | {groups.ngroups:,} | 估计集中下单对总体误差的影响，不用于删除记录 |

全表有 {(groups.size()>1).sum()} 个下单组包含多行。其中 {(spread>0).sum()} 组的取件时间不完全相同，{(spread>3600).sum()} 组相差超过一小时。没有订单主键，无法区分批次寄件、多包裹或关联表展开。合并这些组取首条会丢失部分真实等待差异。

{_table(['下单月','保留重复','主样本','完全重复','占原月比例'], [(m,raw_month[m],row.当月,repeats[m],f'{repeats[m]/raw_month[m]:.1%}') for m,row in monthly.iterrows()])}

{repeated_month} 集中了 {repeats.max()}/{n_dup} 条完全重复。按原始行数训练时，这个月的相对权重随之增大。上线前应核对源业务唯一键及网点地址表的生效时间，避免关联放大。

## 02　字段与地址的解释边界

{_table(['核查项','命中数','分母'], identities)}

地址键包含省、市、区和规范化的脱敏地址。可见文本长度为 {d.可见长度.min()} 至 {d.可见长度.max()} 字符，遮盖数有 {d.遮盖数.nunique()} 种取值。场景标签的分布为{'、'.join(f'{g} {n} 行' for g,n in strata)}。同一行可能同时出现村、路和小区等词，标签只描述文本线索。即使地址键完全一致，也可能是脱敏造成的多址合并。

跨品牌出现的人员标识可能来自共享配送或编码复用。仅统计类别关系，不将其作为个人身份依据。网点、快递员及其历史只能在对应信息可用的阶段使用。

## 03　每月能看见多少历史

{_table(['下单月','月初前已取件','月初前已下单未取件','当月行','下单组','新地址行','新地址键','新网点行','新网点标识'], [[m,*row] for m,row in monthly.iterrows()])}

历史标签严格取自月初零点之前已完成的记录。月初仍未取件的订单在该轮不可用。新地址和新网点依此定义，月内首次出现后的记录也保持月初状态。各月新地址数和新网点数分别去重，不能跨月简单相加作为独立对象总数。

核对时间差后有 {(d.y<5).sum()} 行不足五分钟，{(d.y>1440).sum()} 行超过一天，{(d.y>2880).sum()} 行超过两天。极端值保留在误差评价中。按自然日跨日与等待超过 24 小时是两种口径。

## 04　傍晚的跨日分界

{_table(['下单小时','3—7月跨日','回测行','回测跨日','MAE 分钟','覆盖率','区间宽度 分钟','早于下界','晚于上界'], windows)}

每个小时覆盖该整点到下一整点前。早期列按下单月事后统计，未传入模型。跨日表示实际取件日期晚于下单日期。时段差异可能受区域、品牌、排班和订单结构影响，不能由这些记录反推出企业截单制度。区间覆盖不足时，可优先核查该时段的承诺窗口。

### 如果两个小时接到相同比例的各品牌订单

{_table(['统一的分组构成','两时段纳入行数','16时跨日','17时跨日','相差百分点'], comparisons)}

以品牌为例，先求各品牌在两个时段的分时跨日比例，再用该品牌两个时段合计记录数占比作为两个时段的共同权重。加入区维度时，只保留两个时段都有记录的品牌与区组合并重新计算权重。固定品牌构成后跨日率差距收窄，但仍存在。组内记录有限，第三行还缩小了样本范围。这些结果用于比较结构差异，不能当作改动下单时间的因果效应。

## 05　误差改善是否由重复和集中下单驱动

{_table(['回测月','行数','等待中位数 分钟','超过24小时','基线 MAE','下单 MAE'], periods)}

- **按行**　{s['rows']:,} 行，相对品牌与小时基线，每行平均少错 {s['mean_gain']:.2f} 分钟。
- **按下单组等权**　对每组内各行绝对误差先取均值，再对 {s['groups']:,} 组等权。基线 {s['per_group_base']:.2f} 分钟，下单模型 {s['per_group_mae']:.2f} 分钟，差值 {s['per_group_base']-s['per_group_mae']:.2f} 分钟。
- **按下单日配对**　有记录的 {s['days']} 天中，{s['day_wins']} 天的日均绝对误差更小。整日重抽样的改善量中央 95% 范围为 [{s['ci_low']:.2f}, {s['ci_high']:.2f}] 分钟。
- **按连续七天配对**　按周长循环区组重抽样的改善量中央 95% 范围为 [{s['block_low']:.2f}, {s['block_high']:.2f}] 分钟。

每轮对同一批下单日的两种预测作配对比较，按抽中的总行数计算 MAE 之差。七日版本随机选择连续七天的起点，越过末日时从首日衔接，拼满日历天数后截断。两种方法各重复 {TRIALS:,} 次，取经验分布第 2.5 和第 97.5 百分位，固定随机种子 {SEED}。实验只考察这组既有预测对样本构成的敏感性，未在每轮重新训练，无法反映模型筛选偏差或未来业务变化。

## 06　复核与保管

在项目目录执行 `.\\.venv\\Scripts\\python.exe quality.py` 复算，再运行 `.\\.venv\\Scripts\\python.exe -m unittest test_quality -v` 核验切分、时间边界、特征隔离与配对统计。审计文件只输出汇总计数。原始明细、逐单回放、模型和中间产物应留在受控本机。未经授权不得对外分享，按比赛要求清理。
"""


def write_audit(v=None, out=None):
    """Build the memo from the same predictions as the dashboard if supplied."""
    from pickup import evaluate, read
    d, _ = read()
    raw, _ = read(False)
    if v is None:
        v = evaluate(d)
    # Restore grouping columns from the local source. Dashboard exports may
    # already contain aliases, which need not be stable between export runs.
    lookup = d.loc[d['月'].isin(v['月'].unique())].sort_values('t', kind='stable')
    if (len(lookup) != len(v) or not np.allclose(lookup.y, v.y)
            or not np.array_equal(lookup.t.to_numpy(), v.t.to_numpy())):
        raise ValueError('回测结果与源表时间或等待时长不一致，无法复核')
    result = v.copy()
    for col in ['品牌', 'key']:
        result[col] = lookup[col].to_numpy()
    directory = ROOT / 'private' if out is None else Path(out)
    directory.mkdir(exist_ok=True, parents=True)
    path = directory / '数据审计.md'
    path.write_text(_memo(d, raw, result), encoding='utf-8')
    return path


if __name__ == '__main__':
    print(write_audit())


