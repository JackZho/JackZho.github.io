from pathlib import Path
def read(path):return Path(path).read_text(encoding='utf-8-sig')
def save(path,s):Path(path).write_text(s,encoding='utf8')
s=read('board.html')
tools=s[s.index('<div class="tools">'):s.index('</header>')]
s=s.replace(tools,'').replace('</aside>',tools+'</aside>').replace('项目报告','使用说明')
save('board.html',s)
s=read('workbench.js')
s=s[:s.index('const pages=')]+"""const pages={service:'上门预测',clock:'场景试算',orders:'订单回放',home:'数据总览',records:'历史明细',audit:'数据治理',factor:'业务因子',lab:'模型验证',location:'网点诊断',decision:'运力决策',increment:'增量更新',manual:'使用与合规'};
// Child views keep their own controls and history. The primary navigation stays task-based.
const sections={service:['service','clock'],orders:['orders'],home:['home','records','audit','factor','lab'],location:['location','decision'],increment:['increment']};
const parentOf=key=>Object.keys(sections).find(k=>sections[k].includes(key));
const captions={service:'单票预测',home:'履约概况',location:'网点排查'};
$('nav').innerHTML=Object.keys(sections).map(k=>`<button data-go="${k}">${icon(k)}${pages[k]}</button>`).join('');
"""+s[s.index("$('mode').innerHTML"):]
s=s.replace("textContent='使用与合规'","textContent='说明与合规'")
s=s[:s.index("  $('crumb').innerHTML")]+"""  const section=parentOf(view), children=sections[section]||[];
  const parent=section||view;
  const back=trail.length?`<button id="backView" title="返回${pages[trail.at(-1).view]}" aria-label="返回上一页">←</button>`:'';
  const secondary=children.length>1?`<div class="subnav" role="group" aria-label="${pages[parent]}功能">${children.map(k=>`<button data-go="${k}" aria-pressed="${view===k}">${captions[k]||pages[k]}</button>`).join('')}</div>`:'';
  all('nav button').forEach(b=>{
    const on=b.dataset.go===section;
    b.classList.toggle('active',on);
    if(on)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')
  });
  $('main').dataset.view=view;
  $('main').innerHTML=`<div class="head"><div class="sectionTitle">${back}<h1>${pages[parent]}</h1>${secondary}</div>${withMonth?sw('month',[['','全部回测月'],['2026-08','8 月'],['2026-09','9 月'],['2026-10','10 月']],month):''}</div><div class="stack">${content}</div>`;
  if($('backView'))$('backView').onclick=returnView;
}
// Keep tables, forms and event handlers alive when folding supporting evidence.
function foldPanels(start,labels){
 const panels=all('main .stack > *').slice(start);
 labels.forEach((title,i)=>{
   const node=panels[i];if(!node||!title)return;
   const fold=document.createElement('details'),summary=document.createElement('summary');
   fold.className='fold';summary.textContent=title;
   node.before(fold);fold.append(summary,node)
 });
}
"""+s[s.index("const trail=[];"):]
s=s.replace('return {view,month,filters:',"return {folds:all('main details').map(d=>d.open),view,month,filters:").replace(' window.scrollTo(0,last.y);',""" all('main details').forEach((d,i)=>{if(i<last.folds.length)d.open=last.folds[i]});
 window.scrollTo(0,last.y);""")
s=s.replace('  wireTransferStudy();',"""  foldPanels(1,['历史更新与日期错判','跨公司迁移与冷启动','窗口校准和参数选择','品牌、区域、网点与地址留出','预测方法对照','窗口命中与新地址表现','重抽样与稳定性']);
  wireTransferStudy();""")
s=s.replace('  wireRiskDesk();',"""  foldPanels(1,['近周负荷分层',null,'核查工作量与排班建议']);
  wireRiskDesk();""")
s=s.replace("  reviewShift();","  foldPanels(2,['分组明细','核查工作量试算']);\n  reviewShift();",1)
s=s.replace("  if($('cancelPair'))", """  if(a.length){
    const stack=document.querySelector('main .stack');
    const charts=$('scatter').closest('.two'),records=$('orders').closest('section');
    stack.insertBefore(records,charts);
    const summary=document.createElement('button');summary.className='link';summary.id='togglePlot';
    summary.textContent='误差图表';
    records.querySelector('.paneltop').insertBefore(summary,$('sort'));
    charts.id='orderPlots';charts.hidden=true;
    summary.setAttribute('aria-controls','orderPlots');summary.setAttribute('aria-expanded','false');
    summary.onclick=()=>{
      charts.hidden=!charts.hidden;summary.setAttribute('aria-expanded',String(!charts.hidden));
      summary.textContent=charts.hidden?'误差图表':'收起图表';
      if(!charts.hidden){records.after(charts);scatter(a);charts.scrollIntoView({block:'center'})}
    }
  }
  if($('cancelPair'))""")
s=s.replace("s=>s.length,teal", "s=>s.length,teal")
s=s.replace(" 条 · 编号仅用于本次回放"," 条 · 点选查看详情").replace('点开任一记录，可查看预测窗口、实际取件时间和模型解释。','')
s=s.replace('按晚于上界的记录数排序','按晚到笔数排序').replace('仅列出不少于 10 条记录的网点。超出模型上界与违反服务承诺是两个不同的判断。','至少 10 单。晚于预测上界不等于违约。')
s=s.replace('颜色越深比例越高，仅展示前八组。空格表示没有记录。','深色代表高占比，仅展示前八组。').replace('先查晚间订单是否集中在同一班次，再排查次日首班积压。小样本比例波动较大，不能直接评价员工。','建议核对晚班及次日首班积压。')
s=s.replace('固定脱敏地址和品牌，比较同一天不同下单时间的预计揽件窗口。','').replace('同一地址，改一个小时会怎样','分时上门窗口')
save('workbench.js',s)
s=read('local.js')
s=s.replace('预计什么时候上门？','预测上门时间').replace('输入完整编号自动定位区域。新地址请选择“仅按区域”。请勿输入个人信息。','仅用编号。新地址选“仅按区域”。').replace('分侧校准 · 减少晚于上界','分侧校准').replace('标准 · 统一校准','统一校准').replace('同一地点、同一下单时间，换个品牌会怎样？','对比快递品牌')
s=s.replace('同一天，换个时间下单','下单时间对比').replace('点击一行切换。横条表示上门窗口，圆点表示预计时刻，虚线标记午夜。','横条为上门窗口，圆点为预计时刻，虚线为午夜。')
s=s.replace("const comparing=$('carrierPanel')?.open;", "const comparing=$('carrierPanel')?.open,why=$('reasons')?.open;")
s=s.replace('  <p>预计等待　${duration(x.下单)}<br>相似历史中位　${fmt(x.mid)} 分钟　·　树模型修正 ${sign(x.下单-x.mid)} 分钟</p>', '  <div class="etaFacts"><span>预计等待<b>${duration(x.下单)}</b></span><span>同址历史<b>${x.n?x.n+" 组":"新地址"}</b></span></div>')
s=s.replace("  <p>从前天及以前完成的 ${num(x.count)} 组记录中加权估计，${x.n?'同址有 '+x.n+' 组。':'未见同址履约，按已有区域与品牌信息估计。'}</p>","")
s=s.replace('分侧校准单独估计提前和晚到偏差，预计时刻保持不变。 ','分侧校准 · ').replace('窗口供预约参考，具体时间以揽件员联系为准。','以揽件员确认为准。')
s=s.replace("  $('support').innerHTML=riskTicket(day,h,brand,zone,key,x.下单)+supportView(x,brand,day,zone,h,split)+carrierComparison(day,h,brand,zone,key,split);","""  const notice=riskTicket(day,h,brand,zone,key,x.下单);
  $('support').innerHTML=carrierComparison(day,h,brand,zone,key,split)+
    `<details id="reasons" ${why?'open':''}><summary>预测依据与风险提示</summary>${notice}<p>截至前天共 ${num(x.count)} 组参照。相似中位 ${fmt(x.mid)} 分钟，树模型修正 ${sign(x.下单-x.mid)} 分钟。</p>${supportView(x,brand,day,zone,h,split)}</details>`;
  const threshold=experiment.alerts.thresholds[day.slice(0,7)]?.[1];
  if(threshold!=null&&disagreement(day,h,brand,zone,key,x.下单)>threshold){
    const alert=document.createElement('button');alert.className='checkAlert';alert.textContent='相似订单分歧较大，建议复核班次 →';
    alert.onclick=()=>{$('reasons').open=true;$('reasons').scrollIntoView({block:'start'})};
    $('svResult').querySelector('.ticket').appendChild(alert);
  }""")
s=s.replace('哪个班次最需要复核？','异常排查').replace('按符合条件的异常笔数排序。点选一行的数量，核对具体订单。','点异常笔数查看订单').replace('这次预估有多少依据？','历史参照')
s=s.replace('<p>同一批 ${a.length} 单，比较预测与实际相差多少分钟，忽略早晚方向。条越短越好。</p>','<p>${num(a.length)} 单 · 平均绝对误差（分钟），越短越好</p>')
s=s.replace('<p>按时间距离、近期程度、同区与同址关系加权','<details><summary>模型构成与长尾误差</summary><p>按时间距离、近期程度、同区与同址关系加权').replace('P90 表示约九成订单的误差不超过该值。</p>','P90 表示约九成订单的误差不超过该值。</p></details>')
save('local.js',s)
s=read('increment.js').replace('仅接收已完成的去标识化记录。日期范围为 2026-11-03 至 2026-12-31。样例与文件分开试算，切换来源前请先撤销或清空当前增量。','仅限 2026-11-03 至 12-31 已完成的匿名订单。切换来源前请清空增量。').replace('上门预测按下单日期检索新增记录。树模型和校准参数保持不变，预测改善需另外检验。未另存的更改会在刷新或关闭页面时消失。','试算只更新历史池。刷新会丢失未保存批次。')
save('increment.js',s)
s=read('dialog.js').replace('可以接着问“换成 B002 呢？”','例如“18 点前上门，最晚几点下单？”')
save('dialog.js',s)
