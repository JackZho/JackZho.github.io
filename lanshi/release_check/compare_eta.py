"""Compare successive ETA versions with identical rolling evaluation samples."""
from pickup import read, OUT
from modeling import Monthly, local_history, LOCAL
from quality import stability
import pandas as pd
import json


def replay(d, legacy=False, *, adaptive=True, regional=True, rapid=True, months=('2026-08', '2026-09', '2026-10')):
    features = d.copy()
    features[LOCAL] = local_history(d, d, legacy=legacy, adaptive=adaptive, regional=regional, rapid=rapid)
    folds = []
    for month in months:
        train = features[features.end < pd.Timestamp(month + '-01')]
        current=adaptive and regional and rapid and not legacy
        model=Monthly(train) if current else Monthly(train,tree_weight=.25)
        folds.append(model.predict(features[features.月 == month]))
    return pd.concat(folds)


def metrics(v):
    e = (v.y-v.下单).abs()
    return dict(mae=e.mean(), median=e.median(), p90=e.quantile(.9),
                rmse=(e**2).mean()**.5, coverage=v.y.between(v.lo,v.hi).mean(),
                hours=(v.hi-v.lo).mean()/60, months=e.groupby(v.月).mean().to_dict())


if __name__ == '__main__':
    d, _ = read()
    months=tuple(sorted(d.月.unique()))[2:]
    old = replay(d, True)
    intermediate = replay(d, adaptive=False)
    prev = replay(d, regional=False, months=months)
    edge_only = replay(d, rapid=False)
    curr = replay(d, months=months)
    early = curr.月 < '2026-08'
    new = curr.loc[~early]
    pd.testing.assert_series_equal(prev.y, curr.y)
    pd.testing.assert_series_equal(old.y, new.y)
    paired = stability(new.assign(基线=old.下单))
    before=prev.loc[~early]
    def early_points(frame):
        # 5 月初还没有校准残差，早期检查仅比较点预测。
        return {k:v for k,v in metrics(frame.loc[early]).items() if k not in ('coverage','hours')}
    gain=(before.y-before.下单).abs()-(new.y-new.下单).abs()
    daily=gain.groupby(new.t.dt.date).transform('sum')
    rapid_only_blend=new.assign(下单=.75*new.相似中位+.25*new.新版树)
    result = dict(original=metrics(old), intermediate=metrics(intermediate), previous=metrics(before),
                  regional_and_rapid_mae=(new.y-rapid_only_blend.下单).abs().mean(),
                  edge_only=metrics(edge_only), updated=metrics(new), paired=paired,
                  gain_excluding_best_day=gain[daily<daily.max()].mean(),
                  gain_by_brand=gain.groupby(new.品牌).mean().to_dict(),
                  incremental=stability(new.assign(基线=before.下单)),
                  early_previous=early_points(prev),early_updated=early_points(curr))
    for name, frame in [('previous',before), ('updated',new)]:
        eta=frame.t+pd.to_timedelta(frame.下单,unit='m')
        gap=(frame.end.dt.normalize()-eta.dt.normalize()).dt.days
        wrong=gap.ne(0)
        err=(frame.y-frame.下单).abs()
        # 事后反事实，真实日期仅在此处用于诊断，不作为模型输入或参赛成绩。
        shifted=(frame.下单+1440*gap).clip(lower=0)
        result[name]['date_diagnostic']=dict(wrong=int(wrong.sum()),
            error_share=err[wrong].sum()/err.sum(),same_date_mae=err[~wrong].mean(),
            oracle_date_shift_mae=(frame.y-shifted).abs().mean(),
            reduction_needed_for_120_if_only_wrong_dates_change=(err.sum()-120*len(err))/err[wrong].sum(),
            perfect_wrong_rows_only=err.mask(wrong,0).mean())
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    OUT.mkdir(exist_ok=True)
    (OUT/'eta_comparison.json').write_text(text, encoding='utf8')
