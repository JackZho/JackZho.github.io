from pathlib import Path
import re
def edit(file,fn):
 p=Path(file);p.write_text(fn(p.read_text(encoding='utf8')),encoding='utf8')
def app(s):
 s=s.replace('const online=true;','').replace("  const dates=simulations.dates.map(x=>[x,x]);",'')
 s=re.sub(r"\$\{online\?'(<input[^>]+>)':sel[^}]+\}",r'\1',s)
 s=s.replace("r.day=r.时间.slice(0,5);","""r.day=r.时间.slice(0,5);
 r.日历=['09-20','10-10'].includes(r.day)?'调休上班':
   (r.day>='09-25'&&r.day<='09-27'||r.day>='10-01'&&r.day<='10-07')?'节假日':r.周型==='周末'?'普通周末':'普通工作日';
 """).replace("'人员负荷','地貌']","'人员负荷','地貌','日历']")
 return s
edit('workbench.js',app)
edit('local.js',lambda s:s.replace('周末班次可能变化。按星期划分，调休和法定节假日未单独识别。','按星期划分。比较调休与假期请切换到日历。').replace(" '周型':"," '日历':'依据《国务院办公厅关于2026年部分节假日安排的通知》，回测期标注中秋、国庆假期和两天调休上班。网点班次可能不同，小组结果仅供探索。',\n '周型':").replace('   all(\'[data-cohort]\')',"""   const eligible=g.filter(([,a])=>a.length>=20).sort((a,b)=>mae(b[1])-mae(a[1]));
   if(eligible.length>1){
     const [hi,u]=eligible[0],[lo,v]=eligible.at(-1);
     $('comparison').insertAdjacentHTML('beforeend',`<p class="callout">在至少 20 单的组中，${hi} 的平均绝对误差比 ${lo} 高 ${fmt(mae(u)-mae(v))} 分钟。前者有 ${u.filter(x=>x.y>x.hi).length} 单晚于上界、${u.filter(x=>x.y<x.lo).length} 单早于下界。可先查${k==='质量'?'地址信息缺失和联系记录':k.includes('负荷')?'对应班次的待揽积压':'末班时间和预约改期记录'}。</p>`)
   }
   all('[data-cohort]')""").replace('各方案采用相同回测月份','在 6—7 月已完成的 778 条记录中，树权重从 10% 提高到 30%，平均绝对误差从 161.65 降至 160.77 分钟。但 8—10 月误差反升至 169.46 分钟，保留 10%。各方案采用相同回测月份').replace('python -m unittest discover</pre>',r'''python -m unittest discover
.\\.venv\\Scripts\\python validate_mix.py</pre>'''))
edit('paper.py',lambda s:s.replace('仍然显著可见','仍为37.5个百分点').replace('周末标记亦未覆盖法定调休。','平台依据《国务院办公厅关于2026年部分节假日安排的通知》另设调休分层，该日历无法替代网点班表。').replace("para('按1 244", """para('高峰按月初前历史单量最高的四个小时定义。高峰组窗口覆盖率低于平峰组6.6个百分点。新地址组的MAE高于老地址组56.1 min，提示缺少同址参照时应减少对精确时点的承诺。B002的误差在四个品牌中最高，可进一步按区域和班次拆分。乡镇词与街路住宅词仅为地址文本代理，不能据此确认行政城乡属性。')
para('按1 244"""))
def readme(s):
 return s[:s.index('## 打开看板')]+r"""## 评审入口

直接双击根目录 **揽时.html**。单文件无需联网、后端、安装包或 Excel。正式论文为 **揽时研究报告.docx**。private 中的历史 PDF 和 HTML 为开发材料。

1. 上门预测切换 16 时与 17 时，比较日期、区间及客服提示。时段试算可做编号问答。
2. 模型验证查看基线与长尾。业务因子切换新老地址、日历、网点负荷，点组名再点单号查看贡献。
3. 网点诊断和运力决策核对资源优先级。数据治理、复现与合规给出审计和字段边界。

"""+s[s.index('## 复现'):s.index('输入为同目录')]+r"""输入为同目录快递上门揽件数据集.xlsx。pickup.py 完整训练并生成报告数据和独立网页。只调整前端时可执行以下第一行。以下使用已激活的 Python 3.10 项目虚拟环境。

```powershell
python portable.py --layout
python -m unittest discover
python validate_mix.py
python -m pip install playwright
python check_static.py
python paper_plot.py
python -m pip install python-docx
python paper.py
```

页面验收使用本机 Edge。论文图使用微软雅黑，论文脚本按本届数据编写，换数据后须重审正文。predict.py 仍提供可选本机接口。独立网页不调用接口。

"""+s[s.index('## 字段'):s.index('## 模型对照')]+s[s.index('## 下单 MAE'):s.index('8 至 10 月四版')]+'稳定排序后 8—10 月 MAE 为 168.56 分钟。研究过程中查看了回测结果，后续需新增月份独立验证。\n'
edit('README.md',readme)
edit('代办清单.md',lambda s:s.replace('[ ] 最后','[x] 最后')+'\n验收依据见 check_static.py、test_pickup.py、test_quality.py、test_predict.py。使用匿名稿，未填写作者和单位。\n')
