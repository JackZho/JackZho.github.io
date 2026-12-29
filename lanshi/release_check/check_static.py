from playwright.sync_api import sync_playwright
from pickup import read, ROOT
d=read()[0]
errors=[]
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 page=b.new_page(offline=True,viewport={'width':1366,'height':830})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
 page.set_default_timeout(4000)
 qa=ROOT/'private'/'qa'
 qa.mkdir(exist_ok=True)
 page.goto((ROOT/'揽时.html').as_uri())
 page.screenshot(path='private/front.png')
 print(errors)
 for k in page.evaluate('Object.keys(pages)'):
    page.evaluate('k=>go(k)',k)
    page.screenshot(path=str(qa/(k+'.png')),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=str(qa/(k+'-mobile.png')),full_page=True)
    assert page.evaluate('document.body.scrollWidth<=390'),k
    page.set_viewport_size({'width':1366,'height':830})
    if k=='service':
        page.click('#questionPanel summary')
        page.locator('[data-example]').first.click()
        assert '16:00' in page.inner_text('#questionAnswer')
        page.fill('#pickupQuestion','A023 B001 25:60 下单')
        page.click('#pickupAsk button')
        assert '有效时刻' in page.inner_text('#questionAnswer')
        page.locator('[data-example]').nth(1).click()
        assert page.locator('[data-answer-time]').count()==2
        page.click('[data-answer-time="16:00"]')
        assert page.input_value('#svAddr')=='A023' and page.input_value('#svHour')=='16:00'
        page.fill('#lookup','A379')
        page.fill('#svHour','16:59')
        page.click('#svForm button')
        assert '上门日期' in page.inner_text('.shiftAlert')
        assert '需先向网点确认班次' in page.inner_text('#compare')
        assert page.locator('[data-slot="17:00"]').count()==1
        page.fill('#lookup','A9999')
        assert '填写已有' in page.inner_text('#svResult')
        page.fill('#lookup','a023')
        assert page.input_value('#svAddr')=='A023'
        page.click('[data-slot="17:00"]')
        assert page.input_value('#svHour')=='17:00'
        assert '同区同品牌' in page.inner_text('#support')
        initial=page.inner_text('#svResult strong')
        page.select_option('#windowMode','split')
        assert page.inner_text('#svResult strong')==initial
        assert '分侧校准' in page.inner_text('#svResult')
        page.click('#carrierPanel summary')
        assert page.locator('[data-use-brand]').count()==4
        page.click('[data-use-brand="B002"]')
        assert page.input_value('#svBrand')=='B002'
        page.click('#support [data-go="lab"]')
        assert '41 笔' in page.inner_text('#experiments')
        assert page.locator('#boundaryStudy').count()==1
        if (ROOT/'private'/'address_holdout.json').exists():
            assert page.locator('#strictAddress').count()==1
        page.click('#backView')
        assert page.input_value('#svAddr')=='A023' and page.input_value('#svHour')=='17:00'
        assert page.input_value('#windowMode')=='split'
    if k=='location':
        for kind,dim in [('超时','品牌'),('提前','区'),('超过一天','时段'),('超时','网点')]:
            page.select_option('#shiftKind',kind)
            page.select_option('#shiftDim',dim)
            page.select_option('#shiftSpan','傍晚')
            button=page.locator('[data-review]').first
            n=int(button.inner_text().split()[0])
            button.click()
            assert page.evaluate('filtered().length')==n
            assert page.evaluate("filtered().every(x=>x.下单分段==='傍晚')")
            page.click('#backView')
            assert page.input_value('#shiftKind')==kind
    if k=='orders':
        page.check('#zoomPlot')
        assert page.locator('#scatter circle').count()==page.evaluate("filtered().filter(x=>Math.max(x.y,x.下单)<=1440).length")
        page.uncheck('#zoomPlot')
        page.locator('tr[data-open]').first.focus()
        page.locator('tr[data-open]').first.press('Enter')
        assert page.locator('#drawer').is_visible(), (errors,page.evaluate('document.activeElement.tagName'))
        page.keyboard.press('Escape')
        page.evaluate("filters={品牌:'不存在'};orders()")
        assert page.locator('.empty').count()
        page.click('#clear')
    if k=='clock':
        page.fill('#hour','16:22')
        page.evaluate('calculate()')
        assert page.locator('.timeRow').count()
    if k=='audit':
        assert page.locator('#auditLedger tbody tr').count()==14
        assert 'undefined' not in page.inner_text('#auditLedger')
        for m,n in [('08',10),('09',44),('10',3)]:
            page.select_option('#auditMonth','2026-'+m)
            assert f'另有 {n} 笔' in page.inner_text('#auditSplit')
        page.click('#coldReview')
        assert page.evaluate("filtered().every(x=>x.月==='2026-10' && !x.历史同址) && filtered().length>0")
        page.evaluate("month=''")
    if k=='factor':
        assert page.locator('#traceSelect option').count()==1698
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
        for key in ['质量','地貌','负荷','日历']:
            page.select_option('#factor',key)
        page.locator('[data-cohort]').first.click()
        page.locator('tr[data-open]').first.click()
        assert page.locator('#drawer').is_visible(), (errors,page.evaluate('document.activeElement.tagName'))
        trace=page.locator('[data-trace]').get_attribute('data-trace')
        page.click('[data-trace]')
        assert page.input_value('#traceSelect')==trace
    print(k,page.locator('h1').inner_text())
 page.evaluate('go("service")')
 page.select_option('#svAddr','')
 page.fill('#svDate','2026-03-17')
 page.click('#svForm button')
 assert page.locator('.ticket').count()
 page.set_viewport_size({'width':390,'height':850})
 print('mobile width',page.evaluate('document.body.scrollWidth'))
 delta=page.evaluate("""seconds=>Math.max(...data.map((x,i)=>{
 const r=estimate('2026-'+x.day,x.时间.slice(6),x.品牌,x.区,x.地址,seconds[i]);
 const alt=estimate('2026-'+x.day,x.时间.slice(6),x.品牌,x.区,x.地址,seconds[i],true);
 const status=x.y>alt.hi?'超时':x.y<alt.lo?'提前':'区间内';
 if(status!==x.分侧判定||alt.下单!==r.下单)throw Error('alternate interval mismatch '+i);
 window.totalWidth=(window.totalWidth||0)+(alt.hi-alt.lo)/60;

 return Math.max(...['下单','lo','hi'].map(k=>Math.abs(x[k]-r[k])))
 }))""",d[d.月>='2026-08'].t.dt.second.tolist())
 assert page.evaluate("Math.abs(totalWidth/data.length-experiment.laterWindows.分侧校准.width)<1e-7")
 print(delta,errors)
 assert delta<.001 and not errors
 b.close()



