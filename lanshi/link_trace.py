from pathlib import Path
p=Path('local.js')
s=p.read_text(encoding='utf8')
i=s.index(' <p>十列逐一核对')
j=s.index(' <p>3—5',i)
s=s[:i]+""" <p>核对十列源字段，发现缺失 ${audit.缺失} 格。下表按处理顺序列出每一步移除的记录，避免重复计数。</p>
 ${cleaningLedger()}
"""+s[j:]
i=s.index(' <section class="panel"><h2>从一笔订单')
j=s.index(" $('factor').onchange=",i)
s=s[:i]+""" <section class="panel" id="tracePanel"><h2>逐单核对预测依据</h2>
 <p class="guide">可选当前月份范围内的全部 ${num(byMonth().length)} 笔回测记录，独立于上方分组。按订单编号切换，或从订单详情直接定位。</p>
 <div class="traceHeader"><button id="tracePrev">上一笔</button>
 ${sel('traceSelect',byMonth().map(x=>[String(x.id),x.序号+' · '+x.时间+' · '+x.地址]),String(byMonth()[0].id),'选择回测订单')}
 <button id="traceNext">下一笔</button></div>
 <div id="traceBody" aria-live="polite"></div></section>`);
 setupTrace();
"""+s[j:]
p.write_text(s,encoding='utf8')
p=Path('workbench.js')
s=p.read_text(encoding='utf8').replace('<hr>${explain(x)}<hr>','<hr>${explain(x)}<button data-trace="${x.id}">核对历史参照与字段 →</button><hr>')
s=s.replace("  if('open'in q)openOrder(+q.open);","""  if('open'in q)openOrder(+q.open);
  if('trace'in q){
    if(month && data[+q.trace].月!==month)month='';
    go('factor');
    $('traceSelect').value=q.trace;
    $('traceSelect').onchange();
    $('tracePanel').scrollIntoView({block:'start'});
  }""")
p.write_text(s,encoding='utf8')
p=Path('check_static.py')
s=p.read_text(encoding='utf8').replace("        for m,n in", """        assert page.locator('#auditLedger tbody tr').count()==14
        assert 'undefined' not in page.inner_text('#auditLedger')
        for m,n in""").replace("        for key in", """        assert page.locator('#traceSelect option').count()==1698
        page.click('#traceNext')
        assert 'LS0002' in page.inner_text('#traceBody')
        page.click('#tracePrev')
        assert page.locator('#tracePrev').is_disabled()
        page.select_option('#traceSelect','1697')
        assert 'LS1698' in page.inner_text('#traceBody')
        assert page.locator('#traceNext').is_disabled()
        page.set_viewport_size({'width':390,'height':850})
        assert page.evaluate('document.body.scrollWidth<=390')
        page.set_viewport_size({'width':1366,'height':830})
        for key in""").replace("        page.keyboard.press('Escape')","""        trace=page.locator('[data-trace]').get_attribute('data-trace')
        page.click('[data-trace]')
        assert page.input_value('#traceSelect')==trace""")
p.write_text(s,encoding='utf8')
