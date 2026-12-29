from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent/'private'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'揽时.html').as_uri())
    page.locator('nav [data-go=records]').click()
    assert page.locator('[data-period]').count()==8
    for m in ('03','04','10'):
        page.locator(f'[data-period="2026-{m}"]').click()
        assert page.locator('#historyRows tbody td').first.inner_text().startswith('2026-'+m)
    page.locator('nav [data-go=orders]').click()
    print(page.inner_text('#crumb'),errors)
    assert page.locator('#scatter circle').count()==1698
    for s in page.locator('#filters select').all():
        key=s.get_attribute('id')
        page.evaluate("document.querySelector('#more').open=true")
        s.select_option(index=1)
        assert page.locator('#scatter circle').count()>0
        page.locator('#'+key).select_option(index=0)

    page.locator('#orders tr').nth(3).click()
    assert '预计上门' in page.inner_text('#drawer') and not errors
    page.keyboard.press('Escape')
    page.locator('nav [data-go=service]').click()
    assert page.locator('#svResult .ticket').count()==1
    if '--online' in sys.argv:
        for day in ('2026-03-17','2026-04-13','2026-08-12','2026-10-25','2027-01-01'):
            payload={'品牌编号':page.input_value('#svBrand'),'区域编号':page.input_value('#svDistrict'),
                     '地址编号':page.input_value('#svAddr'),'t':day+' 16:45'}
            r=page.request.post('http://127.0.0.1:8765/predict',data=payload)
            assert r.ok,r.status
            result=r.json()
            wait=page.evaluate("o=>estimate(o.t.slice(0,10),'16:45',o.品牌编号,o.区域编号,o.地址编号).下单",payload)
            assert abs(wait-result['预计等待分钟'])<.051
    page.locator('nav [data-go="decision"]').click()
    assert page.locator('#riskList table').count()==1
    page.goto((root.parent/'答辩演示.html').as_uri())
    assert '{_table(' not in page.content()
    for idx in range(page.locator('.slide').count()):
        page.evaluate('idx=>{i=idx;show()}',idx)
        gap=page.evaluate("()=>s[i].querySelector('.note').getBoundingClientRect().top-s[i].querySelector('.body').getBoundingClientRect().bottom")
        assert gap>=0,(idx+1,gap)
    page.goto((root/'项目报告.html').as_uri())
    page.emulate_media(media='print')
    gaps=page.locator('main').evaluate_all("""els => els.map(e => Math.round(
        e.closest('article').querySelector('footer').getBoundingClientRect().top -
        e.getBoundingClientRect().bottom))""")
    assert min(gaps)>0, gaps
    assert not errors, errors
    page.pdf(path=str(root/'项目报告.pdf'),prefer_css_page_size=True,print_background=True)
    browser.close()

