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
    assert page.locator('#map g[role=button]').count()==1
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


def ground(page):
    """Track a world point, including reuse of an old parent number."""
    ui=lambda name:page.locator('#'+name)
    def status():
        return page.evaluate('()=>[view.generation,view.split,selected,anchor,zoom,dx,dy]')
    def pick(x,y):
        a,b=page.evaluate("""([x,y])=>{
          const p=new DOMPoint(x/10,y/10).matrixTransform(map.getScreenCTM());
          return [p.x,p.y];
        }""",[x,y])
        page.mouse.click(a,b)
    # Exercise the full Fan8 winding and ties, independently of mouse rounding.
    assert page.evaluate("""()=>fan(12).map(t=>locate(view,t.reduce(
        (p,[x,y])=>[p[0]+Math.floor(x/3),p[1]+Math.floor(y/3)],[0,0])).id)""")==[12]*8
    ui('plus').click()
    pick(2110,2290)
    prev=status()
    assert prev[2]==12 and abs(prev[3][0]-2110)<15 and abs(prev[3][1]-2290)<15
    page.evaluate("""()=>{
      window.stale=[map.querySelector('[data-id="0"]'),$('remesh').onclick,
                    $('steps').lastChild.onclick];
    }""")
    depth=ui('facts').locator('dd').first.inner_text()
    field=[ui(k).text_content() for k in ('plotA','plotB')]
    ui('remesh').click()
    assert status()==[1,12,*prev[2:]]
    assert ui('title').inner_text().endswith('t0')
    assert ui('facts').locator('dd').last.inner_text()=='0.125 m²'
    assert ui('facts').locator('dd').first.inner_text()==depth
    assert [ui(k).text_content() for k in ('plotA','plotB')]==field
    assert page.locator('#fan polygon').count()==8
    assert page.evaluate("""()=>[[2100,2300],[2100,2700],[2300,2900],[2700,2900],
       [2900,2700],[2900,2300],[2700,2100],[2300,2100],[2500,2500],
       [2000,2000],[3000,2500],[2500,3000]].map(p=>locate(view,p).child)""")==[*range(8),0,0,None,None]
    assert page.evaluate("""()=>[[5000,0],[0,5000],[-1,0],[1.5,1],[NaN,0],null]
                                   .every(p=>locate(view,p)===null)""")
    for i,(x,y) in enumerate([(2100,2300),(2100,2700),(2300,2900),(2700,2900),
                              (2900,2700),(2900,2300),(2700,2100),(2300,2100)]):
        pick(x,y)
        assert ui('title').inner_text().endswith('t'+str(i))
    anchor=status()[3]
    page.get_by_role('button',name='高水位').click()
    assert status()==[1,12,12,anchor,*prev[4:]]
    assert ui('title').inner_text().endswith('t7')
    ui('remesh').click()
    assert status()==[2,None,12,anchor,*prev[4:]]
    assert ui('facts').locator('dd').last.inner_text()=='1 m²'
    assert page.locator('#fan polygon').count()==0
    page.evaluate("""()=>{stale[0].dispatchEvent(new MouseEvent('click'));
       stale[0].dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'}));
       stale[1]();stale[2]();delete window.stale}""")
    assert status()==[2,None,12,anchor,*prev[4:]]
    ui('remesh').click()
    assert ui('title').inner_text().endswith('t7')
    page.locator('#map [data-id="12"]').press('ArrowLeft')
    assert status()[2:4]==[11,[1500,2500]]
    ui('remesh').click()
    assert status()[:4]==[4,None,11,[1500,2500]]
    page.keyboard.press('Escape')
    assert status()==[0,None,12,[2500,2500],1,0,0]
    assert page.evaluate('()=>localStorage.length+sessionStorage.length')==0


def topology(page, expected):
    """Reproduce the isolated remaps. Visibility can be lost at any generation."""
    ui=lambda name:page.locator('#'+name)
    if expected is not None:
        assert page.evaluate("()=>preset")==expected
    first=page.locator('#map [data-id="0"]')
    first.press('Enter')
    ui('cycle').click()
    assert ui('stamp').inner_text().endswith('53 格可見')
    assert page.locator('#fan polygon').count()==32
    assert page.locator('#depthTags text').count()==4
    assert page.locator('#fan polygon[fill="#ffb14c99"]').count()==1
    assert ui('title').inner_text().endswith('00 / t0')
    assert '合成示例' in ui('phase').inner_text()
    assert ui('remesh').is_hidden()
    page.evaluate("""()=>{window.saved=[map.querySelector('[data-id="0"]'),
       $('cycle').onclick,$('limit').onclick,$('steps').firstChild.onclick]}""")
    ui('cycle').click()
    assert ui('stamp').inner_text().endswith('46 格可見')
    assert page.locator('#fan polygon').count()==24
    assert ui('title').inner_text().endswith('00')
    assert page.evaluate('()=>anchor')==[500,500]
    assert ui('facts').locator('dd').last.inner_text()=='1 m²'
    page.locator('#map [data-id="6"]').press('Enter')
    assert ui('title').inner_text().endswith('06 / t0')
    ui('limit').click()
    assert ui('cycle').is_disabled()
    assert not page.locator('#depthTags text').count()
    assert page.locator('#map [data-id]').count()==10
    assert page.locator('#fan polygon').count()==0
    assert ui('pin').is_hidden()
    assert page.evaluate("""()=>view.faces.every(f=>f.a>=15&&f.b>=15) &&
       view.cells.every(c=>c.id>=15)&&view.fan8.length===0""")
    assert all('範圍不足' in ui(k).text_content() for k in ('plotA','plotB'))
    page.evaluate("""()=>{saved[0].dispatchEvent(new KeyboardEvent('keydown',{key:'Enter'}));
       saved.slice(1).forEach(f=>f());delete window.saved}""")
    assert page.evaluate('()=>view.stage===2&&view.limited')
    page.get_by_role('button',name='漲水').click()
    for restore in (False,True):
        if restore:
            ui('limit').click()
        assert page.evaluate('()=>selected===null&&anchor===null')
        assert not page.locator('#map [aria-pressed=true]').count()
        assert not any(ui(k).text_content() for k in ('facts','flows','where'))
        assert ui('pin').is_hidden()
        assert '重新選取' in ui('title').inner_text()
    page.locator('#map [data-id="6"]').press('Enter')
    assert ui('title').inner_text().endswith('06 / t0')
    ui('cycle').click()
    assert ui('title').inner_text().endswith('06')
    assert ui('remesh').is_enabled()
    assert ui('stamp').inner_text().endswith('25 格可見')
    ui('remesh').click()
    ui('limit').click()
    assert ui('remesh').is_disabled()
    assert page.evaluate('()=>view.split===null&&selected===null')
    page.locator('#map [data-id="21"]').press('Enter')
    ui('remesh').click()
    assert ui('title').inner_text().endswith('21 / t0')
    assert page.locator('#map [data-id]').count()==10
    page.keyboard.press('Escape')
    assert page.evaluate('()=>view.stage===0&&!view.limited&&selected===12')


def camera(page):
    """A drag must move only the camera. Test the same field with an active grid."""
    def snapshot():
        return page.evaluate("""()=>JSON.stringify([view,anchor,selected,$('facts').innerText,
            $('flows').innerText,$('plotA').textContent,$('plotB').textContent])""")
    start=snapshot()
    page.locator('#plus').click()
    svg=page.locator('#map')
    box=svg.bounding_box()
    x,y=box['x']+box['width']/2,box['y']+box['height']/2
    old=svg.get_attribute('viewBox')
    page.mouse.move(x,y)
    page.mouse.down()
    page.mouse.move(x-35,y+45,steps=6)
    page.mouse.up()
    assert old!=svg.get_attribute('viewBox') and snapshot()==start
    page.locator('#home').click()
    assert svg.get_attribute('viewBox')=='0 0 500 500' and snapshot()==start


def wave(page,strip):
    from hashlib import sha256
    ui=lambda name:page.locator('#'+name)
    payload=(ui('stripData').text_content()+'\n').encode()
    assert sha256(payload).hexdigest()=='028bae60adc9be1097ded92a92c00c0065b5b7461f9b68b4c6aa36d685cd0501'
    if strip:
        assert payload==strip.read_bytes()
    data=json.loads(payload)
    assert len(data['frames'])==22
    ui('experiment').click()
    for i,f in enumerate(data['frames']):
        if i:
            ui('waveNext').click()
        assert int(ui('waveTime').input_value())==f['seq']==i
        assert ui('waveLabel').inner_text().startswith(str(f['tick_ns']//1000000)+' ms')
        assert f"第 {f['epoch']} 代" in ui('waveCount').inner_text()
        assert abs(f['ritter_front_mm']-(2000+2*9.81**.5*f['tick_ns']/1e6))<1e-9
        assert float(ui('waveFront').get_attribute('d')[1:].split()[0])==f['ritter_front_mm']
        rendered=page.locator('#waveMap polygon').evaluate_all("""els=>Object.fromEntries(
           els.map(el=>[el.dataset.cell,[+el.dataset.depth,Array.from(el.points,p=>[p.x,p.y])]]))""")
        keys=[]
        for r in range(2):
            for c in range(8):
                parent=f'r{r}c{c}'
                keys.extend([parent+'/t'+str(t) for t in range(8)] if c in f['columns'] else [parent])
        assert rendered=={k:[h,data['shapes_mm'][k]] for k,h in zip(keys,f['depth_m'],strict=True)}
        assert abs(sum(h*(.03125 if '/' in k else .25) for k,(h,_) in rendered.items())-2)<1e-12
        point=ui('wavePoint').inner_text()
        assert point.startswith('r0c7/t0' if 7 in f['columns'] else 'r0c7　')
        assert '3600' in point and '150' in point
    assert ui('waveNext').is_disabled()
    ui('wavePrev').click()
    ui('waveZoom').click()
    ui('waveMerge').click()
    assert ui('waveTime').input_value()=='3' and '0.25 m²' in ui('wavePoint').inner_text()
    ui('waveSplit').click()
    assert ui('waveTime').input_value()=='1' and '0.03125 m²' in ui('wavePoint').inner_text()
    ui('waveStart').click()
    assert ui('wavePrev').is_disabled()
    ui('waveEnd').click()
    assert ui('waveMap').get_attribute('viewBox').endswith('2000 500')
    ui('waveZoom').click()
    a,b=page.evaluate("""()=>{const p=new DOMPoint(2100,150).matrixTransform(
           $('waveMap').getScreenCTM());return [p.x,p.y]}""")
    page.mouse.click(a,b)
    assert ui('wavePoint').inner_text().startswith('r0c4/t0')
    ui('waveMap').press('ArrowRight')
    assert page.evaluate("()=>+$('waveMap').querySelector('circle').getAttribute('cx')") in range(2143,2156)
    page.keyboard.press('Escape')
    assert not ui('trial').is_visible()
    assert page.evaluate("()=>view.world==='DEMO'&&!loading&&!localStorage.length&&!sessionStorage.length")


def check(chromium, frames=None, screenshot=None, expected=None, strip=None):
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
            cells=page.locator('#map g[role=button]')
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
            for entry in ('desktop/shared/river.html','page/river.html'):
                page.goto((ROOT/entry).as_uri())
                ground(page)
                topology(page,expected)
                wave(page,strip)
            result['strip_events_per_entry']=22
            result["preset_and_revocation_both_entries"]="PASS"
            result['fan8_both_entries']='PASS'
            ui('plots').locator('summary').click()
            if frames:
                for name,count in [('L1-397',25),('L1-423',25),('L2-397',100),
                                   ('L2-423',100),('visible-397',3),('visible-423',3)]:
                    path=frames/(name+'.json')
                    data=json.loads(path.read_bytes())
                    ui('file').set_input_files(path)
                    page.wait_for_function("s=>document.querySelector('#origin').innerText.includes(s)||document.querySelector('#origin').textContent.includes(s)",arg=data['view_sha256'])
                    assert ui('ground').is_hidden()
                    assert page.evaluate("()=>anchor===null && !$('pin') && !$('remesh').onclick && !$('cycle').onclick && !$('limit').onclick")
                    assert cells.count()==count
                    camera(page)
                    assert page.locator('#map g[role=button]').evaluate_all('(a)=>a.map(g=>+g.dataset.id)')==[c['id'] for c in data['cells']]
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
                ui('file').set_input_files(frames/'L1-423.json')
                page.wait_for_function("()=>view.world==='L1'")
                old=page.evaluate('()=>view.view_sha256')
                ui('experiment').click()
                assert old not in page.content() and not ui('file').input_value()
                ui('waveClose').click()
                assert page.evaluate("()=>view.world==='DEMO'&&!loading")
                result['camera_and_revocation']='PASS'
            assert not errors and not network,(errors,network)
            return result
        finally:
            browser.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--chromium',type=Path,required=True)
    p.add_argument('--frames',type=Path)
    p.add_argument('--screenshot',type=Path)
    p.add_argument('--control',type=Path,help='Public I73 sea_window_compare_results.json')
    p.add_argument('--strip',type=Path,help='Public I73 amr_strip.json')
    a=p.parse_args()
    if not __debug__:
        p.error('Assertions required')
    expected=json.loads(a.control.read_bytes())['preset_topology'] if a.control else None
    print(json.dumps(check(a.chromium,a.frames,a.screenshot,expected,a.strip),indent=2))
