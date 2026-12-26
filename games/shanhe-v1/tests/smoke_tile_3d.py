"""真的打開 3D，把縣裡每一種場面都走進去一次：不能有錯誤，場景要做得出來。包含沒有軍隊、沒有天氣的一般場景，和下雪、下雨、有軍隊經過的場景。
用法：python3 -m tests.smoke_tile_3d [chrome 的路徑]。沒有顯示卡約 6 分鐘。"""
import http.server, io, sys, threading, functools
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

BIG = ('front', 'pilgrim', 'flood', 'camp', 'voyage')
LOOK = "Domain.enter(Domain.R.s.cue[0].at,0,'see');0"
PAGE = Path(__file__).resolve().parents[1] / 'page'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-background-networking', '--disable-sync', '--no-first-run']


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def main(chrome=None):
    sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(PAGE)))
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    bad, err, seen = [], [], []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=ARGS)
        c = b.new_context(viewport={'width': 960, 'height': 600})
        c.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
        g = c.new_page()
        g.on('pageerror', lambda e: err.append(str(e)[:300]))
        g.on('console', lambda m: err.append(m.text[:300]) if m.type == 'error' and 'ERR_FAILED' not in m.text else None)
        g.goto(f'http://127.0.0.1:{sv.server_port}/index.html')
        g.wait_for_function('window.Live&&Live.J', timeout=90000)
        g.evaluate("(__map.setRole?.(0),__map.jump(176,1082),Shell.clear(),Clim.load().then(()=>0))")

        def frame():
            return next((f for f in g.frames if 'human.html' in f.url), None)

        def settle(name):
            """等場景做好，看畫布有沒有東西，再出來。"""
            f = frame()
            try:
                f.wait_for_function("window.__tv&&Domain.V&&Domain.V.c.style.opacity==='1'", timeout=60000)
                g.wait_for_timeout(1500)
                im = Image.open(io.BytesIO(g.screenshot())).convert('L').resize((96, 60)).crop((0, 14, 70, 60))
                lo, hi = im.getextrema()
                if hi - lo < 25: bad.append(f'{name}：畫面是空的')
            except Exception as e:
                bad.append(f'{name}：{str(e)[:120]}')
            if err: bad.append(f'{name}：{err[:2]}'); err.clear()
            seen.append(name); print('壞' if bad and bad[-1].startswith(name) else '好', name, flush=True)
            f.evaluate('Domain.leave(1).then(()=>0)'); g.wait_for_timeout(700)

        def into(o, wait="Domain.R&&Domain.M"):
            g.evaluate(f"Live.go('tile',{o});0")
            for _ in range(60):
                g.wait_for_timeout(1000); f = frame()
                if f and f.evaluate(f"!!(window.Domain&&{wait})"): return f
            raise SystemExit('3D 打不開')

        f = into('{c:176,y:1082}'); g.wait_for_timeout(1500)
        f.evaluate(LOOK); settle('一般的地')
        did, big, cues = set(), [], "Domain.R.s.cue.map(q=>[q.k,q.at,q.i,q.d0<=Domain.R.s.day&&Domain.R.s.day<=q.d1])"
        for county in (176, 254):
            if county != 176: f = into('{c:%d,y:1082}' % county); g.wait_for_timeout(1500)
            for _ in range(6):
                for k, at, i, ready in f.evaluate(cues):
                    if k in did or not ready: continue
                    if k in BIG: big.append((county, k)); did.add(k); continue
                    did.add(k); f.evaluate(f"Domain.enter({at!r},{i},'see');0"); settle(k)
                f.evaluate("document.querySelector('[data-tq=day][data-v=\"10\"]')?.click()"); g.wait_for_timeout(500)
        for county, k in big:  # 占好幾塊地的大事：先開始，再走進其中一塊
            f = into('{c:%d,y:1082}' % county); g.wait_for_timeout(1500)
            for _ in range(60):
                q = [x for x in f.evaluate(cues) if x[0] == k and x[3]]
                if q: break
                f.evaluate("document.querySelector('[data-tq=day][data-v=\"1\"]')?.click()"); g.wait_for_timeout(200)
            if not q: bad.append(f'{k}：等不到'); continue
            f.evaluate(f"(Domain.pick({q[0][1]!r},{q[0][2]}),Domain.act.bgo({{v:'see'}}),0)"); g.wait_for_timeout(500)
            f.evaluate("(Domain.act.ben({v:Domain.R.s.big.cells[0],on:-1}),0)"); settle(k)
        for name, lens in (('一月的雪', 0), ('七月的雨', 6)):
            g.evaluate(f"(__map.st.lens='clim',Clim.S.m={lens},0)")
            f = into('{c:%d,y:1082}' % (254 if lens == 0 else 176)); g.wait_for_timeout(1500); f.evaluate(LOOK); settle(name)
        g.evaluate("(__map.st.lens='realm',Army.open({a:127}),Object.assign(Army.S,{a:127,b:113,mo:10,n:20000,mode:'land',tab:'go'}),Army.calc(),Army.S.t=3,Army.draw_(),0)")
        f = into("{c:Army.scene().c,y:Army.scene().y,march:Army.scene()}", 'window.__tv&&__tv.army'); settle('有軍隊經過')
        b.close()
    sv.shutdown()
    print(f'\n{len(seen)} 個場面，{len(bad)} 個有問題'); [print('壞', x) for x in bad]
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
