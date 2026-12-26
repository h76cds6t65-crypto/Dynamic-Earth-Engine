"""Exercise the current map template with a verified, private page directory.

This desktop run checks the 2D overlay, projection and input. Optionally request
WebGL through software rendering. No game data or screenshots are published.
"""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright

PUBLIC = Path(__file__).resolve().parents[1]/'page'
SITE = 'http://local.test/'


def check(chromium, private, webgl=False, screenshot=None):
    errors=[]
    def files(route):
        u=urlsplit(route.request.url)
        if u.hostname!='local.test':
            return route.abort()
        name=unquote(u.path.lstrip('/'))
        root=PUBLIC if name in ('map.template.html','shell.css','shell.js','river.html',
                                 'human.html','live.js') else private
        f=(root/name).resolve()
        if not f.is_relative_to(root) or not f.is_file():
            errors.append('resource')
            return route.fulfill(status=404,body='missing')
        return route.fulfill(path=f)

    with sync_playwright() as play:
        flags=['--disable-background-networking']
        flags+=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader',
                '--ignore-gpu-blocklist'] if webgl else ['--disable-webgl','--disable-gpu']
        browser=play.chromium.launch(executable_path=chromium,args=flags)
        try:
            context=browser.new_context(viewport={'width':1280,'height':760},service_workers='block')
            context.route('**/*',files)
            page=context.new_page()
            page.set_default_timeout(150000)
            page.on('pageerror',lambda e:errors.append('page'))
            page.goto(SITE+'map.template.html',wait_until='domcontentloaded')
            page.wait_for_function('()=>!!window.Live?.book')
            assert page.evaluate('()=>__map.hist().Y.length')==101
            assert page.locator('.start9 .cs button').count()==5
            assert page.evaluate("""()=>[...document.querySelectorAll('.start9 button')].every(
               x=>x.scrollWidth<=x.clientWidth+1&&x.scrollHeight<=x.clientHeight+1)""")
            with context.expect_page(timeout=150000) as other:
                page.get_by_role('button',name='河谷水情簿',exact=True).click()
            viewer=other.value
            viewer.wait_for_selector('#map g')
            assert '合成示例' in viewer.locator('#source').inner_text()
            assert viewer.evaluate('window.opener===null')
            viewer.close()
            page.get_by_role('button',name='只看地圖',exact=True).click()
            if webgl:
                assert page.evaluate("""()=>{const e=document.querySelector('#gl'),
                 gl=e.getContext('webgl2');return !!gl&&!gl.isContextLost()&&gl.drawingBufferWidth>0}""")
            if screenshot:
                page.screenshot(path=screenshot)
            camera='()=>[__map.cam.s,__map.cam.u,__map.cam.v]'
            spot="""()=>{for(let i=0;i<573;i++){
             const a=__map.spot(i);
             if(a&&a[0]>innerWidth*.25&&a[0]<innerWidth*.72&&a[1]>innerHeight*.28
                &&a[1]<innerHeight*.64&&document.elementFromPoint(a[0],a[1])?.id==='ov')
             return [a[0],a[1],i+1]
            }return null}"""
            x,y,_=page.evaluate(spot)
            state=page.evaluate(camera)
            page.mouse.move(x,y)
            page.mouse.wheel(0,-200)
            page.wait_for_function('s=>__map.cam.s>s',arg=state[0])
            page.wait_for_timeout(1500)
            x,y,_=page.evaluate(spot)
            prev=page.evaluate(camera)
            page.mouse.move(x,y)
            page.mouse.down()
            page.mouse.move(x+55,y+18,steps=6)
            page.mouse.up()
            page.wait_for_function('p=>__map.cam.u!==p[1]||__map.cam.v!==p[2]',arg=prev)
            page.wait_for_timeout(800)
            x,y,county=page.evaluate(spot)
            page.mouse.click(x,y)
            page.wait_for_function("c=>__map.st.sel?.k==='p'&&__map.st.sel.id===c",arg=county,timeout=10000)
            assert not errors,errors
            print(json.dumps(dict(chromium=browser.version,viewport='1280x760',
                       renderer='SwiftShader' if webgl else 'overlay',
                       controls='PASS',selected_county_matches=True,water_page='PASS')))
        finally:
            browser.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--chromium',required=True,type=Path)
    p.add_argument('--map-page',required=True,type=Path)
    p.add_argument('--webgl',action='store_true')
    p.add_argument('--screenshot',type=Path)
    a=p.parse_args()
    if not __debug__:
        p.error('Assertions required')
    check(a.chromium,a.map_page.resolve(),a.webgl,a.screenshot)
