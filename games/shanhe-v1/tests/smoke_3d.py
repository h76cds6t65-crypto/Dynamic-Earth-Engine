"""真的打開 3D，把每個人、每種場面看一遍：不能有錯誤，畫布不能是空的。python3 -m tests.smoke_3d [存圖資料夾] [people|birth|era|event …]，不寫就全部，沒有顯示卡約 10 分鐘。"""
import io, json, pathlib, sys, time
from playwright.sync_api import sync_playwright
from src import valley_candidate as V
from tools.build_web import build
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None; PART = sys.argv[2:] or ['people', 'birth', 'era', 'event']
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
def busy(who, want):
    for seed in 'abcdefghij':
        g = V.Game(seed, who)
        while g.s['t'] < 34:
            if any(x['e'] == want for x in g.s['ev'].values()): return g.save()
            for i, x in sorted(g.s['ev'].items()): g.send('choose', dict(id=i, k=[o for o in V.EV['events'][x['e']]['opts'] if V.affordable(g.s, o, x)][-1 if want == 'EV32' else 0]['k']))
            P = [p for p in sorted(g.s['people']) if p != who]; n = 0
            while g.s['slots'] and n < 9:
                n += 1; p = P[V.roll(g.s, len(P), 'bot', g.s['t'], n)]
                try: g.send(*(('talk', dict(to=p)) if n % 2 else ('plot', dict(to=p, k=['probe', 'befriend', 'rumor', 'court'][n // 2 % 4]))))
                except V.Rejected: pass
            g.send('step')
def main():
    page = pathlib.Path('/tmp/valley_3d.html'); page.write_text(build(), 'utf-8'); bad = []; shots = 0
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS); c = b.new_context(viewport=dict(width=1440, height=900)); g = c.new_page(); g.add_init_script('window.VALLEY_STILL=true'); errs = []
        g.on('pageerror', lambda e: errs.append(str(e)[:300])); g.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
        def look(name):
            nonlocal shots
            for _ in range(400):
                if g.evaluate('!document.querySelector(".stage.wait,#world.wait") && !Cast.pending()'): break
                time.sleep(.25)
            time.sleep(.4); n = g.evaluate("""()=>{const s=Cast.stage();s.draw(0);const gl=s.r.getContext(),w=gl.drawingBufferWidth,h=gl.drawingBufferHeight,p=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,p);const S=new Set();for(let i=0;i<p.length;i+=4*97)S.add((p[i]>>3)<<10|(p[i+1]>>3)<<5|p[i+2]>>3);return [S.size,s.P.length,s.r.info.render.triangles,[...document.querySelectorAll('.stage')].some(e=>e.contains(s.c)&&e.getClientRects().length)]}""")
            print(name, '顏色', n[0], '人數', n[1], '三角形', n[2], '' if n[3] else '沒有掛在畫面上', errs); shots += 1
            if n[0] < 60 or not n[1] or not n[3] or errs: bad.append(name)
            errs.clear()
            if OUT: g.screenshot(path=str(OUT / f'{shots:02d}-{name}.png'))
        def load(save):
            g.goto(page.as_uri()); g.evaluate("s=>{localStorage.clear();localStorage.setItem('valley.save.v1',JSON.stringify(s));localStorage.setItem('valley.lessons.v1',JSON.stringify({_off:true}))}", save); g.reload(); g.click('[data-act=resume]'); g.keyboard.press('Escape'); g.keyboard.press('Escape')
        if 'people' in PART:
            g.goto(page.as_uri()); look('start')
            g0 = V.Game('river-valley-1', 'shen-he'); g0.send('talk', dict(to='alice')); load(g0.save()); g.click('[data-anchor="nav.people"]')
            for p in V.W['people']:
                if p != 'shen-he': g.click(f'[data-anchor="person.{p}"]'); look(p); g.click('[data-act=close]')
            g.click('[data-anchor="person.alice"]'); g.click('[data-anchor="act.sway"]'); look('act'); g.keyboard.press('Escape'); g.click('[data-act=sheet][data-to=lab]'); look('lab'); g.click('[data-act=close]'); g.click('[data-anchor="me.open"]'); look('me')
            g.goto(page.as_uri()); g.click('[data-act=maker]'); look('maker')
            for k in ('face', 'place'): g.click(f'#maker nav [data-set={k}]'); look('maker-' + k)
        if 'birth' in PART:
            from tests import test_life as TL
            h = TL.game('river-valley-1'); i = next(i for i in h.s['preg'] if h.s['preg'][i]['m'] == 'me'); load(h.save()); g.locator('.todo [data-to^="preg:"]').click(); look('preg'); i = TL.until_labor(h)
            for st in ('open', 'push', 'first', 'cut', 'name'):
                while h.s['labor'][i]['x']['st'] != st: h.send('labor', dict(id=i, k='auto'))
                load(h.save())
                if not g.locator('#sheet .steps').count(): g.click('.todo [data-to=labor]')
                look('labor-' + st)
                if (g.evaluate("Folk.bellyOf('me')") > .9) != (st in ('open', 'push')): print('身形不對', st); bad.append('belly-' + st)
            c = h.send('labor', dict(id=i, k='name', name='小河'))['child']; TL.quiet(h); load(h.save()); g.keyboard.press('2'); g.locator(f'[data-to="person:{c}"]').first.click(); look('baby'); g.keyboard.press('Escape'); g.keyboard.press('c'); look('holding')
        if 'era' in PART:
            from tests import scenes
            for k in ('push', 'trans', 'forceps', 'cut', 'still', 'medead', 'fever'):
                load(scenes.find(k).save())
                if k == 'fever': g.locator('.todo [data-to="person:mate"]').click()
                elif not g.locator('#sheet .steps').count(): g.click('.todo [data-to=labor]')
                look('era-' + k)
                if k in ('push', 'trans', 'forceps', 'cut') and not g.evaluate('Cast.stage().pr.length'): print('產房沒有擺出來'); bad.append(k)
                if k in ('still', 'medead'): g.click('[data-act=nameless]'); look('gone-' + k)
        if 'event' in PART:
            for want, who in (('EV31', 'shen-he'), ('EV32', 'ye-lan'), ('EV35', 'shen-he')): load(busy(who, want)); g.locator(f'[data-to^="event:{want}"]').first.click(); look(want)
        b.close()
    print('BAD' if bad else 'OK', bad); return bool(bad)
if __name__ == '__main__': sys.exit(main())
