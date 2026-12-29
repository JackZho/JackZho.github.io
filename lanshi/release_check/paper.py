"""Apply the supplied LetPub manuscript styles to a Chinese competition paper."""
import io,json,zipfile,statistics as st
from pathlib import Path
from docx import Document
from docx.shared import Cm,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
a=json.loads(Path('private/bundle.json').read_text(encoding='utf8'))[0]
buf=io.BytesIO()
with zipfile.ZipFile('报告模板.dotx') as src,zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as out:
 for n in src.namelist():
    data=src.read(n)
    if n=='[Content_Types].xml':
        data=data.replace(b'wordprocessingml.template.main',b'wordprocessingml.document.main')
    out.writestr(n,data)
doc=Document(buf)
body=doc._element.body
for el in list(body):
 if el.tag!=qn('w:sectPr'):body.remove(el)
for rel in list(doc.part.rels.values()):
 if rel.reltype.split('/')[-1] in ['image','oleObject','hyperlink']:doc.part.drop_rel(rel.rId)
styles={s.style_id:s for s in doc.styles}
def para(t,k='32TextIndent'):
 p=doc.add_paragraph(style=styles['LetPub'+k])
 r=p.add_run(t)
 r._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'黑体' if k.startswith(('11','21','22')) else '宋体')
 p.paragraph_format.widow_control=True
 if k.startswith(('11','21','22','51','15','17')):p.paragraph_format.keep_with_next=True
 return p
def head(t):para(t,'21Heading1')
def table(title,rows):
 para(title,'51TableCaption')
 tab=doc.add_table(rows=0,cols=len(rows[0]))
 for i,row in enumerate(rows):
    tr=tab.add_row()
    tr._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    if not i:tr._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    for c,v in zip(tr.cells,row):
        p=c.paragraphs[0];p.style=styles['LetPub52TableBody']
        p.alignment=1;p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
        r=p.add_run(str(v));r.font.size=Pt(10);r.bold=not i
        sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'DCE8E8' if not i else ('F2F5F5' if i%2 else 'FFFFFF'));c._tc.get_or_add_tcPr().append(sh)
def metrics(k):
 rows=[]
 for v in sorted(set(x[k] for x in a)):
    g=[x for x in a if x[k]==v]
    rows.append([v,len(g),*[f"{st.mean(abs(x[f]-x['y']) for x in g):.1f}" for f in ['基线','下单']],f"{st.mean(x['异常']=='区间内' for x in g):.1%}"])
 return rows
para('揽时：基于脱敏地址与局部履约历史的快递上门揽件时间预测','11ArticleTitle')
para('摘要','15AbstractHead')
para('寄件人在下单时尚不知晓承运网点及揽件人员。为估计这一时点的上门等待时长，本文以脱敏地址和相近下单时刻检索历史订单，结合加权中位数与梯度提升树估计等待时间，并以历史分位偏差校准上门窗口。对1 698条记录逐月回测，平均绝对误差由品牌分时基线的256.46 min降至168.56 min，窗口覆盖率为82.2%。超过一天的等待记录占8.5%，却贡献36.1%的绝对误差。分时分析显示，傍晚跨日概率的变化在控制品牌构成后仍为37.5个百分点，提示该时段宜优先核验末班揽收安排。','16AbstractText')
para('关键词','17KeywordsHead')
para('上门揽件；脱敏地址；局部加权分位数；滚动回测；区间校准','18Keywords')
head('1　问题界定')
para('同一地区两笔相隔一小时的寄件，可能分属当日和次日两个揽收批次。若只向用户给出固定等待时长，即使平均偏差较小，也可能误报上门日期。本文分别考察等待时长、上门窗口和晚于窗口上界的风险。实际揽件时间取自业务系统的取件记录，扫码与到门之间的时间差无法由现有字段识别。')
para('令下单与取件时间戳分别为 t 和 s，以秒计。目标变量 y = (s − t) / 60，单位为分钟。下单时可以观察品牌、寄件地址和下单时间。源表虽有网点与人员标识，却缺少派单时间，故仅将其用于条件对照和运营诊断。')
head('2　数据治理与时间边界')
para('赛题工作表包含2026年3月至10月的4 400行记录。核对十列字段后删除完全重复的636行，未发现空值、不可解析时间或非正等待。等待超过48 h的24行仍参与训练与评估。由于缺少订单主键，本文以记录为统计单位。若将品牌、地址键和下单秒相同的记录归组，可得到2 820组，其中205组的取件时间存在差异，直接取首条可能低估组内波动。')
para('对文本实施Unicode兼容规范化并剔除空白，以省、市、区和脱敏地址组成1 051个地址键。按乡镇、住宅、街路、校园的顺序匹配场景词，另提取可见长度、遮盖数及门牌提示。586条地址含多类场景词，故场景只作为粗略分层线索。未检出纯占位或乱码地址。去除星号后可见长度不足四字的103条记录归为低信息并保留。58个网点中11个对应多种地址，不据此拆分网点。')
para('以3—5月积累历史，在6—7月复核融合权重，8—10月逐月向前回测。8、9、10月初已完成记录分别为2 056、2 533、3 083条，尚未完成的10、44、3条暂不参与拟合。树模型逐月冻结，相似订单池按日更新，仅纳入下单日前一天零时之前完成的订单。相同地址可复用早期履约信息，另以历史池中无同址记录者评估冷启动。开发中已查阅回测数据，结果属于内部验证。')
head('3　相似履约检索与区间估计')
para('短等待订单可能随下单时刻平移，跨日订单则更可能集中到固定班次。记历史订单与查询订单在24 h圆周上的分钟差为 Δᵢ，取值范围为 [−720, 720)。将历史等待 yᵢ 调整为下式。')
para('zᵢ = yᵢ + min(1, yᵢ / 480) Δᵢ　　　　　　　　　（1）','33DisplayedEquation')
para('基础权重取 exp(−|Δᵢ|/140 − aᵢ/30)，其中 aᵢ 为两次下单相隔天数。异品牌、异区及异址分别乘以0.02、0.06及0.25，超过26 h的历史等待另乘0.1。历史池每个同秒下单组只保留最早完成的一条，避免集中下单重复加权，但该规则可能偏向较短等待。相同调整值按完成顺序稳定排列。')
para('13时后至20时前，对处于17时分界两侧的样本降低匹配权重，临近分界时提高同区同品牌近时刻样本的权重。若最近五笔同区同品牌日间样本中至少两笔在一小时内完成，则增强该组快速履约记录的影响。上述阈值属于经验设定，更换市场后需重新估计。')
para('令 Qₚ 表示调整等待的加权分位数，f 表示以品牌、区、下单分钟和 Q₀.₅ 为输入的CatBoost回归树[1]。采用绝对误差损失，树深5，迭代120次，学习率0.06。点估计为')
para('ŷ = 0.9 Q₀.₅ + 0.1 f　　　　　　　　　　　　　（2）','33DisplayedEquation')
para('将5月以来、月初前已完成记录的 max(Q₀.₃ − y, y − Q₀.₇) 取经验80%分位数并截断至非负，记作 q。将 [Q₀.₃ − q, Q₀.₇ + q] 的下端截断至零，再向外扩展至包含点估计。各端点加回下单时刻即得上门窗口。由于记录存在时间依赖，覆盖率按回测实测值解释。')
para('对逐单解释，将树模型的SHAP贡献[2]乘以0.1，并将局部中位数偏离训练均值的部分乘以0.9，计入同一特征。将调整后的贡献与基准相加，应恢复该笔点预测。该分解说明模型计算过程，不能用于推断地址对揽件行为的因果作用。')
head('4　回测结果与误差诊断')
para('以品牌和下单小时组合的历史等待中位数为基线，组合不足五条时回退到小时中位数，再缺失则用全局中位数。以绝对误差的算术平均值（MAE）衡量平均偏离程度，同时报告均方根误差（RMSE）和绝对误差第90百分位数（P90），以观察大偏差的影响。')
bench=json.loads(Path('private/model_benchmark.json').read_text(encoding='utf8'))
table('表1　不同预测方法的回测误差（min）',[['方法','MAE','RMSE','P90']]+[[r['name'].replace('现行融合模型','局部融合'),*[f"{r['metrics'][k]:.1f}" for k in ['mae','rmse','p90']]] for r in bench['point'] if '基础版' not in r['name']])
para('融合模型的MAE较基线降低34.3%。去除区和同址线索后，MAE升至224.0 min。仅取局部中位数时为168.85 min，说明主要收益来自历史检索。对6—7月已完成的778条记录，将树权重从10%增至30%可使MAE由161.65降至160.77 min，但后续回测升至169.46 min，未采用此调整。')
table('表2　时间、地址与品牌分层结果（误差单位为min）',[['分组','记录数','基线MAE','融合MAE','窗口覆盖率']]+sum([metrics(k) for k in ['月','高峰','地址状态','品牌','地貌']],[]))
para('高峰按月初前历史单量最高的四个小时定义。高峰组窗口覆盖率低于平峰组6.6个百分点。新地址组的MAE高于老地址组56.1 min，提示缺少同址参照时应减少对精确时点的承诺。B002的误差在四个品牌中最高，可进一步按区域和班次拆分。乡镇词与街路住宅词仅为地址文本代理，不能据此确认行政城乡属性。')
para('按1 244个下单组等权计算，基线与融合方法的MAE分别为251.84和162.80 min。92个下单日中有79天的日均误差下降。按连续七天循环区组配对重抽样5 000次，改善量的中央95%范围为64.48至110.77 min。重抽样沿用既有预测，仅反映日期构成的敏感性。')
p=para('','41Figure');p.alignment=1;p.add_run().add_picture('private/fig.png',width=Cm(14));p.paragraph_format.keep_with_next=True
para('图1　实际与预测等待的对照及分时跨日比例。左图虚线为等值线，坐标限于48 h内，图外8条记录仍计入指标。','42FigureCaption')
para('1 698条回测记录中，1 396条落入窗口，92条早于下界，210条晚于上界。平均窗口宽6.58 h，难以直接用作精确预约。等待超过24 h的145条记录贡献了36.1%的绝对误差。未观测的用户改约、班次变化和扫码延迟均可能造成偏差，现有字段不足以区分这些原因。')
head('5　参数稳定性与迁移检验')
para('5.1　时间权重与长尾样本','22Heading2')
para('固定其余参数，每次只改变时间带宽、时间衰减尺度、超过26 h记录的权重或完全对齐阈值中的一项。时间带宽取90、200 min，衰减尺度取15、60 d，长尾权重取0.025、0.4，对齐阈值取300、720 min。开发期仅包含8月前完成的6—7月订单，7月底尚未完成的记录未进入筛选，结果可能对长等待偏乐观。')
para('八个候选中，将长尾权重由0.1降至0.025的方案开发期MAE最低，为162.03 min，仍高于原方案的161.65 min。该候选在8—10月的MAE为168.70 min。按下单日配对重抽样，误差改善量的中央95%范围为−0.44至0.18 min。进一步削弱长尾记录未见稳定收益。')
para('5.2　窗口两端的校准','22Heading2')
para('统一校准使用上下界偏差的较大值估计扩展量。为控制两端漏报，另对下界高于实测值、上界低于实测值的有向偏差分别取第90百分位数，并将扩展量截断至非负。采用目标覆盖率80%下的区间评分[3]，即窗口宽度加上十倍越界距离，区间内距离记为零。分侧校准在开发期的评分为16.70 h，略低于统一校准的16.75 h。')
exp=json.loads(Path('private/robustness.json').read_text(encoding='utf8'))
def window_row(name,m):
    n=m['n'];late=round(n*m['late']);inside=round(n*m['hit'])
    return [name,n-inside-late,inside,late,f"{m['width']:.2f}",f"{m['score']:.2f}"]
table('表3　两种告知窗口在相同回测订单上的表现',[['校准方式','早于下界','窗口内','晚于上界','均宽（h）','评分（h）']]+[window_row(k,m) for k,m in exp['laterWindows'].items()])
para('分侧校准使晚于上界的记录从210条降至169条，但早于下界的记录从92条增至156条。平均窗口增加13.3 min，总覆盖率由82.2%降至80.9%。若寄件人需要提前到场，过晚的下界可能使其错过揽收。故页面默认采用统一校准，保留分侧方案供客服比较。')
para('5.3　品牌、区域与网点整体留出','22Heading2')
para('依次以4个品牌、10个区域和49个网点为单位，将待评估组的全部记录从相似历史池、树模型训练集和校准集中移除，以剩余记录逐月重新拟合并预测被移除组。每个维度的汇总均覆盖同一批1 698条记录。对照采用其余组月初前完成订单的下单小时中位数。各组沿用相同的经验参数，因此该实验衡量既有方法对历史缺失的敏感性。')
p=para('','41Figure');p.alignment=1;p.add_run().add_picture('private/transfer.png',width=Cm(14));p.paragraph_format.keep_with_next=True
para('图2　逐品牌留出前后的平均绝对误差。两点对应同一品牌的相同回测记录。','42FigureCaption')
para('区域整体留出时，融合方法与小时基线的MAE分别为240.85和307.46 min。品牌整体留出时，两者分别为350.50和341.65 min，融合窗口仅覆盖53.1%的样本。B002的误差增至468.35 min，提示该品牌对自有历史较为敏感。新品牌接入时宜先积累履约记录，同时观察小时基线和融合预测的误差，达到业务约定的覆盖水平后再对外告知。')
para('逐网点留出时，融合方法的MAE为243.32 min，低于小时基线的312.11 min，窗口覆盖率为74.8%。网点编号仅用于划分留出组。由于同一区域或同一地址可能由其他网点服务，该试验并未排除所有邻近线路的历史信息。')
holdout=Path('private/address_holdout.json')
if holdout.exists():
    strict=json.loads(holdout.read_text(encoding='utf8'))
    summary=strict['total']
    assert summary['rows']==len(a) and abs(summary['standard']-st.mean(abs(r['y']-r['下单']) for r in a))<1e-6
    para('5.4　逐地址排除同址记录','22Heading2')
    para(f"对回测期的{summary['addresses']}个地址键逐一重训。每次仅预测被留出的地址。即使在该地址早期订单已取件之后，后续订单仍然无法使用同址历史。保留原方案下的新老地址标签，以便对同一批订单配对比较。")
    table('表4　移除全部同址记录的配对比较（误差单位为min）',[['分组','记录数','常规MAE','留出MAE','变化量','留出覆盖率']]+[[label,r['rows'],f"{r['standard']:.1f}",f"{r['excluded']:.1f}",f"{r['delta']:+.1f}",f"{r['covered']:.1%}"] for label,r in [('全部',summary),*strict['by_status'].items()]])
    low,high=strict['delta95']
    para(f"按行计算，移除同址历史后的平均绝对误差变化为{summary['delta']:+.2f} min。若先对同一地址的订单取均值，再对不同地址等权平均，变化量为{strict['equal_key_delta']:+.2f} min。按地址整组重抽样5 000次，按行计算的变化量中央95%范围为{low:.2f}至{high:.2f} min。按行计的变化更大，表明高频地址对整体改善贡献较多。对每个地址均承诺相同幅度的改善缺少依据。")
head('6　从跨日风险到运营处置')
para('16时下单的97条记录中37.1%跨日，17时的220条中该比例为91.8%。按两个时段合计的品牌份额重新加权后，两者分别为53.6%和91.1%。进一步仅保留两个时段均有订单的品牌和区组合，共256条，比例分别为48.1%和89.5%。时段差异不能完全由品牌构成解释，观察结果亦不足以认定存在统一截单制度。')
para('为检验时段分界引起的跳变，固定10月20日可见的1 116个品牌与地址组合，将下单时刻由16时59分改至17时整，分别计算预计上门时刻。384个组合的时刻变化超过1 h，其中119个组合的预计日期发生变化。两次试算共用同一历史池，差异来自模型规则。')
para('在开发期分别以2、5、10、15 min为过渡半宽，对分界两侧的权重作三次平滑插值。先要求变化超过1 h的组合数至少减半，再以开发期MAE选取5 min方案。10月模拟中的大幅跳变从384组降到93组，日期变化从119组降到10组。但分界前后15 min内的90条回测记录中，MAE由143.59升至145.61 min。因此保留原估计，并在相邻时刻试算的预计日期不一致或最大时差超过1 h时，提示客服核实末班。')
para('18时组的146条记录仅有67.1%落入窗口，18条早于下界、30条晚于上界。建议客服在傍晚先核实当日末班，再告知预计日期。对提前样本核对是否存在集中扫码或临时加班，对晚到样本核对积压与改约记录。网点月初前一周完成至少九单的65条记录中，23.1%晚于上界，五至八单组该比例为9.7%。可先在前一组试行末班前复核，以同星期、相近单量的网点作对照，跟踪晚到率、窗口宽度和新增工时。')
para('在系统中选择傍晚16—18时、晚于上界并按网点分组，可定位这一时段的核查记录。为避免将高业务量误解为低效率，同时展示异常笔数和组内占比。按近周完成量分组时，零单、1—4单、5—8单、9单及以上各有560、764、309、65条记录。相应晚于上界比例为9.6%、14.5%、9.7%和23.1%，负荷与晚到未呈单调关系。')
head('7　结论与使用边界')
para('相似时刻和同址记录提供了下单当时可获得的时效依据。系统通过单文件网页复现检索、树推理和区间校准，可由个案回查同组误差与特征贡献。当前样本未记录实际班次、预约或派单时刻，平台依据《国务院办公厅关于2026年部分节假日安排的通知》[4]另设调休分层，该日历无法替代网点班表。后续宜以新增月份检验傍晚窗口校准，并在新增网点核验跨区迁移能力。')
para('赛题数据仅限授权竞赛使用。加密标识仅作类别统计，禁止解密或关联个人。离线文件内的编号与时刻组合仍具关联风险，外部展示应合并小样本并隐藏明细。')
para('复现说明','61Declarations')
para('实验在Windows环境下完成，使用Python 3.10、pandas 2.3.3、NumPy 1.26.4与CatBoost 1.2.8，随机种子为19。原始工作簿首表保留赛题十列及原列名。按requirements.txt安装依赖后运行pickup.py，依次生成数据审计、滚动预测、模型对照、迁移检验、校准实验和离线网页。完整复算需要授权工作簿。')
para('独立运行transfer.py可复核图2，运行robustness.py可复核表3。运行validate_mix.py复核融合权重。逐地址重训和分界敏感性检验分别使用address_holdout.py、boundary.py。单元测试检查时间边界、字段隔离和分组守恒。另在安装Playwright和Edge后执行check_static.py，断网打开网页，依次校验主模型点预测、窗口端点、分侧区间判定和各页交互。')
para('使用check_matrix.py对全部1 051个地址键、4个品牌及5个选定时刻进行交叉试算，另测12个日期下的区域冷启动及输入边界。24 380种条件下，离线页和Python点估计及标准窗口端点最大差值小于百万分之一分钟。该项只验证实现一致性，不能替代真实履约误差检验。')
para('参考文献','71References')
for ref in [
 '[1] Prokhorenkova L, Gusev G, Vorobev A, et al. CatBoost: unbiased boosting with categorical features. Advances in Neural Information Processing Systems, 2018, 31.',
 '[2] Lundberg S M, Lee S I. A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems, 2017, 30.',
 '[3] Gneiting T, Raftery A E. Strictly proper scoring rules, prediction, and estimation. Journal of the American Statistical Association, 2007, 102(477), 359–378.',
 '[4] 国务院办公厅. 关于2026年部分节假日安排的通知. 国办发明电〔2025〕7号, 2025.']:
    para(ref,'72ReferenceList')
doc.core_properties.author=''
doc.core_properties.title='揽时：快递上门揽件时间预测'
doc.core_properties.last_modified_by=''
doc.save('揽时研究报告.docx')

