from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel="msedge",headless=True)
 p=b.new_page(offline=True,viewport={"width":1366,"height":830})
 p.goto(Path('private/inc-stage.html').resolve().as_uri())
 p.click('nav [data-go=increment]')
 p.click('#incExample')
 p.screenshot(path='private/inc-desktop.png',full_page=True)
 p.set_viewport_size(dict(width=390,height=844))
 p.screenshot(path='private/inc-mobile.png',full_page=True)
 b.close()
