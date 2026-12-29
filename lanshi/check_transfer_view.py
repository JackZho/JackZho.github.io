import json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
payload=json.loads((root/'transfer_plus.json').read_text(encoding='utf8'))
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(offline=True)
    page.set_default_timeout(5000)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root.parent/'揽时.html').as_uri())
    page.add_style_tag(content=(root.parent/'transfer_view.css').read_text(encoding='utf8'))
    page.add_script_tag(content=(root.parent/'transfer_view.js').read_text(encoding='utf8'))
    page.evaluate("payload=>{experiment.transferPlus=payload; go('lab'); if(!document.querySelector('#transferStudy')){$('main').insertAdjacentHTML('afterbegin',transferStudy())}wireTransferStudy()}",payload)
    for width in (1366,1024,780,650,390,320):
        page.set_viewport_size(dict(width=width,height=866))
        q=page.locator('#transferStudy')
        for r in payload['rows']:
            code=r['code']
            chip=q.locator(f'[data-company="{code}"]')
            chip.click()
            assert chip.get_attribute('aria-pressed')=='true'
            assert q.locator('.tr-bars').count()==4
            assert q.locator('.tr-line b[role="cell"]').all_inner_texts()==[f"{s['mae']:.1f}" for s in r['shots']]
            assert q.evaluate("e=>e.scrollWidth<=e.clientWidth")
            if code=='B003':assert '区间包含零' in q.inner_text()
        q.screenshot(path=str(root/f'transfer_view_{width}.png'))
        q.locator('summary').click()
        assert q.evaluate("e=>e.scrollWidth<=e.clientWidth")
        q.locator('summary').click()
        print('pass',width)
    assert not errors,errors
    browser.close()
