'use strict';
const $=id=>document.getElementById(id), all=(s,p=document)=>[...p.querySelectorAll(s)];
const teal='#087d70', orange='#e59746', slate='#8c9eac';
const icons={
 audit:'M4 4h16v16H4zM8 12l3 3 5-6',factor:'M3 6h18M3 18h18M8 3v6M16 15v6',manual:'M12 5L3 3v16l9 2 9-2V3l-9 2v16',
 records:'M3 4h18v16H3zM3 9h18M3 14h18M10 4v16',
 home:'M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z',
 orders:'M5 3h14v18l-3-2-4 2-4-2-3 2zM9 8h6M9 12h6M9 16h3',
 location:'M12 21S4 14 4 9a8 8 0 1 1 16 0c0 5-8 12-8 12zM15 9a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 clock:'M21 12a9 9 0 1 1-9-9M12 7v6l4 2M17 3l4 4m-4 0 4-4',
 lab:'M3 3v18h18M7 16l4-6 4 2 6-8M16 4h5v5',
 service:'M4 5h16v14H4zM8 10h8M8 14h5M8 17h3M15 14l2 2 3-3',
 decision:'M4 19h16M6 16V10m5 6V5m5 11V8m3 8V6',
 file:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h4',
 expand:'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
 arrow:'M3 12h17M14 6l6 6-6 6',close:'M6 6l12 12M6 18 18 6',
 up:'M3 17l7-7 4 4 7-8M16 6h5v5', back:'M21 12H4M10 6l-6 6 6 6'
};
function icon(k){return `<svg aria-hidden="true" class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]||icons.file}"/></svg>`}
const pages={service:'上门预测',clock:'时段试算',home:'履约总览',orders:'订单回放',location:'网点诊断',decision:'运力决策',audit:'数据治理',factor:'业务因子',lab:'模型验证',records:'数据全览',manual:'复现与合规'};

$('nav').innerHTML=Object.entries(pages).map(([k,v],i)=>({0:'01　寄件',2:'02　运营',6:'03　方法与数据'}[i]?'<div class="group">'+({0:'01　寄件',2:'02　运营',6:'03　方法与数据'}[i])+'</div>':'')+`<button data-go="${k}">${icon(k)}${v}</button>`).join('');
$('mode').innerHTML='<i class="dot"></i>离线计算';
$('report').textContent='使用与合规';
$('report').onclick=e=>{e.preventDefault();go('manual')};
$('report').insertAdjacentHTML('afterbegin',icon('file'));
$('expand').innerHTML=icon('expand');
$('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
const mean=(a,f)=>a.reduce((s,x)=>s+f(x),0)/a.length;
const med=a=>{const b=a.slice().sort((x,y)=>x-y);return (b[Math.floor(b.length/2)]+b[Math.floor((b.length-1)/2)])/2};
const fmt=n=>Number.isFinite(n)?n.toFixed(1):'—',pct=n=>Number.isFinite(n)?fmt(n*100)+'%':'—';
const mae=(a,k='下单')=>mean(a,x=>Math.abs(x[k]-x.y)),cover=a=>mean(a,x=>Number(x.异常==='区间内'));
const num=n=>n.toLocaleString('en-US'),sign=n=>(n>0?'+':'')+fmt(n);
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const duration=m=>`${Math.floor(Math.round(m)/60)} 小时 ${Math.round(m)%60} 分`;
const group=(a,k)=>Object.entries(a.reduce((s,x)=>{(s[x[k]]??=[]).push(x);return s},{}));
const hours=Array.from({length:24},(_,i)=>i);
const pad=n=>String(n).padStart(2,'0'),status=x=>x==='超时'?'晚于上界':x==='提前'?'早于下界':x;
const tag=x=>`<span class="pill ${x==='超时'?'late':x==='提前'?'early':''}">${status(x)}</span>`;
const bar=(n,c=teal)=>`<span class="track"><i style="--w:${100*n}%;--c:${c}"></i></span>`;
data.forEach((r,i)=>{r.id=i;r.序号='LS'+String(i+1).padStart(4,'0');r.时段=r.时间.slice(6,8);r.day=r.时间.slice(0,5);
 r.日历=['09-20','10-10'].includes(r.day)?'调休上班':
   (r.day>='09-25'&&r.day<='09-27'||r.day>='10-01'&&r.day<='10-07')?'节假日':r.周型==='周末'?'普通周末':'普通工作日';
 r.下单分段=+r.时段>=16&&+r.时段<19?'傍晚':'其他';r.等待分层=r.y>1440?'超过一天':'一天以内';r.next=+(r.day!==r.实际.slice(0,5));r.error=Math.abs(r.下单-r.y)});
let view='service',month='',per=12,page=0,filters={},sort='下单时间',lineMode='中位等待',siteDim='网点',siteThreshold=10;
const byMonth=()=>data.filter(x=>!month||x.月===month);
const sel=(id,opts,val,placeholder)=>`<select aria-label="${placeholder||id}" id="${id}">${opts.map(([k,v])=>`<option value="${esc(k)}" ${k==val?'selected':''}>${esc(v)}</option>`).join('')}</select>`;
const sw=(key,options,value)=>`<div class="switch">${options.map(([k,v])=>`<button data-${key}="${k}" class="${k===value?'active':''}" aria-pressed="${k===value}">${v}</button>`).join('')}</div>`;
const titled=(title,sub='',action='')=>`<div class="paneltop"><div><h2>${title}</h2>${sub?`<small>${sub}</small>`:''}</div>${action}</div>`;
const legend=pairs=>`<div class="legend">${pairs.map(([c,t])=>`<span><i style="--c:${c}"></i>${t}</span>`).join('')}</div>`;
const table=(head,body)=>`<div class="scroll" tabindex="0" aria-label="数据表，窄屏可横向滚动"><table><thead><tr>${head.split(' ').map(k=>`<th>${k}</th>`).join('')}</tr></thead><tbody>${body.map(([props,td])=>`<tr ${props}>${td.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
function frame(sub,content,withMonth=true){
  $('crumb').innerHTML=trail.length?`<button id="backView" aria-label="返回上一页">← ${pages[trail.at(-1).view]}</button><span>/</span><b>${pages[view]}</b>`:`揽件运营台<span>/</span><b>${pages[view]}</b>`;
  if($('backView'))$('backView').onclick=returnView;
  all('nav button').forEach(b=>{b.classList.toggle('active',b.dataset.go===view);if(b.dataset.go===view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
  const active=document.querySelector('nav .active');
  if(active&&innerWidth<=650)$('nav').scrollLeft=active.offsetLeft-($('nav').clientWidth-active.offsetWidth)/2;
  $('main').innerHTML=`<div class="head"><div><h1>${pages[view]}</h1><p>${sub}</p></div>${withMonth?sw('month',[['','全部回测月'],['2026-08','8 月'],['2026-09','9 月'],['2026-10','10 月']],month):''}</div><div class="stack">${content}</div>`;
}
const trail=[];
function remember(){
 const saved={};
 for(const id of ['svBrand','svDistrict','svAddr','svDate','svHour','lookup','windowMode','factor','traceSelect','auditMonth','shiftDim','shiftSpan','shiftKind','shiftMin','case','date','hour','risk']){
   if($(id))saved[id]=$(id).value
 }
 return {view,month,filters:{...filters},sort,page,y:scrollY,saved}
}
function returnView(){
 const last=trail.pop(); if(!last)return;
 ({view,month,filters,sort,page}=last);
 render();
 for(const [id,value] of Object.entries(last.saved)){
   const e=$(id);if(!e)continue;
   e.value=value;
   if(id==='lookup'&&!value)continue;
   e.dispatchEvent(new Event(['risk','lookup'].includes(id)?'input':'change',{bubbles:true}))
 }
 window.scrollTo(0,last.y);
}
function go(k,keep=false){
  if(view!==k&&$('main').children.length){
    trail.push(remember());
    if(trail.length>16)trail.shift();
  }
  if(!keep&&k==='orders'){filters={};sort='下单时间';page=0}
  view=k;
  render();
  window.scrollTo(0,0);
}
function render(){
  $('tip').hidden=true;
  ({audit:governance,factor:factorsPage,manual,home,records,orders,location:sites,clock:simulate,lab,service,decision})[view]();
}
function inspect(f,sortBy='误差最大'){
  if(view!=='orders')trail.push(remember());
  if(trail.length>16)trail.shift();
  filters=f;sort=sortBy;page=0;view='orders';render();window.scrollTo(0,0);
}
function spark(series,c,i){
  let low=Math.min(...series),diff=Math.max(1,Math.max(...series)-low);
  const points=series.map((v,j)=>[j*88/(series.length-1)+1,32-(v-low)*27]);
  let path='M'+points.join(' L');
  return `<svg viewBox="0 0 93 38" aria-hidden="true"><defs><linearGradient id="l${i}" x2="0" y2="1"><stop stop-color="${c}" stop-opacity=".19"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></linearGradient></defs><path d="${path}V38H0Z" fill="url(#l${i})"/><path d="${path}" fill="none" stroke="${c}" stroke-width="1.9" stroke-linejoin="round"/><circle cx="89" cy="${points.at(-1)[1]}" r="2.6" fill="${c}"/></svg>`
}
function stats(a){
  const daily=group(a,'day').map(([,x])=>x), n=Math.min(14,daily.length);
  const groups=Array.from({length:n},(_,i)=>daily.slice(Math.floor(i*daily.length/n),Math.floor((i+1)*daily.length/n)).flat());
  const gain=1-mae(a)/mae(a,'基线');
  const list=[
    ['回测记录',num(a.length),'条',`${group(a,'网点').length} 个网点 · ${group(a,'品牌').length} 个品牌`,s=>s.length,teal],
    ['平均绝对误差',fmt(mae(a)),'分钟',`<span class="${gain>0?'good':'warn'}">较品牌时段基线 ${gain>0?'↓':'↑'} ${pct(Math.abs(gain))}</span>`,s=>mae(s),'#577d9a'],
    ['预测区间覆盖率',fmt(100*cover(a)),'%',`目标 80% · 平均宽 ${fmt(mean(a,r=>r.hi-r.lo)/60)} 小时`,cover,teal],
    ['晚于预测上界',num(a.filter(x=>x.异常==='超时').length),'条',`占样本 ${pct(mean(a,x=>+(x.异常==='超时')))}`,g=>g.filter(x=>x.异常==='超时').length,orange]
  ];
  return '<div class="stats">'+list.map(([label,v,u,detail,f,c],i)=>`<div class="metric"><label>${label}</label><div><strong>${v}</strong><em>${u}</em></div><small>${detail}</small>${n<3?'':spark(groups.map(f),c,i)}</div>`).join('')+'</div>'
}
function linePanel(){
  return `<section class="panel">${titled('各时段揽件表现','按下单小时分组 · 点击图中任一时段可查明细',sw('metric',['中位等待','平均误差'].map(x=>[x,x]),lineMode))}
  ${legend([[teal,lineMode==='中位等待'?'实际等待':'下单模型'],[orange,lineMode==='中位等待'?'预测等待':'品牌时段基线'],[slate,lineMode==='中位等待'?'单位为小时':'单位为分钟']])}
  <div id="curve" class="plot"></div><p class="guide">深色区间标出 16 时和 17 时，空白处表示没有样本。样本少于 10 条的时段请谨慎解读。</p></section>`;
}
function lineChart(a){
  const box=$('curve');if(!box)return;
  const w=box.clientWidth,h=box.clientHeight,x=i=>30+(w-46)*(i+.5)/24,step=(w-46)/24;
  const median=lineMode==='中位等待';
  const pts=hours.map(i=>{
    let v=a.filter(r=>+r.时段===i);
    return v.length?[median?med(v.map(r=>r.y))/60:mae(v),median?med(v.map(r=>r.下单))/60:mae(v,'基线'),v.length]:null
  });
  const tick=median?6:200,top=Math.ceil(Math.max(...pts.filter(Boolean).flatMap(p=>p.slice(0,2)))/tick)*tick||tick;
  const y=v=>h-25-(h-43)*v/top;
  let g=`<rect x="${x(16)-step/2}" width="${step*2}" y="10" height="${h-35}" fill="#e6f3f0"/>`;
  for(let i=0;i<=top;i+=tick)g+=`<text text-anchor="end" x="26" y="${y(i)+4}">${i}</text><path d="M32 ${y(i)}H${w-10}" stroke="#dde6e9" stroke-dasharray="4 4"/>`;
  for(const j of [1,0]){
    let points='',prev=false,col=j?orange:teal;
    pts.forEach((p,i)=>{if(p)points+=(prev?'L':'M')+x(i)+' '+y(p[j]);prev=!!p});
    g+=`<path d="${points}" fill="none" stroke="${col}" stroke-linecap="round" stroke-linejoin="round" stroke-width="${j?2:2.7}" ${j?'stroke-dasharray="5 4"':''}/>`;
    g+=pts.map((p,i)=>!p?'':`<circle cx="${x(i)}" cy="${y(p[j])}" r="${i===16||i===17?4:2.2}" fill="white" stroke="${col}" stroke-width="1.8"/>`).join('');
  }
  box.innerHTML=`<svg width="100%" height="100%">${g}${pts.map((p,i)=>(i%(w<470?4:2)?'':`<text x="${x(i)}" y="${h-5}" text-anchor="middle">${pad(i)}时</text>`)+(!p?'':`<rect class="target" data-hour="${pad(i)}" data-tip="${pad(i)} 时 · ${p[2]} 条&#10;${median?'实际 / 预测':'模型 / 基线'}　${fmt(p[0])} / ${fmt(p[1])} ${median?'小时':'分钟'}" x="${x(i)-step/2}" y="5" width="${step}" height="${h-28}" fill="transparent"/>`)).join('')}</svg>`;
}
function home(){
  const a=byMonth(),s16=a.filter(x=>x.时段==='16'),s17=a.filter(x=>x.时段==='17');
  const rank=group(a,'网点').filter(([,g])=>g.length>=10).map(([k,g])=>[k,g.filter(x=>x.异常==='超时').length,g.length]).sort((a,b)=>b[1]-a[1]||b[2]-a[2]).slice(0,5);
  frame('2026 年 · 上门揽件时间预测与实际履约对照',`<div class="hero">${$('city').innerHTML}
  <div class="label">${icon('up')} 时段观察</div><h2>17 时下单，<strong>${pct(mean(s17,x=>x.next))}</strong> 跨日揽件</h2>
  <p>16 时的跨日比例为 ${pct(mean(s16,x=>x.next))}。两个时段分别有 ${s16.length} 条和 ${s17.length} 条记录。</p>
  <button data-go="clock">对比下单时间 ${icon('arrow')}</button></div>
  ${stats(a)}
  <div class="two">${linePanel()}
  <section class="panel">${titled('网点排查','按晚于上界的记录数排序',`<button class="link" data-go="location">全部网点 ${icon('arrow')}</button>`)}
  <div class="bar sub"><span>网点编号</span><span>晚于上界 / 总量</span></div>
  ${rank.map(([k,n,total])=>`<button class="rank" data-site="${k}" data-tip="${k} · 晚于上界 ${pct(n/total)}"><strong>${k}</strong>${bar(n/Math.max(1,rank[0][1]),'#358782')}<span>${n} <small>/ ${total}</small></span></button>`).join('')}
  <div class="guide">仅列出不少于 10 条记录的网点。超出模型上界与违反服务承诺是两个不同的判断。</div></section></div>
  <section class="panel">${titled('待复核记录','按超出预测上界的时长排序 · 选择任一条查看原因',`<button class="link" data-late="1">查看明细 ${icon('arrow')}</button>`)}${orderTable(a.filter(x=>x.异常==='超时').sort((x,y)=>(y.y-y.hi)-(x.y-x.hi)).slice(0,5))}</section>`);
  lineChart(a)
}

const dimensions=['品牌','区','网点','地址','时段','异常','地址状态','网点状态','高峰','场景','负荷','质量','周型','人员负荷','地貌','日历','下单分段','等待分层'];
function orderTable(a){
  return table('记录 下单时间 品牌 网点 地址 预计上门 实际揽件 绝对误差/分 时段判定',a.map(x=>[`data-open="${x.id}" tabindex="0"`,[`<b class="good">${x.序号}</b>`,x.时间,x.品牌,x.网点,x.地址,x.预计,x.实际,fmt(x.error),tag(x.异常)]]))
}
function filtered(){
  return byMonth().filter(x=>(filters.pair==null||Math.floor(+x.时段/2)*2===filters.pair)&&dimensions.every(k=>!filters[k]||x[k]===filters[k]));
}
function orders(){
  const a=filtered();
  const controls=dimensions.map(k=>{
    const opts=[...new Set(data.map(x=>x[k]))].sort().map(x=>[x,k==='时段'?x+' 时':status(x)]);
    return `<label>${({区:'区域',高峰:'峰谷',异常:'时段判定',负荷:'网点近周量',质量:'地址质量'})[k]||k}${sel(k,[['','全部'],...opts],filters[k],k)}</label>`
  });
  if(filters.pair!=null)controls.unshift('<button id="cancelPair">'+pad(filters.pair)+' – '+pad(filters.pair+1)+' 时 ×</button>');
  const more=dimensions.slice(6).some(k=>filters[k])||$('more')?.open;
  frame('点开任一记录，可查看预测窗口、实际取件时间和模型解释。',`<section class="panel filters" id="filters">${controls.slice(0,6).join('')}<button id="clear">重置</button><details id="more" ${more?'open':''}><summary>更多条件</summary><div class="filters">${controls.slice(6).join('')}</div></details></section>`+
    (!a.length?'<section class="empty panel">没有记录同时满足这些条件，请重置筛选。</section>':stats(a)+`<div class="two even">
    <section class="panel">${titled('实际与预测对照','横轴为实际等待，纵轴为预测等待 · 单位为小时') }${legend([[teal,'区间内'],[orange,'晚于上界'],['#6585b1','早于下界'],[slate,'虚线为误差 0']])}<label class="plotSwitch"><input type="checkbox" id="zoomPlot"> 放大 24 小时内的记录</label><div id="scatter" class="plot"></div><p class="guide" id="plotTotal"></p></section>
    <section class="panel">${titled('绝对误差分布','下单预测与实际等待之差的绝对值')}<div id="hist"></div></section></div>
    <section class="panel">${titled('记录明细',`${num(a.length)} 条 · 编号仅用于本次回放`,sel('sort',['下单时间','误差最大','超出上界最多','等待最久'].map(x=>[x,x]),sort,'排序方式'))}<div id="orders"></div></section>`));
  if($('cancelPair'))$('cancelPair').onclick=()=>{delete filters.pair;page=0;orders()};
  all('#filters select').forEach(e=>e.onchange=()=>{filters[e.id]=e.value;if(e.id==='时段')delete filters.pair;page=0;orders()});
  $('clear').onclick=()=>{filters={};month='';sort='下单时间';page=0;orders()};
  if(!a.length)return;
  $('sort').onchange=e=>{sort=e.target.value;page=0;list()};
  $('zoomPlot').onchange=()=>scatter(a);
  histogram(a);scatter(a);list()
}
function histogram(a){
  const limits=[0,1,2,4,8,12,Infinity];
  $('hist').innerHTML=limits.slice(1).map((n,i)=>{
    const count=a.filter(r=>r.error>=limits[i]*60&&r.error<n*60).length;
    return `<div class="rank" style="grid-template-columns:102px 1fr 62px"><small>${limits[i]}${isFinite(n)?' – '+n+' 小时':' 小时及以上'}</small>${bar(count/a.length,i>=4?orange:teal)}<span data-tip="${count} 条">${pct(count/a.length)}</span></div>`
  }).join('')+'<p class="guide">左端点计入本组。误差中位数为 '+fmt(med(a.map(x=>x.error)))+' 分钟。</p>'
}
function scatter(a){
  const zoom=$('zoomPlot').checked;
  const top=zoom?24:(Math.ceil(Math.max(...a.map(x=>Math.max(x.y,x.下单)))/360)*6||6);
  const w=$('scatter').clientWidth,h=$('scatter').clientHeight;
  const n=a.length;
  if(zoom)a=a.filter(x=>Math.max(x.y,x.下单)<=1440);
  $('plotTotal').textContent=zoom?'图内 '+a.length+' 笔，另有 '+(n-a.length)+' 笔在坐标范围外，仍计入指标。':'共 '+n+' 笔，点越靠近虚线误差越小。';
  const X=t=>36+(w-52)*t/top,Y=t=>h-24-(h-39)*t/top;
  let g='';
  for(let i=0;i<=4;i++){
    const t=i*top/4;
    g+=`<path d="M36 ${Y(t)}H${w-16} M${X(t)} 15V${h-24}" stroke="#e0e9ea"/><text x="${X(t)}" y="${h-5}" text-anchor="middle">${t}</text><text x="30" y="${Y(t)+4}" text-anchor="end">${t}</text>`
  }
  $('scatter').innerHTML=`<svg width="100%" height="${h}">${g}<path d="M36 ${Y(0)}L${X(top)} 15" stroke="#748591" stroke-dasharray="4 4"/>${a.map(x=>`<circle data-tip="${x.序号} · 实际 ${fmt(x.y/60)} h / 预测 ${fmt(x.下单/60)} h" data-open="${x.id}" style="cursor:pointer" cx="${X(x.y/60)}" cy="${Y(x.下单/60)}" r="${a.length<100?4:2.6}" fill="${x.异常==='超时'?orange:x.异常==='提前'?'#6585b1':teal}" opacity="${a.length<100?.85:.48}"/>`).join('')}</svg>`
}
function list(){
  const a=filtered();
  const f={'误差最大':x=>x.error,'超出上界最多':x=>x.y-x.hi,'等待最久':x=>x.y}[sort];
  if(f)a.sort((x,y)=>f(y)-f(x));
  const pages=Math.ceil(a.length/per);
  page=Math.max(0,Math.min(pages-1,page));
  $('orders').innerHTML=orderTable(a.slice(page*per,(page+1)*per))+`<div class="pagination"><span>第 ${page+1} / ${pages} 页</span><button data-step="-1" ${page?'':'disabled'}>上一页</button><button data-step="1" ${page+1<pages?'':'disabled'}>下一页</button></div>`;
}
function explain(x){
  const parts=Object.entries(x.贡献值).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]));
  const segs=parts.slice(0,6),rest=parts.slice(6).reduce((n,e)=>n+e[1],0);
  if(parts.length>6)segs.push(['其余特征合计',rest]);
  let max=Math.max(...segs.map(([,v])=>Math.abs(v)),1);
  return `<div class="bar"><h3>预测为什么变长或缩短</h3><small>单位 · 分钟</small></div><p class="guide">从模型基准 ${fmt(x.底值)} 分钟出发，向右增加等待，向左减少。</p>${segs.map(([k,v])=>{
    const size=49*Math.abs(v)/max;
    return `<div class="breakdown"><span>${esc(k)}</span><div class="scale"><i style="left:${v>0?50:50-size}%;width:${size}%;background:${v>0?orange:teal}"></i></div><b>${sign(v)}</b></div>`
  }).join('')}<p class="guide">数值是模型对这次预测的分解，不代表现实中的因果关系。</p>`
}
function openOrder(id){
  const x=data[id],err=x.y-x.下单,dist=x.y>x.hi?x.y-x.hi:x.lo-x.y;
  $('drawer').innerHTML=`<div class="bar"><h2>${x.序号}　${tag(x.异常)}</h2><button aria-label="关闭" data-close>${icon('close')}</button></div>
    <div class="ticket"><small class="label">预计上门</small><strong>${x.预计}</strong><span>${x.开始} — ${x.结束}</span><p>下单　${x.时间}　　　实际　${x.实际}</p></div>
    <div class="facts">${Object.entries({'品牌 / 网点':x.品牌+' / '+x.网点,'区域 / 地址':x.区+' / '+x.地址,'预测等待':duration(x.下单),'实际等待':duration(x.y),'地址历史':x.地址状态+' · '+x.场景,'历史负荷':x.负荷}).map(([k,v])=>`<div><small>${k}</small><b>${v}</b></div>`).join('')}</div>
    <p class="subnote" style="margin-top:20px">实际比点预测${err>=0?'晚':'早'} ${fmt(Math.abs(err))} 分钟，${dist>0?status(x.异常)+' '+fmt(dist)+' 分钟。':'落在预计时段内。'}${x.异常==='超时'?'建议核对派件班次、预约时间与扫描延迟。':''}</p>
    <hr>${explain(x)}<button data-trace="${x.id}">核对历史参照与字段 →</button><hr><div class="bar"><button data-address="${x.地址}">同地址记录</button><button class="primary" data-site="${x.网点}">查看该网点</button></div>`;
  $('drawer').showModal();$('drawer').scrollTop=0
}
function sites(){
  const a=byMonth(),g=group(a,siteDim).filter(([,v])=>v.length>=siteThreshold);
  const rows=g.map(([k,v])=>({k,v,n:v.length,late:mean(v,x=>+(x.异常==='超时')),early:mean(v,x=>+(x.异常==='提前')),err:mae(v),next:mean(v,x=>x.next)})).sort((x,y)=>y.late-x.late||y.n-x.n);
  const pick=rows[0];
  frame('先定位异常集中的班次，再结合下方热图核查各组晚到比例。',`${shifts()}<section class="panel">
  ${titled('履约差异',`符合条件的分组 ${rows.length} / ${group(a,siteDim).length} · 选择数字可看分时段订单`,`<div class="row">${sw('dim',['网点','区','品牌'].map(x=>[x,x==='区'?'区域':x]),siteDim)}${sel('minimum',[1,10,30,50].map(x=>[x,'至少 '+x+' 条']),siteThreshold,'最少记录数')}</div>`)}
  <div class="scroll"><div class="heat"><small>下单小时</small>${hours.filter(k=>k%2===0).map(k=>'<div>'+pad(k)+'–'+pad(k+1)+'</div>').join('')}
  ${rows.slice(0,8).map(({k,v})=>`<button class="link" data-dive="${k}">${k}</button>`+hours.filter(i=>i%2===0).map(i=>{
    const set=v.filter(x=>+x.时段>=i&&+x.时段<i+2);
    let late=set.filter(x=>x.异常==='超时').length,rate=late/set.length;
    return set.length?`<button data-dive="${k}" data-pair="${i}" style="background:rgba(220,123,38,${.06+rate*.85});color:${rate>.87?'#321500':'#20323b'}" data-tip="${k} · ${pad(i)}–${pad(i+1)} 时&#10;晚于上界 ${late} / ${set.length} · ${pct(rate)}">${late}/${set.length}</button>`:'<button disabled>·</button>'
  }).join('')).join('')}</div></div><p class="guide">格内为晚于上界条数 / 记录数。颜色越深比例越高，仅展示前八组。空格表示没有记录。</p>
  ${pick?`<div class="subnote" style="margin-top:18px">${pick.k} 有 ${pick.n} 条记录，${pct(pick.late)} 晚于上界，${pct(pick.next)} 跨日。先查晚间订单是否集中在同一班次，再排查次日首班积压。小样本比例波动较大，不能直接评价员工。</div>`:''}
  </section><section class="panel">${titled('分组明细','按晚于上界比例降序，时长单位为分钟。超过八组可在表内滚动。')}
  ${rows.length?table('分组 样本 平均等待 中位等待 绝对误差均值 跨日比例 早于下界 晚于上界 回放',rows.map(({k,v,n,late,early,err,next})=>['',[k,n,fmt(mean(v,x=>x.y)),fmt(med(v.map(x=>x.y))),fmt(err),pct(next),pct(early),pct(late),`<button class="link" data-dive="${k}">明细</button>`]])):'没有达到门槛的分组，请降低最少记录数。'}</section>
  <section class="panel">${titled('核查工作量试算','假设达到预测上界仍未揽件时触发核查，按当前月份全部记录测算。')}
  <div class="row">每条核查耗时 <input type="range" id="cost" min="1" max="10" value="2" aria-label="核查分钟"> <b id="budget"></b></div><p class="guide">仅用于估算排班工作量。结果不包含干预效果或实际人力节省。</p></section>`);
  const heat=$('shifts').nextElementSibling;
  heat.nextElementSibling.classList.add('siteList');
  all('#shifts select').forEach(s=>s.onchange=reviewShift);
  reviewShift();
  $('minimum').onchange=e=>{siteThreshold=Number(e.target.value);sites()};
  $('cost').oninput=()=>{let n=a.filter(x=>x.异常==='超时').length;$('budget').textContent=$('cost').value+' 分钟 × '+n+' 条 = '+duration(n*Number($('cost').value))};
  $('cost').oninput()
}
function lab(){
  const a=byMonth();
  const records=['小时基线','基线','旧下单','无地址','派单','下单'].map((k,i)=>{
    const e=a.map(x=>Math.abs(x[k]-x.y)).sort((u,v)=>u-v),d=mae(a,k),diff=mae(a,'基线')-d;
    return [k==='下单'?'class="mark"':'',[['下单小时中位数','品牌 × 小时','初版下单模型','移除地址特征','派单对照','下单模型'][i],fmt(d),fmt(Math.sqrt(mean(e,x=>x*x))),fmt(med(e)),fmt(e[Math.ceil(.9*e.length)-1]),i===1?'—':sign(diff)]]
  });
  const b=bootstrap;
  frame('逐月向前验证 · 每次回测只使用预测时已经可见的信息。',`${verdict(a)}${experimentsView()}${transferView()}
  <section class="panel">${titled('预测对照','单位为分钟 · 最后一列是品牌时段基线减去该方法的平均绝对误差，正数表示改善。')}
  ${table('方法 平均绝对误差 均方根误差 绝对误差中位数 绝对误差P90 改善',records)}
  <p class="guide">P90 采用最近秩。派单对照假定网点与快递员已知，因缺少实际派单时间，仅供条件对照。</p></section>
  <div class="two even"><section class="panel">${titled('窗口宽度与命中','目标为覆盖 80% 的实际等待时长。')}
  ${table('窗口 覆盖率 平均宽度/小时 晚于上界',[[ '初版','旧下界','旧上界'],['本版','lo','hi']].map(([k,l,h])=>['',[k,pct(mean(a,x=>+(x.y>=x[l]&&x.y<=x[h]))),fmt(mean(a,x=>(x[h]-x[l])/60)),pct(mean(a,x=>+(x.y>x[h])))]]))}
  <p class="guide">缩短窗口须同时检查覆盖率和两端漏报。跨月数据分布可能变化，下月覆盖率还需复核。</p></section>
  <section class="panel">${titled('新地址和新网点','地址参照截至前天的历史，网点参照月初历史')}
  ${table('分组 样本 基线 模型 覆盖率',['地址状态','网点状态'].flatMap(k=>group(a,k).map(([s,g])=>['',[s,g.length,fmt(mae(g,'基线')),fmt(mae(g)),pct(cover(g))]])))}</section></div>
  <section class="panel">${titled('改善有多稳定','以下统计固定使用 8 — 10 月全期 · 5,000 次配对重抽样')}
  <p class="callout">${b.days} 个下单日中，模型有 <b class="good">${b.day_wins} 天</b>的绝对误差均值低于品牌时段基线。按日重抽样，改善的 95% 区间为 <b>${fmt(b.ci_low)} 至 ${fmt(b.ci_high)} 分钟</b>。按连续七天循环抽样，该区间为 ${fmt(b.block_low)} 至 ${fmt(b.block_high)} 分钟。</p>
  <div class="subnote">按品牌、地址键和下单秒合并为 ${num(b.groups)} 个下单组，组内先求平均误差，再按组等权。此时基线为 ${fmt(b.per_group_base)} 分钟，模型为 ${fmt(b.per_group_mae)} 分钟。该分组只能近似处理同批寄件。</div>
  <p class="guide">重抽样衡量本批回放中误差差值的不确定性。选题和研发阶段已查看全部月份，不构成外部盲测。</p></section>`)
  $("early").onclick=()=>inspect({异常:"提前"})
}
function records(){
  const months=group(archive.map(r=>({...r,月:r.下单.slice(0,7)})),'月');
  frame('按下单日期查看清洗后的订单。3 — 7 月积累训练与校准历史，8 — 10 月逐月回测。',`
    <section class="panel">${titled('数据覆盖','全期 '+num(archive.length)+' 单 · 其中 '+num(data.length)+' 单进入正式回测')}
    <div class="monthGrid">${months.map(([key,rows])=>`<button data-period="${key}"><small>${+key.slice(5)} 月 · ${key<'2026-08'?'历史':'回测'}</small><b>${rows.length}</b>${bar(rows.length/Math.max(...months.map(m=>m[1].length)),key<'2026-08'?slate:teal)}</button>`).join('')}</div></section>
    <section class="panel">${titled('历史明细','实际耗时按分钟计。早期订单不展示事后补算的预测分数。','<button id="allHistory">查看全部</button>')}
    <div id="historyRows"></div></section>`,false);
  let period='',index=0;
  function show(){
    const rows=archive.filter(r=>r.下单.startsWith(period));
    const start=index*15;
    all('[data-period]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.period===period));
    $('historyRows').innerHTML=table('下单时间 品牌 区域 地址 网点 取件时间 耗时',rows.slice(start,start+15).map(r=>['',[r.下单,r.品牌,r.区,r.地址,r.网点,r.揽件,fmt(r.耗时)]]))+
      `<div class="paneltop"><small>${period||'全期'} · ${start+1} — ${Math.min(rows.length,start+15)} / ${rows.length}</small><div><button id="histPrev" ${index?'':'disabled'}>上一页</button> <button id="histNext" ${start+15>=rows.length?'disabled':''}>下一页</button></div></div>`;
    $('histPrev').onclick=()=>{index--;show()};
    $('histNext').onclick=()=>{index++;show()};
  }
  all('[data-period],#allHistory').forEach(b=>b.onclick=()=>{period=b.dataset.period||'';index=0;show()});
  show();
}

function decision(){
  const capacity=bench.capacity||{},strategies=capacity.strategies||[],top=capacity.top_sites||[];
  const late=data.filter(x=>x.异常==='超时').length;
  frame('把预测窗口转成网点排查与客服介入规则，所有数字来自历史回放。',`
    <section class="panel">${titled('运力分层','近周完成量只是负荷代理 · 不代表真实人手')}
    ${table('负荷层 记录 等待中位 模型MAE 晚于上界 覆盖率',strategies.map(x=>['',[x.load,x.rows,fmt(x.median_wait),fmt(x.mae),pct(x.late_rate),pct(x.coverage)]]))}
    <p class="guide">各档等待时长并不单调，高负荷层样本较少。先核对排班与预约记录，再决定是否增加特征。</p></section>
    <section class="panel">${titled('优先复核名单',`风险分 ≥ <b id="riskValue">70</b> 的网点 · 限样本至少 30 单的前八组，等权合成晚于上界率、跨日率与误差百分位`)}
    <div class="row">风险阈值 <input type="range" id="risk" min="50" max="95" value="70" aria-label="风险阈值"> <b id="riskCount"></b></div>
    <div id="riskList"></div></section>
    <div class="two even"><section class="panel">${titled('核查队列试算','达到上界后再等待不同时长')}
    ${table('额外等待 触发条数 每百条触发 减少条数',[0,30,60,120].map(m=>['',[m+' 分钟',data.filter(x=>x.y>x.hi+m).length,fmt(100*data.filter(x=>x.y>x.hi+m).length/data.length),late-data.filter(x=>x.y>x.hi+m).length]]))}
    <p class="guide">延后 60 分钟减少 ${late-data.filter(x=>x.y>x.hi+60).length} 条核查，但用户更晚得到主动联系。</p></section>
    <section class="panel">${titled('决策建议','按证据强度排序')}
    <p class="callout">先查高负荷且晚于上界率超过 20% 的网点；再查新地址订单的服务范围；最后才调整模型阈值。</p>
    <p class="guide">回放不估计干预效果。上线应先影子运行，再按周轮换试验，记录咨询量、改约率和投诉率。</p></section></div>`,false);
  $('risk').oninput=()=>{
    const t=Number($('risk').value),rows=top.filter(x=>x.risk_score>=t);
    $('riskValue').textContent=t;$('riskCount').textContent=rows.length+' 个网点';
    $('riskList').innerHTML=rows.length?table('网点 记录 等待中位 晚于上界 跨日率 风险分',rows.map(x=>['',[`<button class="link" data-risk-site="${x.site}">${x.site}</button>`,x.rows,fmt(x.median_wait),pct(x.late_rate),pct(x.cross_rate),fmt(x.risk_score)]])):'<p class="guide">没有达到阈值的网点。</p>'
  };
  $('risk').oninput()
}
function simulate(){
  const opts=simulations.items.map((x,i)=>[String(i),x.label]);

  frame('固定脱敏地址和品牌，比较同一天不同下单时间的预计揽件窗口。',`
    <div class="two even"><section class="panel">${titled('下单条件','浏览器离线计算，可指定分钟。')}
    <form id="sim" class="input"><label>样本地址 · 品牌 · 场景${sel('case',opts,'0')}</label>
    <label>试算日期<input type="date" value="2026-10-20" min="2026-10-01" max="2026-10-31" id="date" required></label>
    <label>下单时刻<input id="hour" type="time" value="16:00" required></label>
    <button class="primary" id="calculate">试算揽件时间 ${icon('arrow')}</button></form></section>
    <section class="result" id="eta" aria-live="polite"></section></div>
    <section class="panel">${titled('同一地址，改一个小时会怎样','点选下单时刻查看不同的估计。浅色条表示预测窗口，圆点为预计时刻。')}
    <div id="timeline"></div><div class="guide">模型根据历史样本推算，不能由此认定更改下单时间一定能缩短等待。17 时附近的变化不等于网点正式截单时间。</div></section>
    <div class="two even"><section class="panel" id="explain"></section>
    <section class="panel">${titled('客服参考','使用时应先核对预约时段和服务范围。')}<p id="reply" class="subnote"></p><hr>
    <h3>查询样本中的实际表现</h3><p class="guide">可输入地址、网点或品牌编号，可加“17时”。查询范围为 8 — 10 月。请勿输入真实地址。</p>
    <form class="qa" id="ask"><input id="query" aria-label="查询条件" maxlength="50" placeholder="例如 S001 的平均误差" required autocomplete="off"><button>查询</button></form>
    <div class="keys"><button data-query="S001 平均误差">S001 平均误差</button><button data-query="17时跨日比例">17 时跨日比例</button><button data-query="B002 多久上门">B002 多久上门</button></div><p id="answer"></p></section></div>`,false);
  $('sim').onsubmit=e=>{e.preventDefault();calculate()};
  $('ask').onsubmit=e=>{e.preventDefault();ask()};
  $('sim').onchange=()=>{if($('sim').checkValidity())calculate()};
  calculate()
}
function ask(){
  const q=$('query').value.toUpperCase().replace(/\s/g,'');
  let a=data,keys=[];
  for(let [k,c] of Object.entries({A:'地址',B:'品牌',S:'网点',R:'区'})){
    let match=q.match(new RegExp(k+'[0-9]+'));if(match){a=a.filter(x=>x[c]===match[0]);keys.push(match[0])}
  }
  let part=q.replace(/[ABSR]\d+/g,'').match(/(\d{1,2})(?:时|点)/);
  if(part){a=a.filter(x=>+x.时段===Number(part[1]));keys.push(part[1]+' 时')}
  $('answer').textContent=!keys.length?'请输入编号或小时。':!a.length?'没有匹配的历史记录。':keys.join(' / ')+' 共 '+a.length+' 条，实际等待中位数 '+duration(med(a.map(x=>x.y)))+'，跨日占 '+pct(mean(a,x=>x.next))+'，平均绝对误差 '+fmt(mae(a))+' 分钟。'+(a.length<10?'样本较少，谨慎解读。':'')
}
let request=0;
function stamp(date,h,wait){
  const t=new Date(date+'T'+h+':00Z');
  t.setUTCMinutes(t.getUTCMinutes()+Math.floor(wait));
  return t.toISOString().slice(5,16).replace('T',' ')
}
async function calculate(){
  const id=++request,idx=+$('case').value,day=$('date').value,hour=$('hour').value;
  const item=simulations.items[idx];
  let bag=item.results[day],x=bag?.[hour];
  $('calculate').disabled=true;
  try{
    if(!x){
      const [addr,brand]=item.label.split(' · '),zone=archive.find(r=>r.地址===addr).区;
      bag={};
      for(const t of [...hours.map(i=>pad(i)+':00'),hour]){
        const r=estimate(day,t,brand,zone,addr);
        bag[t]={...r,底值:r.mid,贡献值:{树模型修正:r.下单-r.mid}}
      }
      x=bag[hour]
    }
    if(id!==request||view!=='clock')return;
    const start=stamp(day,hour,x.lo),end=stamp(day,hour,x.hi),point=stamp(day,hour,x.下单);
    $('eta').innerHTML=`<div class="ticket"><small class="label">预计上门时刻 · ${item.label}</small><strong>${point}</strong><p>下单时间　${day.slice(5)} ${hour}<br>预计等待　${duration(x.下单)}<br>预计时段　${start} — ${end}</p><p><small>预测窗口宽 ${fmt((x.hi-x.lo)/60)} 小时，具体以上门联系为准。</small></p></div>`;
    $('reply').textContent=`按该地址和品牌的历史情况，预计 ${start} 至 ${end} 之间上门。若到时仍未联系您，请告知客服以便核实。`;
    $('explain').innerHTML=explain(x);
    const opts=[...new Set(['09:00','12:00','15:00','16:00','17:00','18:00','21:00',hour])].sort();
    const mins=t=>Number(t.slice(0,2))*60+Number(t.slice(3)),limit=Math.ceil(Math.max(...opts.map(t=>mins(t)+bag[t].hi))/720)*720;
    const ratio=m=>100*m/limit;
    $('timeline').innerHTML='<div class="rowHead"><span>下单</span><span>当日 00:00 起 · 虚线为午夜</span><span>预计上门</span></div>'+opts.map(t=>{
      const r=bag[t],m=mins(t);
      return `<button class="timeRow ${t===hour?'selected':''}" data-time="${t}" data-tip="${stamp(day,t,r.lo)} — ${stamp(day,t,r.hi)}"><span>${t}</span><span class="line"><i style="left:${ratio(m+r.lo)}%;width:${ratio(r.hi-r.lo)}%"></i><b style="left:${ratio(m+r.下单)}%"></b><em style="left:${ratio(1440)}%"></em></span><span>${stamp(day,t,r.下单)}</span></button>`
    }).join('')
  }catch(error){
    if(id===request&&view==='clock'){
      $('eta').textContent='未取得试算结果，请检查日期和时刻。';
      for(let k of ['timeline','reply','explain'])$(k).innerHTML=''
    }
  }finally{if(id===request&&$('calculate'))$('calculate').disabled=false}
}
document.addEventListener('click',e=>{
  let b=e.target.closest('button,[data-open],[data-hour],[data-site]');
  if(!b)return;
  let q=b.dataset;
  if($('drawer').open)$('drawer').close();
  if(q.go)go(q.go);
  if('month'in q){month=q.month;page=0;render()}
  if(q.metric){lineMode=q.metric;home()}
  if(q.dim){siteDim=q.dim;sites()}
  if(q.late)inspect({异常:'超时'},'超出上界最多');
  if(q.riskSite){month='';inspect({网点:q.riskSite})}
  if(q.site)inspect({网点:q.site},'超出上界最多');
  if(q.address)inspect({地址:q.address});
  if(q.dive)inspect({[siteDim]:q.dive,...('pair'in q?{pair:+q.pair}:{})},'超出上界最多');
  if(q.hour)inspect({时段:q.hour});
  if('open'in q)openOrder(+q.open);
  if('trace'in q){
    if(month && data[+q.trace].月!==month)month='';
    go('factor');
    $('traceSelect').value=q.trace;
    $('traceSelect').onchange();
    $('tracePanel').scrollIntoView({block:'start'});
  }
  if(q.step){page+=Number(q.step);list()}
  if(q.query){$('query').value=q.query;ask()}
  if(q.time){$('hour').value=q.time;calculate()}
  $('tip').hidden=true;
});
document.addEventListener('keydown',e=>{
  if(['Enter',' '].includes(e.key)&&e.target.matches('tr[data-open]')){e.preventDefault();openOrder(+e.target.dataset.open)}
});
$('drawer').onclick=e=>{if(e.target===$('drawer')&&e.clientX<$('drawer').getBoundingClientRect().left)$('drawer').close()};
document.addEventListener('pointermove',e=>{
  let b=e.target.closest('[data-tip]'),t=$('tip');t.hidden=!b;
  if(!b)return;
  t.textContent=b.dataset.tip;
  t.style.left=Math.min(innerWidth-t.offsetWidth-10,e.clientX+14)+'px';
  t.style.top=Math.min(innerHeight-t.offsetHeight-10,e.clientY+16)+'px'
});
window.addEventListener('scroll',()=>$('tip').hidden=true,true);
window.addEventListener('resize',()=>{if(view==='home')lineChart(byMonth());if($('scatter'))scatter(filtered())});
const initial=location.hash.slice(1);
if(pages[initial])go(initial);else render();



