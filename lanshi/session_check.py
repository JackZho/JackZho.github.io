"""Exercise the delivered offline file in one long-lived tab. Report only aggregate QA data."""
from pathlib import Path
import json, time, datetime as dt
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
board=root.parent/'评审材料'/'揽时.html'
errors=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(offline=True,viewport={'width':1366,'height':860},timezone_id='Asia/Shanghai')
    page.set_default_timeout(6500)
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.on('request',lambda request: errors.append('external request') if request.url.startswith('http') else None)
    page.goto(board.as_uri())
    start=time.monotonic()
    for i in range(60):
        w,h=[(1366,860),(390,844),(1024,740),(1536,864),(1280,720),(412,915)][i%6]
        page.set_viewport_size(dict(width=w,height=h))
        page.evaluate("go('service')")
        address='A'+str(1+i*17).zfill(3)
        page.fill('#lookup',address)
        assert page.input_value('#svAddr')==address
        page.select_option('#svBrand','B00'+str(i%4+1))
        page.fill('#svDate',f'2026-{8+i%3:02}-{1+i%27:02}')
        page.fill('#svHour', ['16:59','17:00','17:01','10:00','23:59','00:00','16:00'][i%7])
        page.select_option('#windowMode','split' if i%2 else 'base')
        page.click('#svForm button')
        ticket=page.inner_text('#svResult strong')
        assert len(ticket)==11
        page.click('#support [data-go="lab"]')
        assert page.locator('#strictAddress').count()==1
        page.click('#backView')
        assert page.inner_text('#svResult strong')==ticket
        assert page.input_value('#svAddr')==address
        page.evaluate("go('location')")
        page.select_option('#shiftKind',['超时','提前','超过一天'][i%3])
        page.select_option('#shiftDim',['品牌','网点','区','时段'][i%4])
        page.locator('[data-review]').first.click()
        page.locator('tr[data-open]').first.press('Enter')
        assert page.locator('#drawer').is_visible()
        page.click('#drawer [data-trace]')
        assert page.locator('#traceBody').is_visible()
        page.evaluate("go('service')")
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        assert page.evaluate("trail.length<=16")
        assert not errors,errors
        print(json.dumps(dict(cycle=i+1,utc=dt.datetime.now(dt.timezone.utc).isoformat(),width=w,
                              nodes=page.locator('*').count(),seconds=round(time.monotonic()-start,2))),flush=True)
        if i<59:
            wait=max(0,60*(i+1)-(time.monotonic()-start))
            page.wait_for_timeout(1000*wait)
    browser.close()
    print('PASS 60 cycles',flush=True)
