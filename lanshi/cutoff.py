from pathlib import Path
p=Path('local.js')
s=p.read_text(encoding='utf8')
s=s.replace(' <section class="panel prose"><h2>${num(audit.输入)}',' <section class="panel prose"><h2>${num(audit.输入)}')
s=s.replace('研发已查看回测结果。</p>${blocks}</section>`,false)','''研发已查看回测结果。</p></section>
 <section class="panel prose">${titled('同一地址，什么时候可以用作历史？','选择一个回测月，对照月初训练和逐单检索的时间边界。',sel('auditMonth',['08','09','10'].map(x=>['2026-'+x,Number(x)+' 月']),'2026-09','审计月份'))}
 <div id="auditSplit" aria-live="polite"></div></section>
 <section class="panel prose"><h2>逐项复核</h2>${blocks}</section>`,false)
 $('auditMonth').onchange=showCutoff;
 showCutoff();''')
p.write_text(s,encoding='utf8')
p=Path('check_static.py')
s=p.read_text(encoding='utf8').replace("    if k=='factor':","""    if k=='audit':
        for m,n in [('08',10),('09',44),('10',3)]:
            page.select_option('#auditMonth','2026-'+m)
            assert f'另有 {n} 笔' in page.inner_text('#auditSplit')
        page.click('#coldReview')
        assert page.evaluate("filtered().every(x=>x.月==='2026-10' && !x.历史同址) && filtered().length>0")
        page.evaluate("month=''")
    if k=='factor':""")
p.write_text(s,encoding='utf8')
