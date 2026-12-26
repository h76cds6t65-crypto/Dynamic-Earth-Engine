"""在瀏覽器裡走一遍：開始畫面 → 點縣 → 開每一種視窗 → 活一輩子 → 回地圖 → 別的過法 → 單獨打開。
用法：python3 -m tests.world_ui [chrome 的路徑]。需要 playwright。預設關掉 3D，專看邏輯和文字；3D 畫面請用眼睛看。"""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright
PAGE = pathlib.Path(__file__).resolve().parent.parent / 'page'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
OVER = """()=>{const q=['#rail','#ctl','#mid','#face','#bar','#out','#top'].map(k=>[k,document.querySelector(k).getBoundingClientRect()]).filter(x=>x[1].width),o=[];for(let i=0;i<q.length;i++)for(let j=i+1;j<q.length;j++){const a=q[i][1],b=q[j][1];if(a.left<b.right-2&&b.left<a.right-2&&a.top<b.bottom-2&&b.top<a.bottom-2)o.push(q[i][0]+q[j][0])}return o.join(' ')}"""
def main(chrome=None):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(PAGE))); threading.Thread(target=srv.serve_forever, daemon=True).start(); base = f'http://127.0.0.1:{srv.server_port}/'; bad = []
    def ok(name, v): print('好' if v else '壞', name); v or bad.append(name)
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu', '--disable-3d-apis'], **({'executable_path': chrome} if chrome else {}))
        for w, h in ((855, 493), (1280, 720), (1440, 900), (1920, 1080)):
            c = b.new_context(viewport=dict(width=w, height=h)); c.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url[:5] in ('data:', 'blob:') else r.abort()); g = c.new_page(); err = []; g.add_init_script('window.claude={hot:{ready(){},snapshot(){}}}') if w == 1440 else None  # 網頁服務會在每一頁塞這個，連人物那一層也有
            g.on('pageerror', lambda e: err.append(str(e)))
            g.goto(base + 'index.html'); g.wait_for_function('window.Live && Live.J && document.querySelector(".start9")', timeout=90000); g.wait_for_timeout(1500)
            def go(t, ms=700): r = g.evaluate(t); g.wait_for_timeout(ms); return r
            on = lambda k: g.evaluate(f"Shell.isOn('{k}')")
            ok(f'{w} 不是長頁面', g.evaluate('document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth'))
            g.keyboard.press('Escape'); ok(f'{w} 按 Esc 關掉開始畫面', not g.evaluate("!!document.querySelector('.veil')")); ok(f'{w} 上下左右的東西不重疊 {g.evaluate(OVER)}', not g.evaluate(OVER))
            go('__map.goP(176)', 1500); n = 0
            g.wait_for_function('Clim.S.K||(Clim.load(),0)', timeout=60000)
            for i in range(13): go(f"document.querySelectorAll('#w-county .tabs button')[{i}].click()", 250); n += len(g.inner_text('#w-county .wb').strip()) > 20
            ok(f'{w} 縣的十三頁都有內容 {n}', n == 13)
            for k, i in (('q', 'realm'), ('w', 'me'), ('e', 'tree'), ('r', 'book-money'), ('t', 'book-haz'), ('y', 'book-talk'), ('u', 'book-tale'), ('i', 'find'), ('o', 'book-desk'), ('p', 'book-wiki'), ('a', 'clim'), ('s', 'army')):
                g.keyboard.press(k); g.wait_for_timeout(250); a = on(i); g.keyboard.press(k); g.wait_for_timeout(250); ok(f'{w} 按 {k} 開關 {i}', a and not on(i))
            if w == 1440:
                m = 0; L = g.evaluate("Object.values(Shell.BOOKS).flatMap(b=>b[1])"); ok('每一篇文章都在', len(L) == g.evaluate("document.querySelectorAll('section.band').length"))
                for i in L:
                    for k in g.evaluate(f"Object.keys(Shell.cut(document.getElementById('{i}')))"): go(f"Shell.book('{i}',{k})", 60); m += len(g.evaluate(f"[...document.querySelectorAll('#{i} .in>.sh')].map(x=>x.innerText).join('')").strip()) > 20
                ok(f'文章拆成 {m} 頁，每一頁都有字', m >= 90)
            # 氣候：地圖模式、改一段、收成真的變少；軍隊：出兵、走到、寫進歷史
            go("RuleDesk.extra({clim:[],war:[]});document.querySelector('#lens button[data-k=clim]').click()", 500); n = 0
            for k in 'tpskhe': go(f"document.querySelector('#words button[data-w=cm{k}]').click()", 350); n += len(g.inner_text('#legend').strip()) > 8
            ok(f'{w} 氣候的六種看法 {n}', n == 6 and g.evaluate("!!document.querySelector('.cmon input')||Clim.S.mode==='e'"))
            go("Clim.open({tab:'edit'});document.querySelectorAll('#w-clim .cpre button')[1].click()", 500); z = go("[RuleDesk.extra().clim.length,Clim.K().food(198,1600),Clim.K().food(198,1200)]", 0); ok(f'{w} 改了氣候，田就少收 {z}', z[0] == 1 and z[1] < 980 and z[2] == 1000)
            for k in ('see', 'res'): go(f"Clim.open({{tab:'{k}'}})", 400); ok(f'{w} 氣候窗 {k}', len(g.inner_text('#w-clim .wb')) > 40)
            if w == 1280:
                go("RuleDesk.go(false)", 500); g.wait_for_function('!RuleDesk.busy()&&RuleDesk.out()', timeout=170000); g.wait_for_timeout(1500); ok('改過的氣候真的重算出不一樣的歷史', g.evaluate("(()=>{const o=RuleDesk.out(),d=JSON.parse(o.files['disaster.json']);return !!d.cl&&o.steps.join()==='haz'&&d.st.length!==__map.dz0().st.length})()") and '改過' in g.inner_text('#w-clim .wb'))
            go("RuleDesk.extra({clim:[]});Shell.clear();__map.jump(127,1082)", 500); go("Army.open({a:127});Object.assign(Army.S,{b:113,mo:8,n:60000,mode:'auto'});Army.calc();Army.draw_()", 500); z = go("[Army.S.r.res,Army.S.r.km,Army.S.r.len]", 0); ok(f'{w} 出一次兵 {z}', z[0] == 'win' and z[2] > 40000)
            for k in ('plan', 'go', 'res', 'past'): go(f"Army.S.tab='{k}';Army.S.t=9;Army.draw_()", 350); ok(f'{w} 軍隊窗 {k}', len(g.inner_text('#w-army .wb')) > 60)
            go("Army.S.tab='go';Army.S.t=2;Army.draw_();Army.S.sp=2;Army.go()", 500); g.wait_for_function('Army.S.t>4', timeout=30000); ok(f'{w} 隊伍一天一天往前走', True); go("Army.stop();Shell.clear();__map.st.lens='realm';__map.sync()", 300)
            go('Shell.clear()'); g.mouse.move(w / 2, h / 2); g.mouse.move(w / 2 + 2, h / 2 + 1); g.mouse.click(w / 2 + 2, h / 2 + 1, button='right'); g.wait_for_timeout(300); ok(f'{w} 右鍵選單', '3D' in g.inner_text('#menu')); g.keyboard.press('Escape')
            go("Live.go('saga',{c:445,y:408})", 2500); f = next(x for x in g.frames if 'human.html' in x.url); ok(f'{w} 在地圖上選出生', '生在湄屯' in f.inner_text('#saga')); f.evaluate("document.querySelector('[data-sg=born]').click()"); g.wait_for_timeout(500)
            for _ in range(200):
                if g.evaluate('Live.L && Live.L.year > 427'): break
                if not f.evaluate("(()=>{const b=document.querySelector('.ew9 .evc button:not([disabled]),.ew9 .heirs button');if(b)b.click();return !!b})()"): g.keyboard.press('Space')
                g.wait_for_timeout(15)
            L = g.evaluate('({y:Live.L.year,n:Live.book.r.length,p:Live.L.name})'); ok(f'{w} 活到 {L["y"]} 年，收據 {L["n"]} 張', L['y'] > 408 and L['n'] > 0); ok(f'{w} 右下角換成過一年', g.is_visible('#lifebar')); ok(f'{w} 用他的眼睛看', g.evaluate('__map.st.mine') == 1 and L['p'] in g.inner_text('#fn'))
            go('__map.setP(99)', 300); ok(f'{w} 看不到還沒過的年', g.evaluate('__map.st.p <= Live.cap()'))
            r = g.evaluate("(()=>{const f=document.querySelector('#layer iframe'),q=[];for(let x=20;x<innerWidth;x+=15)for(let y=80;y<innerHeight-240;y+=15)q.push(document.elementFromPoint(x,y));return [f.style.clipPath.length>10,q.some(e=>e===f),q.some(e=>e.closest('#map'))]})()"); ok(f'{w} 視窗點得到，視窗外面點得到地圖 {r}', all(r))
            go('Live.esc()'); go('__map.setRole(0)')
            z = go("(()=>{const l=__map.ways().l,k=l.reduce((a,b)=>a+b[0],0);return [l.length,l.reduce((a,b)=>a+b[2],0)/k]})()", 0); ok(f'{w} 大地圖的路照高低走 {z}', z[0] == 664 and z[1] < 8)
            for m, q in (('polity', '#polity'), ('tile', '#domain'), ('valley', '#start')): go(f"Live.go('{m}',{{c:176,y:1082}})", 2500); t = f.inner_text(q); ok(f'{w} {m}', ('瀾南' if m == 'polity' else '路公渡') in t); go("document.querySelector('#layer .lb button').click()")
            i = go("(()=>{__map.jump(176,1082);const P=__map.vst().P;return P.st.findIndex((s,i)=>s===1&&P.n[i]>40)})()", 600); a = go(f"[__map.lotName({i}),__map.vst().P.n[{i}]]"); go(f"Shell.into3(176,{i})", 3500); t = f.inner_text('#domain .lotc'); ok(f'{w} 點哪塊地，3D 就是哪塊地 {a}', a[0].split()[0] in t and str(a[1]) in t and f'{i + 1:03d}' in t); go("document.querySelector('#layer .lb button').click()", 400)
            go("document.querySelector('#layer .lb button').click()"); ok(f'{w} 尺度八檔', g.evaluate("[...document.querySelectorAll('#stops button')].map(b=>b.textContent).join()") == '星域,鄰星,太陽系,行星,天下,郡縣,鄉里,田塊')
            for c9, y in ((100, 1048), (127, 2016)):
                go(f"(()=>{{__map.jump({c9},{y});const p=__map.hist().site[{c9}];__map.fly({{s:5.62,u:p[0]/32768,v:p[1]/32768*2}})}})()", 1200); g.wait_for_function(f"(e=>e&&e.P&&e.got===e.want)(Shire.ents.get({c9}))", timeout=90000); g.wait_for_timeout(700); ok(f'{w} 放大到 {c9} 縣，不會跳進 3D', g.evaluate('__map.here()') == c9 and '公' in g.inner_text('#syn') and '示範河谷' not in g.inner_text('#syn'))
                v = go(f"""(()=>{{const e=Shire.ents.get({c9}),M=__map.tf(),k=M.W/40030/1000,p=__map.hist().site[{c9}],o=[M.x+p[0]*M.a,M.y+p[1]*M.d];for(const [i,m] of e.P.vil){{const q=e.M.plots[i].c,x=o[0]+q[0]/1e3*k,y=o[1]+q[1]/1e3*k;if(x>150&&x<innerWidth-560&&y>90&&y<innerHeight-300&&document.elementFromPoint(x,y).id==='ov')return [i,x,y,Shire.vname(e,e.M.plots[i].v,m),e.P.n[i]]}}return null}})()""")
                if v: g.mouse.click(v[1], v[2]); g.wait_for_timeout(600); q = g.evaluate('__map.st.sel'); ok(f'{w} 點得到村子 {v[3]} {q}', q and q['k'] == 'l' and q['id'] == v[0]); go(f"Shell.into3({c9},{v[0]})", 4500); t = f.inner_text('#domain .lotc'); ok(f'{w} 3D 裡是同一個村子', v[3] in t and str(v[4]) in t); go("document.querySelector('#layer .lb button').click()")
                z = g.evaluate(f"(()=>{{const e=Shire.ents.get({c9}),P=e.P;return [e.T.rw,P.vil.length,P.lanes.length,P.ln.length,e.T.road.length]}})()"); ok(f'{w} 每個村子都有小路、鄉路照高低走 {z}', z[0] == 1 and (z[1] == 0 or z[2] > 0) and z[3] >= z[2] and z[4] >= 4)
                z = g.evaluate(f"[Shire.size({c9},{y}).ha,Shire.ents.get({c9}).P.ha]"); ok(f'{w} 城有多大 {z}', z[1] >= z[0] * 1000 * .85 or z[0] > 100000)
            g = c.new_page(); g.on('pageerror', lambda e: err.append(str(e))); g.goto(base + 'human.html'); g.wait_for_timeout(2000); ok(f'{w} 單獨打開', '活一輩子' in g.inner_text('#start') and '回到地圖' not in g.inner_text('#start')); ok(f'{w} 沒有程式錯誤 {err[:2]}', not err); c.close()
        b.close()
    srv.shutdown(); print('全部通過' if not bad else f'{len(bad)} 項不對：{bad}'); return len(bad)
if __name__ == '__main__': sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
