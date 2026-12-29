from pathlib import Path
def edit(name,fn):
 p=Path(name)
 p.write_text(fn(p.read_text(encoding='utf8')),encoding='utf8')
edit('board.html',lambda s:s.replace('href="项目报告.html" target="_blank"','href="#manual"').replace("connect-src 'self'","connect-src 'none'").replace('__APP__','__ENGINE__\n__APP__'))
def app(s):
 s=s[:s.index('function service()')]+s[s.index('function decision()'):]
 s=s[:s.index('const pages=')]+"""const pages={service:'上门预测',clock:'时段试算',home:'履约总览',orders:'订单回放',location:'网点诊断',decision:'运力决策',audit:'数据治理',factor:'业务因子',lab:'模型验证',records:'数据全览',manual:'复现与合规'};
const online=true;
$('nav').innerHTML=Object.entries(pages).map(([k,v],i)=>({0:'01　寄件',2:'02　运营',6:'03　方法与数据'}[i]?'<div class="group">'+({0:'01　寄件',2:'02　运营',6:'03　方法与数据'}[i])+'</div>':'')+`<button data-go="${k}">${icon(k)}${v}</button>`).join('');
$('mode').innerHTML='<i class="dot"></i>离线计算';
$('report').textContent='使用与合规';
$('report').onclick=e=>{e.preventDefault();go('manual')};
"""+s[s.index("$('report').insert"):]
 s=s.replace("let view='home'","let view='service'").replace('({home,records','({audit:governance,factor:factorsPage,manual,home,records').replace("'负荷','质量']","'负荷','质量','周型','人员负荷','地貌']")
 s=s.replace('信息。`,','信息。`,').replace('信息。\',`${stats(a)}','信息。\',`${verdict(a)}')
 s=s.replace('不构成外部盲测。</p></section>`)','不构成外部盲测。</p></section>`)\n  $("early").onclick=()=>inspect({异常:"提前"})')
 s=s[:s.index('    if(online&&')]+"""    if(!x){
      const [addr,brand]=item.label.split(' · '),zone=archive.find(r=>r.地址===addr).区;
      bag={};
      for(const t of [...hours.map(i=>pad(i)+':00'),hour]){
        const r=estimate(day,t,brand,zone,addr);
        bag[t]={...r,底值:r.mid,贡献值:{树模型修正:r.下单-r.mid}}
      }
      x=bag[hour]
    }
"""+s[s.index('    if(id!==request'):]
 return s.replace('调用本机模型','浏览器离线计算').replace('请检查本机服务或重选预设日期','请检查日期和时刻').replace("online?'浏览器离线计算，可指定分钟。':'离线模式使用预先计算的整点预测。'","'浏览器离线计算，可指定分钟。'")
edit('workbench.js',app)
edit('pickup.py',lambda s:s.replace('    build(v,full,audit,OUT,bench)','    build(v,full,audit,OUT,bench)\n    import portable\n    portable.prepare()\n    portable.publish()'))
edit('代办清单.md',lambda s:s.replace('[ ]','[x]',5))
