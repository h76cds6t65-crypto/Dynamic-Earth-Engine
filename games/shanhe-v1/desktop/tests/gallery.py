"""Render all GLBs in the shipped viewer. Use a small viewport for the full sweep."""
from maps import serve
import sys
from playwright.sync_api import sync_playwright

base=serve(sys.argv[1])
with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'],
                               **({'executable_path':sys.argv[2]} if len(sys.argv)>2 else {}))
    g=browser.new_page(viewport={'width':1366,'height':768})
    errors=[]
    g.on('pageerror',lambda e:errors.append(str(e)))
    g.on('response',lambda r:errors.append(r.url) if r.status>=400 and r.url.startswith(base) else None)
    g.goto(base)
    assert g.locator('.maps a').count()==8
    if len(sys.argv)>3:g.screenshot(path=sys.argv[3]+'/home.png')
    g.locator('header a').click()
    g.wait_for_function('document.querySelectorAll("#list button").length===470')
    for area,count in dict(sea=86,iran=145,naf=173,ee=66).items():
        g.select_option('#area',area)
        g.wait_for_function("a=>document.querySelector('#stage').dataset.active?.startsWith('models/'+a+'/')",arg=area,timeout=30000)
        assert g.locator('#list button').count()==count
        g.wait_for_timeout(300)
        if area=='sea':
            if len(sys.argv)>3:g.screenshot(path=sys.argv[3]+'/gallery.png')
            g.click('#lod')
            assert g.inner_text('#lod')=='切換近景'
        print(area,count,flush=True)
    g.fill('#find','missing-test-key')
    assert g.locator('#list button').count()==0
    g.fill('#find','house_00')
    g.wait_for_function("document.querySelector('#stage').dataset.active?.endsWith('house_00.glb')")
    g.fill('#find','')
    g.select_option('#area','all')
    g.add_style_tag(content='#stage{width:160px;height:120px}')
    result=g.evaluate("""async () => {
        const entries=await (await fetch("models.json")).json();
        const buttons=[...document.querySelectorAll("#list button")], stage=document.querySelector("#stage"),status=document.querySelector("#status");
        const failed=[];
        for(const [i,entry] of entries.entries()){
            buttons[i].click();
            const start=performance.now();
            while(stage.dataset.active!==entry.file && performance.now()-start<10000 && !status.textContent.includes("無法")){
                await new Promise(r=>setTimeout(r,12));
            }
            if(stage.dataset.active!==entry.file)failed.push(entry.file);
        }
        return {total:entries.length,failed};
    }""")
    print(result,errors)
    assert result['total']==470 and not result['failed'] and not errors
    browser.close()
