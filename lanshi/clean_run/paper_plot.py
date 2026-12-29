import json
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10})
a=pd.DataFrame(json.loads(Path('private/bundle.json').read_text(encoding='utf8'))[0])
fig,(l,r)=plt.subplots(1,2,figsize=(9,3.65),layout='constrained')
for name,color in [('区间内','#18776e'),('提前','#5275ac'),('超时','#ce652a')]:
 b=a[a.异常==name]
 l.scatter(b.y/60,b.下单/60,s=7,alpha=.55,c=color,label={'提前':'早于下界','超时':'晚于上界'}.get(name,name))
l.plot([0,48],[0,48],ls='--',c='#879197')
l.set(xlabel='实际等待（小时）',ylabel='预测等待（小时）',xlim=(0,48),ylim=(0,48))
l.legend(frameon=False,fontsize=8)
a['跨日']=a.时间.str[:5]!=a.实际.str[:5]
g=a.groupby(a.时间.str[6:8]).跨日.mean().loc['14':'19']*100
r.bar(g.index,g,color=['#24776d']*3+['#c45a21']*3,width=.65)
for i,v in enumerate(g):r.text(i,v+2,f'{v:.1f}',ha='center',fontsize=9)
r.set(xlabel='下单小时',ylabel='跨日比例（%）',ylim=(0,113))
for ax in [l,r]:ax.spines[['top','right']].set_visible(False)
fig.savefig('private/fig.png',dpi=260)
print(len(a[(a.y>2880)|(a.下单>2880)]))
# Paired comparison on the identical records for each withheld carrier.
folds=[r for r in json.loads(Path('private/transfer.json').read_text(encoding='utf8')) if r['dim']=='品牌' and r['code']!='合计']
fig,ax=plt.subplots(figsize=(8.4,3.2),layout='constrained')
for i,row in enumerate(folds):
    g=a.loc[a.品牌==row['code']]
    x=(g.y-g.下单).abs().mean()
    y=row['mae']
    ax.plot([x,y],[i,i],lw=3,color='#ccd6d4',zorder=0)
    ax.scatter(x,i,s=55,color='#14746a',label='常规回测' if not i else None)
    ax.scatter(y,i,s=55,color='#c45a21',label='移除该品牌全部历史' if not i else None)
    ax.text(x-10,i,f'{x:.1f}',ha='right',va='center')
    ax.text(y+10,i,f'{y:.1f}',va='center')
ax.set(yticks=range(len(folds)),yticklabels=[r['code'] for r in folds],xlim=(80,550),ylim=(3.6,-.6),xlabel='平均绝对误差（分钟）')
ax.spines[['top','right','left']].set_visible(False)
ax.legend(frameon=False,ncol=2,loc='lower center',bbox_to_anchor=(.5,1))
fig.savefig('private/transfer.png',dpi=240)
