from pathlib import Path as P
def patch(name,*pairs):
 p=P(name)
 s=p.read_text(encoding='utf-8-sig')
 for x,y in pairs:
    assert x in s,x
    s=s.replace(x,y)
 p.write_text(s,encoding='utf8')
patch('workbench.js',
('diff=Math.max(1,Math.max(...series)-low)','diff=Math.max(1e-9,Math.max(...series)-low)'),
('32-(v-low)*27','32-(v-low)*27/diff'),
("return {folds:", "return {plots:$('togglePlot')?.getAttribute('aria-expanded')==='true',folds:"),
(" all('main details').forEach((d,i)=>"," if(last.plots&&$('togglePlot')?.getAttribute('aria-expanded')==='false')$('togglePlot').click();\n all('main details').forEach((d,i)=>"),
("  const a=filtered();\n  const controls", "  const a=filtered();\n  const plotting=$('togglePlot')?.getAttribute('aria-expanded')==='true';\n  const controls"),
("请重置筛选。</section>':stats(a)+`<div", "请重置筛选。</section>':`<div"),
("titled('记录明细',`${num(a.length)} 条 · 点选查看详情`","titled(`${num(a.length)} 笔订单`,`平均误差 ${fmt(mae(a))} 分钟 · 窗口命中 ${pct(cover(a))} · 晚到 ${a.filter(r=>r.异常==='超时').length} 笔`"),
("    const stack=document.querySelector('main .stack');",""),
('    stack.insertBefore(records,charts);',"    $('orders').before(charts);"),
("summary.textContent='误差图表';","summary.textContent=plotting?'收起图表':'误差图表';"),
("charts.hidden=true;","charts.hidden=!plotting;"),
("summary.setAttribute('aria-expanded','false')","summary.setAttribute('aria-expanded',String(plotting))"),
("if(!charts.hidden){records.after(charts);scatter(a);charts.scrollIntoView({block:'center'})}","if(!charts.hidden)scatter(a)"),
("  wireTransferStudy();","  const appendix=document.createElement('div');appendix.className='appendix';\n  appendix.append(...all('.stack > details.fold'));document.querySelector('.stack').append(appendix);\n  wireTransferStudy();"),
("每条核查耗时","单次核查"),
("记录数","记录数") if '记录数' in P('workbench.js').read_text(encoding='utf8') else ("网点排查","网点排查"))
patch('local.js',
('按问题试算　','按问题试算　'),
('最多列出八组。分母使用选定月份及时段内的全部同类异常，含未达到组内门槛的小组。傍晚按 16:00 至 18:59 下单划分。这里的批次由时间近似，实际班表未知。','列出前八组。占比按所选时段全部同类异常计算，含未达门槛的组。'),
('相邻时刻试算差异较大。前后 5 分钟内的样本','前后 5 分钟的试算'),
('对比快递品牌','对比快递品牌'),
('今年','今年') if '今年' in P('local.js').read_text(encoding='utf8') else ('为什么选择融合模型？查看全期算法对照','全期算法对照与选择依据'))
patch('increment.js',('当前使用基础历史。可先预览合成样例，提交后前往上门预测核对，再回到本页撤销。','尚未添加记录。可先用合成样例试算。'))
patch('evidence.js',('把预计与实际相差超过 6 小时定义为大偏差。每月用月初前已完成记录设定提醒线，按相似订单的分歧程度排序。比例用于设定历史分位数，实际提醒量随月份变化。','大偏差指误差超过 6 小时。提醒线按上月末前的历史设定，实际提醒量会变化。'),('下单时，哪些订单值得先核实？','大偏差预警'),('条形表示捕获数占全部大偏差的比例。随机值为同样工作量下的数学期望。',''))
patch('check_static.py',("    page.evaluate('k=>go(k)',k)","""    if k=='manual':
        page.click('#report')
    else:
        parent=page.evaluate('k=>parentOf(k)',k)
        page.click(f'nav [data-go="{parent}"]')
        if k!=parent:page.click(f'.subnav [data-go="{k}"]')
        assert page.locator('nav [aria-current=page]').get_attribute('data-go')==parent
    assert page.evaluate('view')==k"""))
patch('verify.py',("    print(page.inner_text('#crumb'),errors)","    print(page.inner_text('h1'),errors)\n    page.click('#togglePlot')"))

