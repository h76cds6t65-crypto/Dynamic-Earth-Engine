"""Offline desktop test for the read-only water map. No server or real credentials."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def interruptions(page,frames):
    """User-facing replacement and controlled asynchronous races, no network."""
    picker = page.locator('#file')
    def load(name):
        path = frames/(name+'.json')
        pin = json.loads(path.read_bytes())['view_sha256']
        picker.set_input_files(path)
        page.wait_for_function("pin=>view.view_sha256===pin",arg=pin)
        return pin

    def demo(pin):
        assert page.evaluate("()=>view.world==='DEMO' && !loading")
        assert pin not in page.content()
        assert not picker.input_value()

    old = load('L2-423')
    with page.expect_file_chooser() as dialog:
        page.locator('#choose').click()
    demo(old)
    dialog.value.set_files([])
    demo(old)

    def delay():
        # Simulate a slow disk only for the first file. The actual onchange
        # promise is captured so every assertion waits for that callback.
        page.evaluate("""()=>{
          const input=document.getElementById('file'), original=input.onchange;
          input.onchange=function(e){
            input.onchange=original;
            const f=e.target.files[0], read=f.text.bind(f);
            f.text=()=>new Promise((ok,fail)=>{window.releaseRead=()=>read().then(ok,fail)});
            window.pendingRead=original.call(this,e);
          };
        }""")
        picker.set_input_files(frames/'L2-423.json')
        assert page.evaluate("()=>loading && view.world==='DEMO'")

    def finish():
        page.evaluate("async()=>{releaseRead();await pendingRead;delete window.pendingRead;delete window.releaseRead}")
        assert old not in page.content()
        assert not page.locator('#error').text_content()

    delay()
    page.keyboard.press('Escape')
    finish()
    demo(old)
    delay()
    latest = load('resident-before')
    finish()
    assert page.evaluate('()=>view.view_sha256')==latest
    assert page.locator('#map g').count()==1
    assert '範圍不足' in page.locator('#plotA').text_content()

    def hide():
        # Headless Chromium does not report a real desktop tab switch.
        page.evaluate("""()=>{
          Object.defineProperty(document,'hidden',{value:true,configurable:true});
          try{document.dispatchEvent(new Event('visibilitychange'))}
          finally{delete document.hidden}
        }""")
    hide()
    demo(latest)
    delay()
    hide()
    finish()
    demo(old)
    assert page.evaluate('()=>localStorage.length+sessionStorage.length')==0
    return dict(picker_cancel='PASS',pending_escape='PASS',superseded_read='PASS',
                hidden_loaded='PASS_SIMULATED',hidden_pending='PASS_SIMULATED')


def check(chromium, frames=None, screenshot=None):
    with sync_playwright() as play:
        browser=play.chromium.launch(executable_path=chromium,
                args=['--disable-background-networking','--disable-gpu','--disable-webgl'])
        try:
            ctx=browser.new_context(viewport={'width':1280,'height':890}, service_workers='block')
            errors,network=[],[]
            def block(route):
                network.append(route.request.resource_type)
                route.abort()
            ctx.route('https://**/*',block)
            ctx.route('http://**/*',block)
            page=ctx.new_page()
            page.set_default_timeout(10000)
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto((ROOT/'page/river.html').as_uri())
            ui=lambda sel:page.locator('#'+sel)
            cells=page.locator('#map g')
            assert cells.count()==25
            before=ui('facts').inner_text()
            page.get_by_role('button',name='漲水').click()
            assert ui('facts').inner_text()!=before
            cells.nth(10).focus()
            page.keyboard.press('Enter')
            assert ui('title').inner_text().endswith('10')
            page.keyboard.press('ArrowRight')
            assert ui('title').inner_text().endswith('11')
            cells.nth(12).click()
            assert ui('title').inner_text().endswith('12')
            if screenshot:
                page.screenshot(path=screenshot,full_page=True)
            ui('plus').click()
            box=ui('map').bounding_box()
            x,y=box['x']+box['width']*.5,box['y']+box['height']*.5
            old=ui('map').get_attribute('viewBox')
            page.mouse.move(x,y)
            page.mouse.down()
            page.mouse.move(x+48,y-50,steps=6)
            page.mouse.up()
            assert old!=ui('map').get_attribute('viewBox')
            ui('home').click()
            assert ui('map').get_attribute('viewBox')=='0 0 500 500'
            for width,height in [(1024,768),(1440,900),(1280,890)]:
                page.set_viewport_size(dict(width=width,height=height))
                assert page.evaluate("()=>document.documentElement.scrollWidth<=innerWidth")
                assert cells.count()==25
                rect=ui('map').bounding_box()
                page.mouse.move(rect['x']+110,rect['y']+110)
                page.mouse.wheel(0,-150)
                page.wait_for_function("()=>document.querySelector('#map').viewBox.baseVal.width<500")
                ui('home').click()
            result={'chromium':browser.version,'synthetic':'PASS','private_views':0}
            ui('plots').locator('summary').click()
            page.wait_for_function("()=>document.querySelector('#map').classList.contains('showPlots')")
            assert page.locator('#map .plotOutline').count()==2
            if frames:
                for name,count in [('L1-397',25),('L1-423',25),('L2-397',100),
                                   ('L2-423',100),('visible-397',3),('visible-423',3)]:
                    path=frames/(name+'.json')
                    data=json.loads(path.read_bytes())
                    ui('file').set_input_files(path)
                    page.wait_for_function("s=>document.querySelector('#origin').innerText.includes(s)||document.querySelector('#origin').textContent.includes(s)",arg=data['view_sha256'])
                    assert cells.count()==count
                    assert page.locator('#map g').evaluate_all('(a)=>a.map(g=>+g.dataset.id)')==[c['id'] for c in data['cells']]
                    assert ui('flows').locator('li').count()==(1 if count==3 else 2)
                    assert page.evaluate('()=>localStorage.length+sessionStorage.length')==0
                    if count==3:
                        assert all('範圍不足' in ui(p).inner_text() for p in ('plotA','plotB'))
                    else:
                        depth={c['id']:c['depth_m'] for c in data['cells']}
                        for i,p in enumerate(('plotA','plotB')):
                            if count==25:
                                expected=.75*depth[10+i]+.25*depth[11+i]
                            else:
                                expected=sum(w*depth[10*y+2*i+x] for y in (4,5)
                                             for x,w in enumerate((.125,.25,.125)))
                            assert abs(float(ui(p).inner_text().split()[-2])-expected)<=.000050001
                    if name.startswith('L2'):
                        page.locator('[data-id="71"]').click()
                        assert ('流向 72' if name.endswith('397') else '來自 72') in ui('flows').inner_text()
                    assert page.evaluate("()=>view.view_sha256")==data['view_sha256']
                    result['private_views']+=1
                # Same observation tick, real filtered data, simulated delivery times.
                # Replacement must discard old faces, selected cells and provenance.
                for name,ids in [('resident-before',[10]),('resident-after',[10,11]),
                                 ('resident-before',[10])]:
                    path=frames/(name+'.json')
                    observed=json.loads(path.read_bytes())
                    ui('file').set_input_files(path)
                    page.wait_for_function("s=>document.querySelector('#origin').textContent.includes(s)",
                                           arg=observed['view_sha256'])
                    assert '397 ms' in ui('steps').inner_text()
                    assert cells.evaluate_all('(a)=>a.map(g=>+g.dataset.id)')==ids
                    assert ui('flows').locator('li').count()==len(ids)-1
                    assert ('範圍不足' in ui('plotA').inner_text())==(len(ids)==1)
                    assert '範圍不足' in ui('plotB').inner_text()
                    if len(ids)==2:
                        cells.nth(1).click()
                        assert ui('title').inner_text().endswith('11')
                        larger=observed['view_sha256']
                    else:
                        assert ui('title').inner_text().endswith('10')
                assert larger not in page.content()
                page.keyboard.press('Escape')
                assert '合成示例' in ui('source').inner_text()
                assert observed['view_sha256'] not in page.content()
                assert page.evaluate("()=>document.activeElement.id==='choose'")
                assert page.evaluate('()=>localStorage.length+sessionStorage.length')==0
                result['delivery_and_replacement']='PASS'
                result['private_views']+=2
                for field,val in [('private_history',[]),
                                  ('cells',[{**data['cells'][0],'future':True},*data['cells'][1:]]),
                                  ('faces',[{**data['faces'][0],'hidden':0},*data['faces'][1:]]),
                                  ('generation',1),('tick_ns',1),('world','L4'),('n',10),
                                  ('faces',[{'id':0,'a':0,'b':6,'m3_s':1}]),('cells',[]),
                                  ('cells',[{**data['cells'][0],'depth_m':90},*data['cells'][1:]])]:
                    bad={**data,field:val}
                    ui('error').evaluate('(el)=>el.textContent=""')
                    ui('file').set_input_files(dict(name='bad.json',mimeType='application/json',
                                                  buffer=json.dumps(bad).encode()))
                    ui('error').wait_for(state='visible')
                    assert '合成示例' in ui('source').inner_text()
                page.reload()
                assert '合成示例' in ui('source').inner_text()
                assert data['view_sha256'] not in page.content()
                result['invalid_rejected']=10
                result['interruptions']=interruptions(page,frames)
            assert not errors and not network,(errors,network)
            return result
        finally:
            browser.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--chromium',type=Path,required=True)
    p.add_argument('--frames',type=Path)
    p.add_argument('--screenshot',type=Path)
    a=p.parse_args()
    if not __debug__:
        p.error('Assertions required')
    print(json.dumps(check(a.chromium,a.frames,a.screenshot),indent=2))
