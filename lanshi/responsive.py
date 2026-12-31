from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 tab=b.new_page(offline=True)
 tab.goto(Path('揽时.html').resolve().as_uri())
 for w in [320,360,390,720,768,960,1024,1280,1536]:
    tab.set_viewport_size({'width':w,'height':850})
    print(w,tab.evaluate("""()=>{const results=[];for(const k in pages){
      go(k);
      if(k==='orders')$('togglePlot').click();
      if(k==='lab')all('.fold').forEach(d=>d.open=true);
      const gap=document.body.scrollWidth-innerWidth;
      if(gap>0)results.push([k,gap]);
      if(k==='service'&&$('nav').scrollWidth>$('nav').clientWidth+1)results.push('nav scroll')
    }return results}"""))
 b.close()
