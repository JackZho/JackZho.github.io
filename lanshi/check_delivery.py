from zipfile import ZipFile
from pathlib import Path
import tempfile
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory(prefix="单文件 评审 ",dir=Path(__file__).parent) as folder:
    with ZipFile('揽时评审材料.zip') as package:
        assert package.testzip() is None
        assert all(package.read(n)==(Path("评审材料")/n).read_bytes() for n in package.namelist())
        file=Path(package.extract("揽时.html",folder))
    assert len(list(Path(folder).iterdir()))==1
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        page=browser.new_page(offline=True)
        page.set_default_timeout(5000)
        errors=[]
        page.on('request',lambda r: errors.append('extra request') if r.url!=file.resolve().as_uri() and not r.url.startswith(('data:','blob:')) else None)
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(file.resolve().as_uri())
        page.evaluate("go('service')")
        page.fill('#lookup','A379')
        assert page.input_value('#svAddr')=='A379'
        page.select_option('#svBrand','B001')
        page.fill('#svDate','2026-10-20')
        for hour in ['16:59','17:00']:
            page.fill('#svHour',hour)
            page.click('#svForm button')
            ticket=page.inner_text('#svResult strong')
            assert len(ticket)==11
            print(hour,ticket)
        assert not errors,errors
        browser.close()
    print("PASS single file")
