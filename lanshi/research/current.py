from pickup import *
from compare_eta import replay
d,_=read()
d['a']=pd.factorize(d.key)[0]
d['z']=pd.factorize(d.区)[0]
d['c']=(d.end.dt.normalize()-d.t.dt.normalize()).dt.days
d['h']=d.end.dt.hour+d.end.dt.minute/60
d['b']=d.品牌.str[0]+d.品牌.str[1]+d.z.astype(str)
u=d.drop_duplicates('t').copy()
v=replay(d)
prev=replay(d,regional=False)
v['gain']=(v.y-prev.下单).abs()-(v.y-v.下单).abs()
print(v[v.月=='2026-10'].iloc[0].下单,v.y.between(v.lo,v.hi).sum())
print(v.y.between(v.lo,v.hi).groupby(v.月).mean())
print(v.groupby(v.t.dt.date).gain.sum().nlargest(4))
print(v.groupby(pd.cut(v.分钟,[0,480,960,990,1050,1080,1200,1440]),observed=True).gain.agg(['size','sum','mean']))
print(v.groupby(v.历史同址.gt(0)).gain.agg(['size','sum','mean']))
print((v.gain>0).sum())
print(v.gain.groupby(v.t.dt.date).sum().nlargest(1).sum()/v.gain.sum())

