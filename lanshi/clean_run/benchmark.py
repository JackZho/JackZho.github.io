"""Controlled backtests for model comparison, ablations and interval calibration.

Every experiment below uses the same month-start frozen snapshots produced by
pickup.backtest_frame(). Only aggregate metrics and aliased site summaries are
written to private/; no raw address, identifier or fulfillment label is exported.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool
from lightgbm import LGBMRegressor

try:
    from xgboost import XGBRegressor
except ImportError:  # pragma: no cover - xgboost is optional during setup
    XGBRegressor = None

from pickup import CATEGORIES

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'private'
TARGET_MONTHS = ['2026-08', '2026-09', '2026-10']
INTERVAL_MONTHS = ['2026-06', '2026-07', *TARGET_MONTHS]

BASE_NUM = ['分钟', '星期', '周末', '可见长度', '遮盖数', '门牌提示',
            '品牌中位', '品牌样本', '地址中位', '地址样本', '基线']
FULL = CATEGORIES + BASE_NUM
DISPATCH = FULL + ['网点中位', '网点样本', '快递员中位', '快递员样本', '网点近周量', '网址历史']
NO_ADDRESS = [c for c in FULL if c not in
              {'地址中位', '地址样本', '可见长度', '遮盖数', '门牌提示', '场景'}]
NO_BRAND = [c for c in FULL if c not in {'品牌中位', '品牌样本', '基线'}]
NO_CLOCK = [c for c in FULL if c not in {'分钟', '星期', '周末'}]

CAT_PARAMS = dict(iterations=220, depth=5, learning_rate=.055, loss_function='MAE',
                  random_seed=19, verbose=False, allow_writing_files=False,
                  thread_count=4, one_hot_max_size=48)
LGB_PARAMS = dict(n_estimators=280, learning_rate=.04, num_leaves=15,
                  min_child_samples=25, objective='regression_l1',
                  subsample=.85, subsample_freq=1, colsample_bytree=.85,
                  reg_lambda=2, random_state=19, n_jobs=4, verbosity=-1)
XGB_PARAMS = dict(n_estimators=400, learning_rate=.05, max_depth=4,
                  min_child_weight=1, subsample=.9, colsample_bytree=.9,
                  reg_lambda=1, objective='reg:squarederror',
                  random_state=19, n_jobs=4, tree_method='hist')

MODEL_SPECS = [
    dict(name='CatBoost 基础版', library='catboost', params=CAT_PARAMS, cols=FULL),
    dict(name='CatBoost 调优版', library='catboost',
         params=dict(CAT_PARAMS, iterations=420, depth=6, learning_rate=.035,
                     l2_leaf_reg=6), cols=FULL),
    dict(name='LightGBM 基础版', library='lightgbm', params=LGB_PARAMS, cols=FULL),
    dict(name='LightGBM 调优版', library='lightgbm',
         params=dict(LGB_PARAMS, n_estimators=420, learning_rate=.03,
                     num_leaves=25, min_child_samples=35), cols=FULL),
]
if XGBRegressor is not None:
    MODEL_SPECS += [
        dict(name='XGBoost 基础版', library='xgboost', params=XGB_PARAMS, cols=FULL),
        dict(name='XGBoost 调优版', library='xgboost',
             params=dict(XGB_PARAMS, n_estimators=600, learning_rate=.035,
                         max_depth=5, min_child_weight=3, reg_lambda=2), cols=FULL),
    ]

ABLATIONS = [
    ('下单时特征全集', FULL),
    ('移除地址结构与历史', NO_ADDRESS),
    ('移除品牌历史基线', NO_BRAND),
    ('移除时刻与星期特征', NO_CLOCK),
    ('增加网点与人员历史', DISPATCH),
]

GRIDS = {
    'catboost': [
        dict(iterations=220, depth=5, learning_rate=.055, l2_leaf_reg=3),
        dict(iterations=380, depth=6, learning_rate=.04, l2_leaf_reg=5),
        dict(iterations=520, depth=7, learning_rate=.03, l2_leaf_reg=8),
    ],
    'lightgbm': [
        dict(n_estimators=250, learning_rate=.05, num_leaves=15, min_child_samples=25),
        dict(n_estimators=400, learning_rate=.035, num_leaves=25, min_child_samples=35),
        dict(n_estimators=600, learning_rate=.025, num_leaves=31, min_child_samples=45),
    ],
}
if XGBRegressor is not None:
    GRIDS['xgboost'] = [
        dict(n_estimators=240, learning_rate=.05, max_depth=3, min_child_weight=1,
             objective='reg:squarederror', reg_lambda=1),
        dict(n_estimators=400, learning_rate=.05, max_depth=4, min_child_weight=1,
             objective='reg:squarederror', reg_lambda=1),
        dict(n_estimators=600, learning_rate=.035, max_depth=5, min_child_weight=3,
             objective='reg:squarederror', reg_lambda=2),
    ]


def month_start(month):
    return pd.Timestamp(month + '-01')


def _encode_lgb(frame, cols):
    """Keep categories as pandas categories using training vocabulary only."""
    cats = [c for c in cols if c in CATEGORIES]
    vocab = {c: sorted(frame[c].astype(str).unique()) for c in cats}
    def transform(df):
        out = df[cols].copy()
        for col in cats:
            out[col] = pd.Categorical(df[col].astype(str), categories=vocab[col])
        for col in cols:
            if col not in cats:
                out[col] = pd.to_numeric(df[col], errors='coerce').astype('float32')
        return out
    return transform


def _encode_xgb(frame, cols):
    """One-hot encode categories; unseen values become all-zero rows."""
    cats = [c for c in cols if c in CATEGORIES]
    vocab = {c: sorted(frame[c].astype(str).unique()) for c in cats}
    def transform(df):
        out = df[cols].copy()
        for col in cats:
            out[col] = pd.Categorical(df[col].astype(str), categories=vocab[col])
        for col in cols:
            if col not in cats:
                out[col] = pd.to_numeric(df[col], errors='coerce').astype('float32')
        return pd.get_dummies(out, columns=cats, dtype='float32')
    return transform


def _fit_predict(library, train, test, cols, params, target='y'):
    if library == 'catboost':
        cat = [c for c in cols if c in CATEGORIES]
        settings = dict(CAT_PARAMS, **params)
        model = CatBoostRegressor(**settings)
        model.fit(Pool(train[cols], train[target], cat_features=cat))
        pred = model.predict(Pool(test[cols], cat_features=cat))
    else:
        if library == 'lightgbm':
            settings = dict(LGB_PARAMS, **params)
            model = LGBMRegressor(**settings)
            encode = _encode_lgb(train, cols)
            x_train, x_test = encode(train), encode(test)
            cats = [c for c in cols if c in CATEGORIES]
            model.fit(x_train, train[target], categorical_feature=cats)
        elif XGBRegressor is not None:
            settings = dict(XGB_PARAMS, **params)
            model = XGBRegressor(**settings)
            encode = _encode_xgb(train, cols)
            x_train, x_test = encode(train), encode(test)
            x_test = x_test.reindex(columns=x_train.columns, fill_value=0)
            model.fit(x_train, train[target])
        else:
            raise ValueError(f'未知模型 {library}')
        pred = model.predict(x_test)
    return np.maximum(0, np.asarray(pred, dtype=float))


def _metrics(y, pred):
    err = np.abs(np.asarray(y) - np.asarray(pred))
    return dict(mae=float(err.mean()), rmse=float(np.sqrt((err ** 2).mean())),
                p90=float(np.quantile(err, .9)))


def _fold_predictions(frame, spec):
    preds = []
    for month in TARGET_MONTHS:
        train = frame[frame.end < month_start(month)]
        test = frame[frame['月'] == month]
        pred = _fit_predict(spec['library'], train, test, spec['cols'], spec['params'])
        preds.append(pd.Series(pred, index=test.index))
    return pd.concat(preds).sort_index()


def point_experiments(frame, current):
    results = []
    for spec in MODEL_SPECS:
        pred = _fold_predictions(frame, spec)
        y = frame.loc[pred.index, 'y']
        summary = _metrics(y, pred)
        by_month = {}
        for month in TARGET_MONTHS:
            idx = pred.index[frame.loc[pred.index, '月'] == month]
            by_month[month] = _metrics(frame.loc[idx, 'y'], pred.loc[idx])
        results.append(dict(name=spec['name'], library=spec['library'],
                            params=spec['params'], metrics=summary,
                            by_month=by_month))
    for name, col in [('品牌时段基线', '基线'), ('小时中位数', '小时基线'),
                      ('现行融合模型', '下单')]:
        y, pred = current.y, current[col]
        results.append(dict(name=name, library='rule', params={},
                            metrics=_metrics(y, pred),
                            by_month={m: _metrics(g.y, g[col])
                                      for m, g in current.groupby('月')}))
    return sorted(results, key=lambda item: item['metrics']['mae'])


def ablation_experiments(frame):
    best = next(s for s in MODEL_SPECS if s['name'] == 'CatBoost 调优版')
    results = []
    for name, cols in ABLATIONS:
        spec = dict(best, name=name, cols=cols)
        pred = _fold_predictions(frame, spec)
        results.append(dict(name=name, features=len(cols),
                            metrics=_metrics(frame.loc[pred.index, 'y'], pred)))
    return results


def blend_experiments(frame, current):
    """Test the local-history weight against each candidate base learner."""
    local = current.相似中位
    results = []
    weights = [0, .1, .2, .25, .35, .5, .75, 1.]
    for spec in MODEL_SPECS:
        pred = _fold_predictions(frame, spec)
        history = local.loc[pred.index]
        for weight in weights:
            blended = weight * history + (1 - weight) * pred
            results.append(dict(model=spec['name'], local_weight=weight,
                                metrics=_metrics(frame.loc[pred.index, 'y'], blended)))
    return sorted(results, key=lambda item: item['metrics']['mae'])[:12]


def hyperparameter_experiments(frame):
    results = []
    for library, grid in GRIDS.items():
        for params in grid:
            errors = []
            for month in TARGET_MONTHS[1:]:  # tune on 9–10, keep 8 untouched
                train = frame[frame.end < month_start(month)]
                test = frame[frame['月'] == month]
                pred = _fit_predict(library, train, test, FULL, params)
                errors.append(pd.Series(pred, index=test.index))
            pred = pd.concat(errors)
            results.append(dict(library=library, params=params,
                                mae=_metrics(frame.loc[pred.index, 'y'], pred)['mae']))
    return sorted(results, key=lambda item: item['mae'])


def _hour_band(hour):
    if hour < 8:
        return '00–07 时'
    if hour < 15:
        return '08–14 时'
    if hour < 17:
        return '15–16 时'
    if hour < 20:
        return '17–19 时'
    return '20–23 时'


def _interval_metrics(y, lo, hi):
    y = np.asarray(y, dtype=float)
    lo = np.asarray(lo, dtype=float)
    hi = np.asarray(hi, dtype=float)
    outside = np.maximum(lo - y, 0) + np.maximum(y - hi, 0)
    width = hi - lo
    return dict(coverage=float(((y >= lo) & (y <= hi)).mean()),
                width_hours=float(width.mean() / 60),
                early=float((y < lo).mean()), late=float((y > hi).mean()),
                score_hours=float((width + 10 * outside).mean() / 60))


def _offsets(cal, keys, level=.9):
    """Return a function mapping strata to one-sided conformal offsets.

    Thin strata fall back to the pooled offset. The function is applied to a
    frame with the same keys, so reindexing never depends on row order.
    """
    if not cal:
        return lambda df: (np.zeros(len(df)), np.zeros(len(df)))
    frame = pd.DataFrame(cal)
    low = float(max(np.quantile(frame.qlo - frame.y, level), 0))
    high = float(max(np.quantile(frame.y - frame.qhi, level), 0))
    if not keys:
        return lambda df: (np.full(len(df), low), np.full(len(df), high))
    group = frame.groupby(keys, observed=True)
    if group.size().min() < 30:
        return lambda df: (np.full(len(df), low), np.full(len(df), high))
    lo = group.apply(lambda g: max(np.quantile(g.qlo - g.y, level), 0),
                     include_groups=False)
    hi = group.apply(lambda g: max(np.quantile(g.y - g.qhi, level), 0),
                     include_groups=False)
    def apply(df):
        index = (pd.MultiIndex.from_frame(df[keys]) if len(keys) > 1
                 else pd.Index(df[keys[0]]))
        return (lo.reindex(index).fillna(low).to_numpy(),
                hi.reindex(index).fillna(high).to_numpy())
    return apply


def interval_experiments(frame, current, alpha=.1, level=.9):
    spec = next(s for s in MODEL_SPECS if s['name'] == 'CatBoost 调优版')
    quantile = dict(spec['params'], loss_function=f'Quantile:alpha={alpha}')
    quantile_hi = dict(spec['params'], loss_function=f'Quantile:alpha={1-alpha}')
    cal = []
    rows = []
    for month in INTERVAL_MONTHS:
        train = frame[frame.end < month_start(month)]
        test = frame[frame['月'] == month]
        qlo = _fit_predict(spec['library'], train, test, FULL, quantile, 'y')
        qhi = _fit_predict(spec['library'], train, test, FULL, quantile_hi, 'y')
        qhi = np.maximum(qlo, qhi)
        band = test.小时.map(_hour_band)
        memory = pd.DataFrame(dict(y=test.y.to_numpy(), qlo=qlo, qhi=qhi,
                                   band=band.to_numpy(),
                                   address=test.地址状态.to_numpy()), index=test.index)
        if month in TARGET_MONTHS:
            offset = _offsets(cal, ['band', 'address'], level)
            detail = memory[['band', 'address']].copy()
            lo_off, hi_off = offset(detail)
            lo = qlo - lo_off
            hi = qhi + hi_off
            lo = np.maximum(lo, 0)
            hi = np.maximum(hi, lo)
            rows.append(pd.DataFrame(dict(y=memory.y, lo=lo, hi=hi,
                                          raw_lo=qlo, raw_hi=qhi,
                                          band=band.to_numpy(), 月=month), index=test.index))
        cal.extend(memory.to_dict('records'))
    result = pd.concat(rows).sort_index()
    comparison = []
    for name, lo, hi in [
        ('现行滚动窗口', current.loc[result.index, 'lo'], current.loc[result.index, 'hi']),
        ('分位数原始区间', result.raw_lo, result.raw_hi),
        ('自适应校准区间', result.lo, result.hi),
    ]:
        item = dict(name=name, **_interval_metrics(result.y, lo, hi))
        item['by_month'] = {m: _interval_metrics(g.y, lo.loc[g.index], hi.loc[g.index])
                            for m, g in result.groupby('月')}
        item['by_band'] = {b: _interval_metrics(g.y, lo.loc[g.index], hi.loc[g.index])
                           for b, g in result.groupby('band')}
        comparison.append(item)
    return comparison


def interval_grid_experiments(frame, current):
    search = []
    for alpha in [.04, .08, .12]:
        for level in [.85, .9, .95]:
            comparison = interval_experiments(frame, current, alpha, level)
            adaptive = next(item for item in comparison if item['name'] == '自适应校准区间')
            search.append(dict(alpha=alpha, level=level,
                               coverage=adaptive['coverage'],
                               width_hours=adaptive['width_hours'],
                               score_hours=adaptive['score_hours'],
                               late=adaptive['late']))
    eligible = [item for item in search if item['coverage'] >= .78]
    best = min(eligible or search, key=lambda item: item['score_hours'])
    comparison = interval_experiments(frame, current, best['alpha'], best['level'])
    return search, best, comparison


def capacity_experiments(current):
    v = current.copy()
    if '网点' not in v:
        from report import ALIASES
        for src, _, prefix in ALIASES:
            Alias = {val: f'{prefix}{i:03}' for i, val in enumerate(v[src].unique(), 1)}
            v[{'site': '网点', 'key': '地址', '品牌': '品牌', '区': '区'}[src]] = v[src].map(Alias)
    v['cross'] = v.t.dt.date != v.end.dt.date
    v['late'] = v.y > v.hi
    sites = []
    for site, g in v.groupby('网点'):
        if len(g) < 30:
            continue
        sites.append(dict(site=site, rows=len(g),
                          median_wait=float(g.y.median()),
                          late_rate=float(g.late.mean()),
                          cross_rate=float(g.cross.mean()),
                          mae=float((g.y - g.下单).abs().mean()),
                          recent_load=float(g.网点近周量.median())))
    sites = pd.DataFrame(sites)
    if sites.empty:
        return [], {}
    q = sites.recent_load.quantile([.33, .67])
    sites['load_band'] = np.select([sites.recent_load <= q.iloc[0],
                                    sites.recent_load >= q.iloc[1]],
                                   ['低负荷', '高负荷'], '中负荷')
    risk = (sites.late_rate.rank(pct=True) + sites.cross_rate.rank(pct=True)
            + sites.mae.rank(pct=True)) / 3
    sites['risk_score'] = (risk * 100).round(1)
    top = sites.sort_values('risk_score', ascending=False).head(8)
    strategies = []
    for band, g in v.groupby(pd.cut(v.网点近周量, [-1, 0, 4, 8, 1e9],
                                    labels=['近周 0 单', '近周 1–4 单',
                                            '近周 5–8 单', '近周 9 单以上']),
                             observed=True):
        if len(g) < 30:
            continue
        strategies.append(dict(load=str(band), rows=len(g),
                               median_wait=float(g.y.median()),
                               mae=float((g.y - g.下单).abs().mean()),
                               late_rate=float(g.late.mean()),
                               coverage=float(g.y.between(g.lo, g.hi).mean())))
    return top.to_dict('records'), dict(strategies=strategies,
                                       low_load=float(q.iloc[0]),
                                       high_load=float(q.iloc[1]))


def _jsonable(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def _markdown(bundle):
    def rows(items, cols, fmt):
        out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
        for item in items:
            out.append('| ' + ' | '.join(f(item) for f in fmt) + ' |')
        return '\n'.join(out)
    best = bundle['point'][0]
    inter = {item['name']: item for item in bundle['intervals']}
    lines = [
        '# 模型对照实验记录', '',
        f"生成时间：{bundle['meta']['generated_at']}；时间切分：8—10 月逐月滚动回测。",
        '', '## 点预测', '',
        rows(bundle['point'], ['方法', 'MAE', 'RMSE', 'P90'],
             [lambda x: x['name'], lambda x: f"{x['metrics']['mae']:.1f}",
              lambda x: f"{x['metrics']['rmse']:.1f}", lambda x: f"{x['metrics']['p90']:.1f}"]),
        '', f"当前最优为 {best['name']}，MAE {best['metrics']['mae']:.1f} 分钟。",
        '', '## 局部历史融合权重', '',
        rows(bundle['blends'][:8], ['基学习器', '历史权重', 'MAE'],
             [lambda x: x['model'], lambda x: f"{x['local_weight']:.0%}",
              lambda x: f"{x['metrics']['mae']:.1f}"]),
        '', '## 消融实验', '',
        rows(bundle['ablations'], ['特征集合', '特征数', 'MAE'],
             [lambda x: x['name'], lambda x: str(x['features']),
              lambda x: f"{x['metrics']['mae']:.1f}"]),
        '', '## 超参数搜索', '',
        rows(bundle['hyperparameters'][:8], ['模型', 'MAE', '参数'],
             [lambda x: x['library'], lambda x: f"{x['mae']:.1f}",
              lambda x: json.dumps(x['params'], ensure_ascii=False)]),
        '', '## 预测区间', '',
        f"分位数与校准参数搜索：alpha={bundle['best_interval']['alpha']}，校准分位={bundle['best_interval']['level']}。",
        '',
        rows(bundle['interval_search'], ['alpha', '校准分位', '覆盖率', '宽度/h', '评分/h'],
             [lambda x: f"{x['alpha']:.2f}", lambda x: f"{x['level']:.2f}",
              lambda x: f"{x['coverage']:.1%}", lambda x: f"{x['width_hours']:.2f}",
              lambda x: f"{x['score_hours']:.2f}"]),
        '',
        rows(bundle['intervals'], ['方法', '覆盖率', '平均宽度/h', '超上界率', '区间评分/h'],
             [lambda x: x['name'], lambda x: f"{x['coverage']:.1%}",
              lambda x: f"{x['width_hours']:.2f}", lambda x: f"{x['late']:.1%}",
              lambda x: f"{x['score_hours']:.2f}"]),
        '', f"自适应校准相对现行窗口的评分变化：{inter['自适应校准区间']['score_hours'] - inter['现行滚动窗口']['score_hours']:+.2f} 小时。",
        '', '## 运力分层', '',
        rows(bundle['capacity']['strategies'], ['负荷层', '记录', '等待中位', 'MAE', '超上界率', '覆盖率'],
             [lambda x: x['load'], lambda x: str(x['rows']),
              lambda x: f"{x['median_wait']:.0f}", lambda x: f"{x['mae']:.1f}",
              lambda x: f"{x['late_rate']:.1%}", lambda x: f"{x['coverage']:.1%}"]),
        '', '以上数字均为历史回测，不代表干预后的因果效果。', ''
    ]
    return '\n'.join(lines)


def run_benchmark(frame, current, out=None):
    out = Path(out) if out else OUT
    out.mkdir(parents=True, exist_ok=True)
    search, best_interval, intervals = interval_grid_experiments(frame, current)
    bundle = dict(meta=dict(generated_at=pd.Timestamp.now().strftime('%Y-%m-%d %H:%M'),
                            rows=int(len(current)), months=TARGET_MONTHS),
                  point=point_experiments(frame, current),
                  ablations=ablation_experiments(frame),
                  blends=blend_experiments(frame, current),
                  hyperparameters=hyperparameter_experiments(frame),
                  interval_search=search, best_interval=best_interval,
                  intervals=intervals)
    top, capacity = capacity_experiments(current)
    bundle['capacity'] = dict(top_sites=top, **capacity)
    bundle = _jsonable(bundle)
    (out / 'model_benchmark.json').write_text(
        json.dumps(bundle, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'model_benchmark.md').write_text(_markdown(bundle), encoding='utf-8')
    return bundle


if __name__ == '__main__':
    from pickup import backtest_frame, evaluate, read
    data, _ = read()
    current = evaluate(data)
    print(json.dumps(run_benchmark(backtest_frame(data), current)['point'][:3],
                     ensure_ascii=False, indent=2))
