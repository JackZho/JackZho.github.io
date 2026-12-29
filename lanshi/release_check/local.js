// All timestamps use UTC arithmetic on the supplied wall clock, independent of viewer timezone.
function estimate(day,h,brand,zone,key,seconds=0,separate=false){
  const now=Date.parse(day+'T'+h+':00Z')/1000+seconds, cut=Date.parse(day)/1000-86400;
  const m=+h.slice(0,2)*60 + +h.slice(3), edge=Math.abs(m-1020);
  const anchor=Math.min(now,pool[pool.length-1][2]+365*86400);
  const rows=[],recent=[];
  let n=0,near=0,direct=0;
  for(const [i,t,end] of pool){
    if(end>=cut)break;
    const x=archive[i],clock=Math.floor(t/60)%1440,delta=(clock-m+2160)%1440-720;
    const y=(end-t)/60,same=x.地址===key,local=x.品牌===brand&&x.区===zone;
    n+=+same;near+=+local;direct+=+(same&&x.品牌===brand);
    let w=Math.exp(-Math.abs(delta)/140-(anchor-t)/2592000)*(x.品牌===brand?1:.02)*(y>1560?.1:1);
    if(m>780&&m<1200&&(clock>=1020)!==(m>=1020))w*=.1+.2*Math.max(0,1-edge/60);
    if(local&&clock>=480&&clock<1200)recent.push(y);
    if(local&&edge<30)w*=1+30*Math.exp(-Math.abs(delta)/60)*(1-edge/30);
    rows.push({y,local,w:w*(x.区===zone?1:.06)*(same?1:.25),v:y+Math.min(1,y/480)*delta});
  }
  if(!rows.length)throw Error('最早可试算 2026-03-17');
  if(m>=480&&m<1200&&recent.slice(-5).filter(y=>y<60).length>=2)
    for(const r of rows)if(r.local&&r.y<60)r.w*=10;
  rows.sort((a,b)=>a.v-b.v);
  let total=0;
  for(const r of rows)r.c=total+=r.w;
  function quant(p){
    const j=rows.findIndex(r=>r.c>=total*p),b=rows[j],a=rows[j-1];
    return Math.max(0,a?a.v+(b.v-a.v)*(total*p-a.c)/(b.c-a.c):b.v);
  }
  const mid=quant(.5),values=[brand,zone,Math.fround(m),Math.fround(mid)];
  const model=models[day>'2026-12'?'2026-12':day.slice(0,7)];
  let tree=model?model[0]:mid;
  if(model)for(const [tests,leaf] of model[2]){
    let idx=0;
    tests.forEach(([k,b],i)=>{if(k<2?values[k]===b:values[k]>b)idx|=1<<i});
    tree+=leaf[idx];
  }
  const point=.9*mid+.1*tree,q=day>='2026-06'?model[1]:0;
  const offsets=separate&&experiment.offsets[day>'2026-12'?'2026-12':day.slice(0,7)];
  const [ql,qh]=offsets||[q,q];
  return {下单:point,lo:Math.min(point,Math.max(0,quant(.3)-ql)),hi:Math.max(point,quant(.7)+qh),n,mid,tree,count:rows.length,near,direct,share:rows.reduce((s,r)=>s+(r.local?r.w:0),0)/total};
}
function governance(){
 const blocks=memo.split(/## \d+　/).slice(1).map((text,i)=>{
   const [title,...lines]=text.trim().split('\n');
   let body='',rows=[];
   for(const l of [...lines,'']){
     if(l.startsWith('|')){rows.push(l.slice(1,-1).split('|').map(x=>esc(x.trim())));continue}
     if(rows.length){body+=table(rows[0].map(x=>x.replaceAll(' ',' ')).join(' '),rows.slice(2).map(r=>['',r]));rows=[]}
     if(l)body+='<p>'+esc(l).replaceAll('### ','').replaceAll('`','')+'</p>';
   }
   return `<details ${i===0?'open':''}><summary>${title}</summary>${body}</details>`
 }).join('');
 frame('从源表到训练样本。展开各项可复核删除依据、异常标记和每个月的历史边界。',`
 <section class="panel prose"><h2>${num(audit.输入)} 行原始记录 → ${num(audit.保留)} 行有效样本</h2>
 <p>核对十列源字段，发现缺失 ${audit.缺失} 格。下表按处理顺序列出每一步移除的记录，避免重复计数。</p>
 ${cleaningLedger()}
 <p>3—5 月积累历史，6—7 月可作开发验证，8—10 月逐月回测。树只学习月初前已完成的订单，局部历史只到前天。允许同址历史复用，另看新址表现。研发已查看回测结果。</p></section>
 <section class="panel prose">${titled('同一地址，什么时候可以用作历史？','选择一个回测月，对照月初训练和逐单检索的时间边界。',sel('auditMonth',['08','09','10'].map(x=>['2026-'+x,Number(x)+' 月']),'2026-09','审计月份'))}
 <div id="auditSplit" aria-live="polite"></div></section>
 <section class="panel prose"><h2>逐项复核</h2>${blocks}</section>`,false)
 $('auditMonth').onchange=showCutoff;
 showCutoff();
}
const factors={
 '高峰':'月初统计历史单量最高的四个小时。需求集中可能引发排队。',
 '日历':'依据《国务院办公厅关于2026年部分节假日安排的通知》，回测期标注中秋、国庆假期和两天调休上班。网点班次可能不同，小组结果仅供探索。',
 '周型':'按星期划分。比较调休与假期请切换到日历。',
 '地貌':'乡镇词可能对应较长路线。街路与住宅词仅作城区代理，不能确认真实城乡。',
 '地址状态':'历史同址提供线路线索，新址更多依赖同区记录。',
 '质量':'地址信息少可能增加联系成本，也可能使不同地点共用一个键。',
 '品牌':'不同公司揽收批次可能不同。按相同小时比较可减少时段构成干扰。',
 '区':'区级历史为冷启动提供参照，编号不对应公开地理位置。',
 '负荷':'网点月初前七天完成量代理业务规模。高单量也可能意味着运力更足。',
 '人员负荷':'快递员月初前七天完成量按类别汇总，无法观测实际在手件，仅作派单后诊断。',
 '网点状态':'新网点缺少历史，按月初是否有完成记录分组。',
 '时段':'临近收班时，下单时间相差几分钟也可能跨日。'
};
function factorsPage(){
 frame('选择一个业务假设，比较实际等待和预测误差。点击组名查看样本和逐单贡献。',`<section class="panel">
 ${sel('factor',Object.keys(factors).map(k=>[k,k]),'高峰')}<div id="comparison"></div></section>
 <section class="panel" id="tracePanel"><h2>逐单核对预测依据</h2>
 <p class="guide">可选当前月份范围内的全部 ${num(byMonth().length)} 笔回测记录，独立于上方分组。按订单编号切换，或从订单详情直接定位。</p>
 <div class="traceHeader"><button id="tracePrev">上一笔</button>
 ${sel('traceSelect',byMonth().map(x=>[String(x.id),x.序号+' · '+x.时间+' · '+x.地址]),String(byMonth()[0].id),'选择回测订单')}
 <button id="traceNext">下一笔</button></div>
 <div id="traceBody" aria-live="polite"></div></section>`);
 setupTrace();
 $('factor').onchange=()=>{
   const k=$('factor').value,g=group(byMonth(),k),max=Math.max(...g.map(([,a])=>mae(a)));
   $('comparison').innerHTML=`<p class="callout">${factors[k]}</p>`+table('分组 样本 等待中位 MAE/分钟 相对长度 早于下界 晚于上界 覆盖率',g.map(([s,a],i)=>['',[`<button data-cohort="${i}">${s}</button>`,a.length,fmt(med(a.map(x=>x.y))),fmt(mae(a)),bar(mae(a)/max),pct(mean(a,x=>+(x.y<x.lo))),pct(mean(a,x=>+(x.y>x.hi))),pct(cover(a))]]));
   const eligible=g.filter(([,a])=>a.length>=20).sort((a,b)=>mae(b[1])-mae(a[1]));
   if(eligible.length>1){
     const [hi,u]=eligible[0],[lo,v]=eligible.at(-1);
     $('comparison').insertAdjacentHTML('beforeend',`<p class="callout">在至少 20 单的组中，${hi} 的平均绝对误差比 ${lo} 高 ${fmt(mae(u)-mae(v))} 分钟。前者有 ${u.filter(x=>x.y>x.hi).length} 单晚于上界、${u.filter(x=>x.y<x.lo).length} 单早于下界。可先查${k==='质量'?'地址信息缺失和联系记录':k.includes('负荷')?'对应班次的待揽积压':'末班时间和预约改期记录'}。</p>`)
   }
   all('[data-cohort]').forEach(b=>b.onclick=()=>inspect({[k]:g[b.dataset.cohort][0]}))
 };
 $('factor').onchange()
}
function service(){
 const options=(a,k)=>[...new Set(a.map(x=>x[k]))].sort().map(x=>[x,x]);
 frame('选好寄件区域、品牌和下单时间，看看今天能否揽走。可直接修改示例，结果随输入更新。',`
 <details class="question" id="questionPanel">
 <summary>按问题试算　<span>下午四点下单，今天能来吗？</span></summary>
 <p>离线规则解析，日期沿用下方选择。“今天”指所选日期。可带一个地址编号、一个品牌和最多两个下单时间。请勿输入个人信息。</p>
 <form id="pickupAsk" class="qa"><input id="pickupQuestion" aria-label="寄件问题" autocomplete="off" maxlength="64" placeholder="A023 下午四点和五点下单分别什么时候上门？" required><button class="primary">试算</button></form>
 <div class="keys"><button data-example="这个地址下午四点下单，今天能来吗？">今天能来吗</button>
 <button data-example="A023 B001 下午四点和五点下单分别什么时候上门？">对比两个时间</button>
 <button data-example="这个地址多久上门？">按当前条件估计</button></div>
 <div id="questionAnswer" aria-live="polite"></div></details>
 <div class="dispatch"><form class="panel input" id="svForm"><h2>寄件信息</h2>
 <div class="pair"><label>快递品牌${sel('svBrand',options(archive,'品牌'),'B001')}</label><label>寄件区域${sel('svDistrict',options(archive,'区'),'R001')}</label></div>
 <div class="pair"><label>区内地址<select id="svAddr"></select></label>
 <label>跨区查编号<input id="lookup" placeholder="如 A023" maxlength="5" autocomplete="off" spellcheck="false"></label></div>
 <div class="pair"><label>下单日期<input type="date" id="svDate" value="2026-10-20" min="2026-03-17" max="2261-12-31" required></label><label>下单时刻<input type="time" id="svHour" value="16:30" required></label></div>
 <label>告知窗口<select id="windowMode"><option value="base">标准 · 统一校准</option><option value="split">分侧校准 · 减少晚于上界</option></select></label>
 <button class="primary">预计什么时候上门？ ${icon('arrow')}</button>
 <small>输入完整编号自动定位区域。新地址请选择“仅按区域”。请勿输入个人信息。</small></form>
 <section id="svResult" class="result" aria-live="polite"></section></div>
 <section class="panel" id="compare"></section>
 <section class="panel prose" id="support"></section>`,false);
 function link(){
  $('svAddr').replaceChildren(new Option('仅按区域 · 新地址',''),...options(archive.filter(r=>r.区===$('svDistrict').value),'地址').map(([s])=>new Option(s,s)));
 }
 link();$('svAddr').value='A001';
 function run(){
  const day=$('svDate').value,h=$('svHour').value,brand=$('svBrand').value,zone=$('svDistrict').value,key=$('svAddr').value;
  const comparing=$('carrierPanel')?.open;
  $('compare').innerHTML='';$('support').innerHTML='';$('questionAnswer').textContent='';
  if($('lookup').value.trim() && $('lookup').value.trim().toUpperCase()!==key){
   $('svResult').textContent='请填写已有地址编号，如 A001。找不到编号时，清空输入框后可按区域估计。';return
  }
  if(!$('svForm').checkValidity()){$('svResult').textContent='请选择有效时间，最早支持 2026-03-17。';return}
  $('windowMode').disabled=day<'2026-06';
  if($('windowMode').disabled)$('windowMode').value='base';
  const split=$('windowMode').value==='split';
  const cache=new Map();
  function score(t){
    if(!cache.has(t))cache.set(t,estimate(day,t,brand,zone,key,0,split));
    return cache.get(t)
  }
  const x=score(h),time=v=>stamp(day,h,v),point=time(x.下单),delta=timeSensitivity(h,score);
  $('svResult').innerHTML=`<div class="ticket"><small class="label">预计上门　/　${point.slice(0,5)===day.slice(5)?'当日':'跨日'}揽件</small>
  <strong>${point}</strong><div class="window">${time(x.lo)}　至　${time(x.hi)}</div>
  ${etaScale(day,h,x)}
  ${delta.sensitive?`<div class="shiftAlert">相邻时刻试算差异较大。前后 5 分钟内的样本${delta.shifted?'给出了不同的上门日期':'预计上门时刻最多相差 '+delta.range+' 分钟'}，请先确认班次。</div>`:''}
  <p>预计等待　${duration(x.下单)}<br>相似历史中位　${fmt(x.mid)} 分钟　·　树模型修正 ${sign(x.下单-x.mid)} 分钟</p>
  <p>从前天及以前完成的 ${num(x.count)} 组记录中加权估计，${x.n?'同址有 '+x.n+' 组。':'未见同址履约，按已有区域与品牌信息估计。'}</p>
  <small>${split?'分侧校准单独估计提前和晚到偏差，预计时刻保持不变。 ':''}${day>'2026-11-01'?'历史止于 11 月 2 日，远期外推未验证。':day<'2026-06'?'早期样本少，区间未经校准。':'窗口供预约参考，具体时间以揽件员联系为准。'}</small></div>`;
  $('support').innerHTML=supportView(x,brand,day,zone,h,split)+carrierComparison(day,h,brand,zone,key,split);
  if(comparing)$('carrierPanel').open=true;
  all('[data-use-brand]').forEach(b=>b.onclick=()=>{
    $('svBrand').value=b.dataset.useBrand;
    run();
    $('svResult').scrollIntoView({block:'center'})
  });
  const times=[...new Set(['09:00','14:00','16:00','17:00','18:00',h,...(delta.sensitive?delta.slots.map(t=>t.clock):[])])].sort();
  const rows=times.map(t=>[t,score(t)]),start=t=>+t.slice(0,2)*60 + +t.slice(3);
  const max=Math.max(1440,Math.ceil(Math.max(...rows.map(([t,r])=>start(t)+r.hi))/720)*720);
  const pos=m=>100*m/max;
  $('compare').innerHTML=titled('同一天，换个时间下单','点击一行切换。横条表示上门窗口，圆点表示预计时刻，虚线标记午夜。')+rows.map(([t,r])=>`<button class="timeRow ${t===h?'selected':''}" data-slot="${t}"><span>${t}</span><span class="line"><i style="left:${pos(start(t)+r.lo)}%;width:${pos(r.hi-r.lo)}%"></i><b style="left:${pos(start(t)+r.下单)}%"></b><em style="left:${pos(1440)}%"></em></span><span>${stamp(day,t,r.下单)}</span></button>`).join('')+
  `<p class="guide">客服参考　${delta.sensitive?'当前时段上门时间波动较大，需先向网点确认班次。':''}您这笔寄件预计在 ${time(x.lo)} 至 ${time(x.hi)} 上门。如到时仍未接到联系，请告知客服核实派单情况。</p>`;
  all('[data-slot]').forEach(b=>b.onclick=()=>{$('svHour').value=b.dataset.slot;run()})
 }
 $('pickupAsk').onsubmit=e=>{e.preventDefault();answerPickup()};
 $('pickupQuestion').oninput=()=>{$('questionAnswer').textContent=''};
 all('[data-example]').forEach(b=>b.onclick=()=>{$('pickupQuestion').value=b.dataset.example;answerPickup()});
 $('lookup').oninput=e=>{
   const code=e.target.value.trim().toUpperCase(),r=archive.find(x=>x.地址===code);
   if(r){$('svDistrict').value=r.区;link();$('svAddr').value=r.地址}
   if(!code)$('svAddr').value='';
   run()
 };
 $('svForm').onchange=e=>{
   if(e.target.id==='lookup')return;
   if(['svDistrict','svAddr'].includes(e.target.id))$('lookup').value='';
   if(e.target.id==='svDistrict')link();
   run()
 };
 $('svForm').onsubmit=e=>{e.preventDefault();run()};run()
}
function manual(){
 frame('评审可以只打开本文件。下面的步骤用于复算实验并重新生成交付文件。',`<section class="panel prose"><h2>离线与隐私边界</h2><p>仅限本届竞赛授权环境。页面包含可关联的编号、时间和回放记录，仍有重识别风险。请勿上传公共平台、交叉匹配身份或尝试还原密文。外部汇报只展示汇总，合并小样本，不截取订单详情。赛后依要求清理原表、网页、缓存及副本。</p>
 <p>浏览器在内存中完成预测，不写查询日志，不发网络请求。人员标识及网点地址不进入网页。A、B、R、S 分别表示地址键、品牌、区和网点。</p>
 <h2>输入字典与可用时间</h2>${table('字段 类型 编码与用途',[
 ['省、市、区','类别','与地址拼键；区参与加权及树模型'],
 ['寄件地址（脱敏）','文本','规范化、场景词、长度和同址历史'],
 ['快递品牌','类别','品牌小时基线与相似权重'],
 ['下单时间','本地时间','分钟、星期、高峰与历史截止'],
 ['网点id、快递员id','加密类别','派单后聚合中位数与单量，禁止解密'],
 ['网点地址（脱敏）','文本','核查一对多，不定位'],
 ['取件时间','本地时间','完成后才可作标签，等待为两时刻差的分钟数']
 ].map(r=>['',r]))}
 <h2>复算步骤</h2><p>Windows · Python 3.10 · 固定随机种子 19。将赛题 Excel 放在项目目录，使用原文件名及首表十列。在 PowerShell 依次执行。</p>
 <pre>python -m venv .venv
.\\.venv\\Scripts\\python -m pip install -r requirements.txt
.\\.venv\\Scripts\\python pickup.py
.\\.venv\\Scripts\\python -m unittest discover
.\\.venv\\Scripts\\python validate_mix.py</pre>
 <p>核对 private 下的审计、模型对照和根目录揽时.html。逐地址重训和论文生成另按源码包 README.md 的完整复现步骤执行。新增月份需重新训练、校准、核验日期范围及编号；当前快照不能自动获取新订单。</p></section>`,false)
}
function verdict(a){
 const tail=a.filter(x=>x.y>1440),late=a.filter(x=>x.y>x.hi),early=a.filter(x=>x.y<x.lo);
 return `<section class="panel prose"><h2>每单平均少错 ${fmt(mae(a,'基线')-mae(a))} 分钟</h2>
 <p>同一批 ${a.length} 单，比较预测与实际相差多少分钟，忽略早晚方向。条越短越好。</p>
 ${['基线','旧下单','无地址','下单'].map((k,i)=>`<div class="metricRow"><span>${['品牌 × 小时','初版树模型','去掉地址与区','局部历史＋树'][i]}</span>${bar(mae(a,k)/Math.max(...['基线','旧下单','无地址','下单'].map(j=>mae(a,j))),i===3?teal:slate)}<b>${fmt(mae(a,k))}</b></div>`).join('')}
 <p>按时间距离、近期程度、同区与同址关系加权，取相似等待中位数的 90% 与 CatBoost 估计的 10%。临近 17 时降低跨界记录权重，让模型区分当日与次日揽收。分界来自样本观察。</p>
 <p>等待超过一天的 ${tail.length} 单贡献了 ${pct(tail.reduce((s,r)=>s+r.error,0)/(mae(a)*a.length))} 的绝对误差。少数大偏差会显著抬高均方根误差。P90 表示约九成订单的误差不超过该值。</p>
 <button data-late="1">晚于上界 ${late.length} 单 →</button> <button id="early">早于下界 ${early.length} 单 →</button> <button data-go="factor">查看分组原因 →</button>
 <details><summary>为什么选择融合模型？查看全期算法对照</summary>
 ${table('方案 MAE RMSE P90',bench.point.map(r=>['',[r.name,...['mae','rmse','p90'].map(k=>fmt(r.metrics[k]))]]))}<p>在 6—7 月已完成的 778 条记录中，树权重从 10% 提高到 30%，平均绝对误差从 161.65 降至 160.77 分钟。但 8—10 月误差反升至 169.46 分钟，保留 10%。各方案采用相同回测月份，但输入和历史处理也有差异。结果支持整套方案，无法单独归因于算法。</p></details></section>`
}


// Compare the two information cutoffs without exporting new source fields.
function showCutoff(){
 const m=$('auditMonth').value,cut=m+'-01 00:00';
 const prior=archive.filter(x=>x.下单<cut),done=prior.filter(x=>x.揽件<cut);
 const known=new Set(done.map(x=>x.地址)),batch=data.filter(x=>x.月===m);
 const rows=[false,true].map(seen=>{
   const a=batch.filter(x=>known.has(x.地址)===seen);
   return [seen?'月初有同址记录':'月初无同址记录',a,a.filter(x=>x.历史同址===0),a.filter(x=>x.历史同址>0)]
 });
 const ratio=100*done.length/prior.length;
 $('auditSplit').innerHTML=`<p>${cut.slice(0,10)} 零时，过去下单 ${num(prior.length)} 笔，已完成 <b>${num(done.length)}</b> 笔。另有 <b>${prior.length-done.length}</b> 笔仍在等待，训练时排除。</p>
 <div class="auditLine" aria-hidden="true"><i style="width:${ratio}%"></i></div>
 <p class="guide">绿色为月初前已完成记录，橙色为未完成记录。训练树还须剔除缺少相似历史的记录。</p>
 ${table('月初快照 当月订单 下单时无同址 下单时有同址',rows.map(([label,all,none,some])=>['',[label,all.length,none.length,some.length]]))}
 <p>本月 ${batch.length} 笔订单中，${rows[0][1].length} 笔的地址在月初尚无完成记录。其中 ${rows[0][3].length} 笔在下单前已积累同址参照。月初已有记录的地址中，另有 ${rows[1][2].length} 笔因前一天的履约信息尚未纳入而缺少参照。</p>
 <p class="guide">例如 9 月 10 日下单时，树模型使用 9 月 1 日零点前完成的数据，局部历史可用到 9 月 8 日结束。业务因子中的新老地址按局部历史划分。两个口径都不会使用该笔订单的取件结果。</p>
 <button id="coldReview">查看本月下单时无同址历史的 ${rows[0][2].length+rows[1][2].length} 笔订单 →</button>`;
 $('coldReview').onclick=()=>{month=m;inspect({地址状态:'新地址'})};
}

function cleaningLedger(){
 const stages=[
  ['删除十列全同记录',audit.去重删除],
  ['隔离时间异常',audit.无效时间],
  ['隔离缺少品牌或行政区的记录',audit.缺核心字段],
  ['隔离空地址或占位符',audit.地址占位],
  ['隔离乱码或未知地址',audit.地址异常]
 ];
 let left=audit.输入;
 const ledger=stages.map(([stage,n])=>{
   left-=n;
   return ['', [stage,num(n),num(left),pct(left/audit.输入)]];
 });
 return `<div id="auditLedger">${table('处理顺序 本步移除 剩余记录 原表占比',ledger)}
 <p>每行只计入最先命中的剔除原因。时间无法解析 ${audit.无法解析} 行，等待非正 ${audit.非正等待} 行。可见不足四字但仍有线索的 ${audit.低信息} 行保留并标记，另保留超过 48 小时的 ${audit.超过48小时} 行。</p>
 <details><summary>字段一致性与地址解析</summary>
 ${table('核查对象 命中 处理方式',[
  ['跨省同名市',audit.跨省市名,'按省、市层级区分'],
  ['跨市同名区',audit.跨市区名,'地址键保留省市区'],
  ['一个网点对应多个品牌',audit.跨品牌网点,'核查编码复用'],
  ['一个网点对应多个地址',audit.多地址网点,'保留类别，不推断位置'],
  ['人员标识跨品牌',audit.跨品牌人员,'仅按类别汇总，不推断身份']
 ].map(r=>['',r]))}
 <p>表内同名或一对多关系只提示复核，无法核验真实行政归属。以下为合成示例。</p>
 ${table('原始文本 规范化 处理',[
 ['青禾路 ８号＊＊','青禾路8号**','街路词，可见 5 字符，含门牌'],
 ['甲＊＊','甲**','保留并标记低信息'],
 ['＊＊ ＊＊','****','隔离，防止纯占位符被误匹配'],
 ['�路＊＊','�路**','隔离，含替换符']
 ].map(r=>['',r]))}
 <p>统一全半角并去除空白后，先检查占位符、替换符和“乱码／未知”字样，再提取可见文字。脱敏后的同址也可能对应不同真实地点。</p></details></div>`;
}
function traceFeatures(x){
 const rows=[
   ['下单输入','品牌与区',x.品牌+' · '+x.区,'用于计算相似性及树估计'],
   ['下单输入','下单分钟',+x.时段*60 + +x.时间.slice(-2),'从当日零点累计'],
   ['历史参照','同址 · 所有品牌',x.历史同址+' 组 / '+fmt(x.同址原始中位),'组数 / 原始等待中位'],
   ['历史参照','同区同品牌',x.同区同品牌组数+' 组 / '+fmt(x.同区同品牌原始中位),'两组可能重叠，不可相加'],
   ['预测输入','相似中位',fmt(x.相似中位),'按时间和地点加权并校正时差'],
   ['预测结果','树估计',fmt(x.新版树),'占最终预测的 10%'],
   ['分层诊断','地址结构',x.场景+' · '+x.质量,'可见 '+x.可见长度+' 字符，遮盖 '+x.遮盖数+' 位，'+(x.门牌提示?'含':'无')+'门牌提示'],
   ['分层诊断','下单日历',x.日历+' · '+x.高峰,'星期'+('一二三四五六日'[x.星期])+'，排班未知'],
   ['派单后','网点均值 / P90',fmt(x.网点均值)+' / '+fmt(x.网点P90),'仅统计月初前完成记录'],
   ['派单后','网点近周完成量',x.网点近周量+' 单','网点与地址历史共现 '+x.网址历史+' 次'],
   ['派单后','人员历史中位',fmt(x.快递员中位),x.人员负荷+'，仅作负荷代理']
 ];
 return `<div class="traceHeader"><b>${x.序号}　${x.时间} 下单</b><button data-open="${x.id}">查看实际与贡献 →</button></div>
 <p class="callout">相似中位 ${fmt(x.相似中位)} × 90% ＋ 树估计 ${fmt(x.新版树)} × 10% ≈ <b>${fmt(x.下单)} 分钟</b>，预计 ${x.预计} 上门。</p>
 <div class="traceRows">${rows.map(([phase,key,value,why])=>`<div><small>${phase}</small><span>${key}</span><b>${value}</b><small>${why}</small></div>`).join('')}</div>
 <p class="guide">耗时均以分钟计，— 表示没有可用历史。相似池只收录前天及以前完成的订单，每个品牌、地址、下单秒组合保留最早完成的一笔。原始中位数只供比较。派单信息不参与下单预测。</p>`;
}
function setupTrace(){
 const rows=byMonth(),pick=$('traceSelect');
 const show=()=>{
   const x=rows[pick.selectedIndex];
   $('traceBody').innerHTML=traceFeatures(x);
   $('tracePrev').disabled=pick.selectedIndex===0;
   $('traceNext').disabled=pick.selectedIndex===rows.length-1;
 };
 pick.onchange=show;
 $('tracePrev').onclick=()=>{pick.selectedIndex--;show()};
 $('traceNext').onclick=()=>{pick.selectedIndex++;show()};
 show()
}

function supportView(x,brand,day,zone,h,split){
 const cutoff=day+' 00:00';
 const eligible=data.filter(r=>'2026-'+r.实际<cutoff).map(r=>split?{...r,异常:r.分侧判定}:r);
 const state=x.n?'老地址':'新地址';
 const tiers=[
  ['同品牌、同区、同地址状态',eligible.filter(r=>r.品牌===brand&&r.区===zone&&r.地址状态===state)],
  ['同品牌、同地址状态',eligible.filter(r=>r.品牌===brand&&r.地址状态===state)],
  [state,eligible.filter(r=>r.地址状态===state)],
  ['全部已完成回测',eligible]
 ];
 const matched=tiers.find(([,a])=>a.length>=30);
 const midnight=1440-(+h.slice(0,2)*60 + +h.slice(3));
 const cross=x.lo>=midnight?'窗口从次日或更晚开始，今天有寄出要求时建议先确认末班。':x.hi>=midnight?'窗口横跨午夜，请把次日揽件的可能性一并告知寄件人。':'预计窗口在当日结束，超过上界仍未取件时建议联系网点。';
 const scope=matched?matched[0]:'',a=matched?matched[1]:[];
 return `<h2>这次预估有多少依据？</h2>
 <p>${cross} 预计窗口宽 ${duration(x.hi-x.lo)}。</p>
 <div class="supportLine"><span>同址历史</span><b>${x.n} 组</b><span>同区同品牌</span><b>${x.near} 组</b></div>
 <p>${x.near?'同区同品牌记录占相似历史总权重的 '+pct(x.share)+'。':'没有同区同品牌记录，估计依赖其他区域或品牌，建议先核实。'}两类记录可能重叠。权重表示模型参考程度。</p>
 ${matched?`<p>下单日零时前，${scope}有 ${a.length} 笔已完成回测，${a.filter(r=>r.异常==='区间内').length} 笔落在当时给出的窗口内（${pct(cover(a))}），${a.filter(r=>r.异常==='超时').length} 笔晚于上界。该比例不能视作本单准时概率。</p>`:'<p>下单前可用的回测记录不足 30 笔，暂不报告分组命中率。</p>'}
 <details><summary>如何选择比较样本</summary><p>从同品牌、同区、同地址状态开始，依次放宽区域、品牌和地址状态，选取第一组达到 30 笔的记录。历史覆盖统计仅用于提示，未输入模型。下单日在观测期之外时，对照仍限既有记录。</p></details>
 <button data-go="lab">检查全期表现 →</button> <button data-go="orders">逐单核对 →</button>`
}
function transferView(){
 const totals=transfer.filter(r=>r.code==='合计');
 const line=r=>[r.dim==='区'?'区域':r.dim,r.code,r.n,fmt(r.base),fmt(r.mae),pct(r.coverage),fmt(r.width)];
 const header='留出维度 编号 样本 小时基线/分 MAE/分 覆盖率 窗宽/小时';
 return `<section class="panel prose"><h2>完全没有这家公司的历史，还能预测吗？</h2>
 <p>固定 8—10 月。依次拿掉一个品牌、区域或网点的所有历史，重新构造相似池、训练树并校准窗口，只在被拿掉的组上回测。每种维度内每笔订单计一次。</p>
 ${table(header,totals.map(r=>['',line(r)]))}
 <p>常规回测可利用本品牌和本区已有记录，平均误差 ${fmt(mae(data))} 分钟。完全留出品牌后变为 ${fmt(totals[0].mae)} 分钟。留出品牌时误差高于小时基线，覆盖也低于目标。新市场试运行时应单独跟踪覆盖率，积累本地履约数据后再决定承诺范围。</p>
 ${strictAddressView()}${stabilityPanel()}<details><summary>按品牌、区域与网点核查</summary>${table(header,transfer.filter(r=>r.code!=='合计').map(r=>['',line(r)]))}<p>小时基线取其他组在月初前完成的同小时等待中位数，无样本时使用整体中位数。网点明细只列出至少 30 条的组，合计覆盖所有回测网点。网点仅用于划分试验组，未进入模型输入。</p></details></section>`
}

function shifts(){
 return `<section class="panel prose" id="shifts">
 ${titled('哪个班次最需要复核？','按符合条件的异常笔数排序。点选一行的数量，核对具体订单。')}
 <div class="shiftControls">
 <label>分组 ${sel('shiftDim',['网点','品牌','区','时段'].map(k=>[k,k==='区'?'区域':k]),'网点')}</label>
 <label>样本范围 ${sel('shiftSpan',[['','全天'],['傍晚','16—18 时'],['其他','其他时段']],'')}</label>
 <label>关注问题 ${sel('shiftKind',[['超时','晚于上界'],['提前','早于下界'],['超过一天','等待超过 24 小时']],'超时')}</label>
 <label>组内最少单数 ${sel('shiftMin',['1','10','30','50'].map(k=>[k,k]),'10')}</label>
 </div><div id="shiftBody" aria-live="polite"></div></section>`
}
function reviewShift(){
 const k=$('shiftDim').value,span=$('shiftSpan').value,kind=$('shiftKind').value;
 const a=byMonth().filter(x=>!span||x.下单分段===span);
 const reason=kind==='超过一天'?'等待分层':'异常';
 const counts=group(a,k).filter(([,v])=>v.length>=+$('shiftMin').value)
 .map(([key,v])=>({key,v,bad:v.filter(x=>x[reason]===kind)}))
 .sort((l,r)=>r.bad.length-l.bad.length||r.v.length-l.v.length);
 const box=$('shiftBody'),top=counts[0],total=a.filter(x=>x[reason]===kind).length;
 if(!top||!top.bad.length){box.innerHTML='<p>没有符合门槛的异常记录。可降低样本门槛或切换时段。</p>';return}
 const action=kind==='超时'?'先对照末班发车时间，再查预约改期与待揽积压。':kind==='提前'?'核对提前联系记录与扫码时刻，排查预测窗口是否偏晚。':'核对跨日预约和补录情况，单独标注超过一天的原因。';
 const label=key=>k==='时段'?key+' 时':key;
 box.innerHTML=`<p><b>${label(top.key)}</b> 有 ${top.bad.length} 笔，占所选范围全部 ${total} 笔此类记录的 ${pct(top.bad.length/total)}。${action}</p>
 ${table('分组 订单 目标异常 组内占比 平均绝对误差/分 实际跨日率',counts.slice(0,8).map(({key,v,bad},i)=>['',[label(key),v.length,bad.length?`<button class="link" data-review="${i}">${bad.length} 笔 →</button>`:'0',pct(bad.length/v.length),fmt(mae(v)),pct(mean(v,x=>x.next))]]))}
 <p class="guide">最多列出八组。分母使用选定月份及时段内的全部同类异常，含未达到组内门槛的小组。傍晚按 16:00 至 18:59 下单划分。这里的批次由时间近似，实际班表未知。</p>`;
 all('[data-review]').forEach(b=>b.onclick=()=>inspect({[k]:counts[b.dataset.review].key,下单分段:span,[reason]:kind},kind==='超时'?'超出上界最多':kind==='提前'?'误差最大':'等待最久'))
}


function experimentsView(){
 const e=experiment;
 const base=e.laterWindows.统一校准,alt=e.laterWindows.分侧校准;
 const two=n=>n.toFixed(2);
 const numberLate=x=>Math.round(x.late*x.n),early=x=>Math.round((1-x.late-x.hit)*x.n);
 return `<section class="panel prose" id="experiments">
 <h2>把提前和晚到分开估计，会改变什么？</h2>
 <p>固定 8—10 月的 ${base.n} 条记录和同一批点预测。分侧校准少了 <b>${numberLate(base)-numberLate(alt)} 笔</b>晚于上界的订单，同时多了 ${early(alt)-early(base)} 笔早于下界的订单。窗口平均延长 ${fmt((alt.width-base.width)*60)} 分钟。</p>
 ${table('方案 早于下界 区间内 晚于上界 覆盖率 平均窗宽/小时',Object.entries(e.laterWindows).map(([name,r])=>['',[name,early(r),Math.round(r.hit*r.n),numberLate(r),pct(r.hit),two(r.width)]]))}
 <p>标准窗口整体命中率较高，仍为默认选项。需要降低晚到提醒频率时，可在上门预测中试用分侧校准。它分别取历史两端偏差的第 90 百分位。其他运营页面沿用标准窗口。</p>
 <details><summary>开发期如何选参数？展开 9 种点预测与 4 种区间设置</summary>
 <p>只使用 8 月前已完成的 6—7 月订单。逐项改变参数，其余保持一致。以开发期平均绝对误差筛选点预测候选，以区间评分筛选告知窗口。区间评分为窗口宽度加上越界距离的 10 倍，再按订单取平均，越低越好。</p>
 ${table('方案 调整值 开发MAE/分 回测MAE/分',Object.entries(e.dev).map(([key,r])=>['',[key,Object.values(e.options[key])[0]??'默认',two(r.mae),e.later[key]?two(e.later[key].mae):'未复测']]))}
 <p>时间带宽与对齐阈值以分钟计，衰减尺度以日计。长尾权重作用于等待超过 26 小时的历史记录。候选中最优的“${e.challenger}”仍未超过当前方案。按下单日配对重抽样 5,000 次，回测改善量的中央 95% 范围为 ${two(e.gain95[0])} 至 ${two(e.gain95[1])} 分钟，包含零。</p>
 ${table('校准方案 开发覆盖率 平均窗宽/小时 区间评分/小时',Object.entries(e.windows).map(([name,r])=>['',[name,pct(r.hit),two(r.width),two(r.score)]]))}
 </details></section>`
}

// Parse a deliberately small, local vocabulary. Never retain or echo free text.
function readPickupQuestion(text,defaults){
 const q=text.normalize('NFKC').toUpperCase().trim();
 const times=[];
 if(!q||q.length>64||/\d{7}|电话|手机|路\d|小区|门牌|\d号楼/.test(q))
   throw Error('仅使用页面里的地址编号，请勿输入真实地址或联系方式。');
 if(/明天|后天|昨天|月\d|\d[-/]\d|现在|[SR]\d+/.test(q))
   throw Error('日期和区域请在寄件信息中选择。问题里可写地址编号、品牌和下单时间。');
 const codes=q.match(/A\d+/g)||[],brands=q.match(/B\d+/g)||[];
 if(codes.length>1||brands.length>1)throw Error('一次请比较同一地址、同一品牌的两个时间。');
 const key=codes[0]??defaults.key,brand=brands[0]??defaults.brand;
 const addr=key?archive.find(r=>r.地址===key):null;
 if(key&&!addr)throw Error('未找到该地址编号，请核对编号或选择仅按区域。');
 if(!archive.some(r=>r.品牌===brand))throw Error('品牌无历史，暂无法给出可靠的上门窗口。');
 const map={'零':0,'一':1,'二':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9};
 function cn(s){
   if(!s)return 0;
   if(/^\d+$/.test(s))return Number(s);
   if(s in map)return map[s];
   if(!/^[一二三四五]?十[一二三四五六七八九]?$/.test(s))throw Error('请用 16:30 这样的时间格式。');
   const [a,b]=s.split('十');return (a?map[a]:1)*10+(b?map[b]:0)
 }
 const body=q.replace(/[AB]\d+/g,'').replace(/\s/g,'');
 let previous='';
 const rest=body.replace(/(上午|下午|晚上|中午|凌晨)?([零一二两三四五六七八九十\d]+)(?:点|时|:)(半|[零一二两三四五六七八九十\d]+分?)?/g,(raw,period,h,m)=>{
    if(raw.endsWith(':'))throw Error('请补全分钟，例如 16:30。');
    let hour=cn(h),minute=m==='半'?30:cn((m||'').replace('分',''));
    if(period)previous=period;
    if(previous&&hour>12)throw Error('请用 24 小时制，或写下午四点。');
    if(['下午','晚上'].includes(previous)&&hour<12)hour+=12;
    if(previous==='中午'&&hour<6)hour+=12;
    if(previous==='凌晨'&&hour===12)hour=0;
    if(hour>23||minute>59)throw Error('请使用有效时刻，例如 16:30。');
    times.push(pad(hour)+':'+pad(minute));return ''
 });
 if(/\d|[点时半]|上午|下午|晚上/.test(rest.replace(/时间|什么时候|准时|小时|几点|时段|时刻|耗时/g,'')))
    throw Error('时间未识别，请用 16:30 或下午四点半。');
 if(!times.length&&!/上门|揽件|多久|取件|能来|跨日|能到/.test(body))
    throw Error('可问“下午四点下单，今天能来吗？”');
 if(times.length>2)throw Error('一次最多比较两个下单时刻。');
 return {key,brand,zone:addr?.区??defaults.zone,times:times.length?[...new Set(times)]:[defaults.hour]}
}
function answerPickup(){
 const answer=$('questionAnswer'),day=$('svDate').value;
 try{
   if(!$('svForm').checkValidity())throw Error('请先在寄件信息中选择有效日期和时间。');
   const {brand,key,zone,times}=readPickupQuestion($('pickupQuestion').value,{
      brand:$('svBrand').value,key:$('svAddr').value,zone:$('svDistrict').value,hour:$('svHour').value
   });
   const split=$('windowMode').value==='split';
   const lines=times.map(h=>{
     const p=estimate(day,h,brand,zone,key,0,split),toTime=v=>stamp(day,h,v);
     const label=toTime(p.lo).slice(0,5)!==day.slice(5)?'预计需跨日':toTime(p.hi).slice(0,5)===day.slice(5)?'预计当日上门':'窗口跨越午夜';
     return `<button type="button" data-answer-time="${h}">${h} 下单</button>　${label}，预计 ${toTime(p.下单)} 到达，窗口 ${toTime(p.lo)} 至 ${toTime(p.hi)}。`
   });
   answer.innerHTML=`<p>${day}　${brand} / ${zone} / ${key||'仅按区域'}　·　${split?'分侧':'标准'}窗口</p>${lines.map(line=>'<p>'+line+'</p>').join('')}<small>点击下单时间应用到表单。${day>'2026-11-01'?'远期外推缺少验证。':day<'2026-06'?'早期窗口未校准。':''}实际安排请以网点联系为准。</small>`;
   all('[data-answer-time]').forEach(el=>el.onclick=()=>{
     $('svDistrict').value=zone;$('svDistrict').dispatchEvent(new Event('change',{bubbles:true}));
     $('svAddr').value=key;$('svBrand').value=brand;$('svHour').value=el.dataset.answerTime;
     $('svHour').dispatchEvent(new Event('change',{bubbles:true}));
     $('questionPanel').open=false;$('svResult').scrollIntoView({block:'center'});
   });
 }catch(e){answer.textContent=e.message}
}


function carrierComparison(day,hour,brand,zone,key,split){
 const reps=[...new Set(archive.map(x=>x.品牌))].sort().map(code=>{
   const r=estimate(day,hour,code,zone,key,0,split);
   return {code,...r};
 });
 const extent=Math.max(1440,Math.ceil(Math.max(...reps.map(r=>r.hi))/360)*360);
 const now=+hour.slice(0,2)*60 + +hour.slice(3),midnight=1440-now;
 const ratio=n=>100*n/extent;
 return `<details id="carrierPanel"><summary>同一地点、同一下单时间，换个品牌会怎样？</summary>
 <p>固定 ${day} ${hour} · ${zone} / ${key||'仅按区域'}。横轴从下单起算，虚线为当晚午夜。点击品牌查看对应试算。</p>
 <div class="carrierHead"><span>品牌</span><span>等待 0 至 ${extent/60} 小时</span><span>预计上门</span></div>
 ${reps.map(r=>`<button class="timeRow ${r.code===brand?'selected':''}" data-use-brand="${r.code}" aria-pressed="${r.code===brand}">
 <span>${r.code}</span><span class="line"><i style="left:${ratio(r.lo)}%;width:${ratio(r.hi-r.lo)}%"></i><b style="left:${ratio(r.下单)}%"></b><em style="left:${ratio(midnight)}%"></em></span><span>${stamp(day,hour,r.下单)}</span></button>
 <p class="brandEvidence">${stamp(day,hour,r.lo)} 至 ${stamp(day,hour,r.hi)}　·　该品牌同址 ${r.direct} 组，同区 ${r.near} 组${!r.near?'。缺同区参照，请人工核实。':!r.direct?'。缺同址参照。':''}</p>`).join('')}
 <small>模拟条件并不保证该品牌在此处提供服务。实际派单、线路和用户预约均可能不同，请结合历史支持量解读。</small></details>`
}
function strictAddressView(){
 const r=experiment.strict;
 if(!r)return '';
 const t=r.total;
 const line=(name,row)=>['',[name,num(row.rows),fmt(row.standard),fmt(row.excluded),sign(row.delta),pct(row.covered)]];
 return `<details id="strictAddress"><summary>去掉每个地址的所有历史，误差如何变化？</summary>
 <p>对 ${t.addresses} 个地址键分别重新训练。每次只预测被留出的地址，其所有记录都从训练、校准和历史检索中排除。每笔订单只回测一次。</p>
 ${table('原始分组 样本 常规MAE 留出MAE 差值 留出覆盖率',[line('全部地址',t),...Object.entries(r.by_status).map(([k,v])=>line(k,v))])}
 <p>单位为分钟。原先的新老地址按实际下单前可用历史划分。逐地址等权的误差变化为 ${sign(r.equal_key_delta)} 分钟。按地址整组重抽样 5,000 次，加权到记录的变化量中央 95% 范围为 ${fmt(r.delta95[0])} 至 ${fmt(r.delta95[1])} 分钟。</p>
 <p>按行变化大于按地址等权的变化，高频寄件地址对整体改善贡献较多。实验仍可使用同区其他地址。脱敏键不保证与真实地点一一对应。</p></details>`;
}

// Show the effect of shifting the order, keeping the carrier/address unchanged.
function timeSensitivity(h,score){
 const m=+h.slice(0,2)*60 + +h.slice(3);
 const marks=[...new Set([Math.max(0,m-5),m,Math.min(1439,m+5),...(Math.abs(m-1020)<=5?[1019,1020]:[])])].sort((a,b)=>a-b);
 const slots=marks.map(n=>{
   const clock=pad(Math.floor(n/60))+':'+pad(n%60),r=score(clock);
   return {clock,absolute:n+r.下单}
 });
 const first=Math.min(...slots.map(s=>s.absolute)),last=Math.max(...slots.map(s=>s.absolute));
 const shifted=Math.floor(first/1440)!==Math.floor(last/1440);
 const sensitive=shifted||last-first>60;
 return {sensitive,shifted,range:Math.round(last-first),slots}
}
function stabilityPanel(){
 const b=experiment.boundary;
 if(!b)return '';
 const base=b.later['0'],other=b.later[b.selected];
 return `<details id="boundaryStudy"><summary>为什么 16:59 和 17:00 的预测有时差别很大？</summary>
 <p>17 时前后的历史记录权重发生变化。当同日与次日两批等待时长相隔较远时，加权中位数可能在两批间跳动。17 时为模型参数，不代表统一截单时间。</p>
 <p>将 10 月 20 日可见的 ${num(base.combinations)} 种地址与品牌组合分别在 16:59 和 17:00 试算。下表前两列统计模拟结果，末两列为 8—10 月真实回测的误差。</p>
 ${table('方案 时刻变化超过1小时 预计日期改变 全期MAE/分 分界前后15分钟MAE/分',[['当前权重',base],['平滑过渡 ±'+b.selected+' 分钟',other]].map(([name,r])=>['',[name,r.jumps,r.crossings,r.mae.toFixed(2),r.near_mae.toFixed(2)]]))}
 <p>开发期比较 2、5、10、15 分钟四个过渡半宽，先要求跳动笔数减半，再比较平均误差。平滑后模拟日期跳动减少，但 ${base.near_n} 笔分界附近的实际回测误差上升。保留现有模型，遇到敏感时刻提示用户确认班次。</p></details>`
}

function etaScale(day,h,x){
 const night=1440-(+h.slice(0,2)*60 + +h.slice(3)),end=Math.max(1,x.hi);
 const pos=n=>100*n/end;
 const ticks=[];
 for(let t=night;t<end;t+=1440)ticks.push(`<i style="left:${pos(t)}%"></i>`);
 return `<div class="etaScale"><div class="scaleLabels"><span>下单　${h}</span><span>窗口宽 ${duration(x.hi-x.lo)}</span></div>
 <div class="etaRail" aria-hidden="true"><span style="left:${pos(x.lo)}%"></span>${ticks.join('')}<b style="left:${pos(x.下单)}%"></b></div>
 <div class="scaleLabels"><span>${day.slice(5)}${ticks.length?'　虚线为午夜':''}</span><span>上界　${stamp(day,h,x.hi)}</span></div></div>`
}
