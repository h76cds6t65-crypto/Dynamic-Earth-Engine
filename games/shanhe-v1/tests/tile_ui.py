"""天下的畫面：用瀏覽器實際走過。用法：python3 -m tests.tile_ui 頁面.html [flat|scene|mem|size|all]
點一格、走進去、做事、離開；檢查場景和格子一樣大、離開後顯示卡裡一個都不剩、存檔在 Python 重播得到同一個結果。"""
import json, pathlib, sys, time
from playwright.sync_api import sync_playwright
from src import tile_candidate as T, valley_candidate as V
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--js-flags=--expose-gc', '--enable-precise-memory-info']; page = str(pathlib.Path(sys.argv[1]).resolve()); part = sys.argv[2] if len(sys.argv) > 2 else 'all'; ok = bad = 0
def check(n, x):
    global ok, bad
    ok += bool(x); bad += not x; print(('OK  ' if x else 'BAD ') + n, flush=True)
BUG = """()=>{const e=document.querySelector('#domain'),t=e.innerText,o=[];for(const w of ['undefined','NaN','null','[object','{'])if(t.includes(w))o.push(w);if(document.documentElement.scrollWidth>innerWidth+1)o.push('page-x');for(const q of ['.ds','.card','.cw','.ros'])for(const b of e.querySelectorAll(q)){if(b.scrollWidth>b.clientWidth+1)o.push('x:'+q)}for(const b of e.querySelectorAll('.btn,.os button,.cu,.lg0,.ros button,.sgs button'))if(b.offsetWidth&&b.scrollWidth>b.clientWidth+1)o.push('cut:'+b.innerText.slice(0,14));return o}"""
class P:
    def __init__(s, p, w=1440, h=860, flat=False, teach=False, save=None):
        s.b = p.chromium.launch(args=A); s.g = s.b.new_context(viewport=dict(width=w, height=h)).new_page(); s.g.set_default_timeout(300000); s.err = []; s.B = []
        s.g.on('pageerror', lambda e: s.err.append(str(e)[:300])); s.g.on('console', lambda m: s.err.append(m.text[:200]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
        s.g.add_init_script("window.VALLEY_STILL=true;window.VALLEY_HANDS_OFF=true;Math.random=(()=>{let s=7;return()=>(s=(s*16807)%2147483647)/2147483647})();" + ('window.VALLEY_FLAT=true;' if flat else '')); s.g.goto('file://' + page); s.g.evaluate("([t,v])=>{localStorage.clear();if(!t)localStorage.setItem('valley.tile.lessons.v1','{\"_off\":1}');if(v)localStorage.setItem('valley.tile.v1',v)}", [teach, save]); s.g.reload(); s.g.click('[data-act=domain]'); s.g.wait_for_selector('#domain.on .ds, #domain.in .hud .card', state='attached')
    st = property(lambda s: s.g.evaluate('Domain.R.s'))
    def bugs(s): s.B += s.g.evaluate(BUG)
    def cue(s, k): return s.g.evaluate("k=>{for(let i=0;i<60;i++){const s=Domain.R.s,q=s.cue.find(c=>c.k===k&&c.d0<=s.day&&s.day<=c.d1);if(q)return q;Domain.act.day({v:1})}}", k)
    def ready(s): s.g.wait_for_function('Domain.V&&!Domain.U.busy')
    def out(s): s.g.wait_for_function('!Domain.V&&!Domain.U.busy')
    def stop(s): s.g.evaluate("()=>{const v=Domain.V;v.on=0;cancelAnimationFrame(v.raf)}")
    def ticks(s, n): s.g.evaluate("n=>{const v=Domain.V;for(let i=0;i<n&&!Domain.R.s.on.end;i++)Domain.R.send('run',{n:1});v.sync(Domain.R.s,Domain.R.s.on);v.tick(0);Domain.act.cam({v:v.mode})}", n)
    def leave(s):
        s.g.evaluate("()=>{Domain.act.leave();if(Domain.U.sure)Domain.act.leave()}"); s.out()
    def end(s): check(f'沒有錯誤 {s.err[:3]}', not s.err); check(f'沒有缺字或超出 {sorted(set(s.B))}', not s.B); s.b.close()
def same(t, n):
    d = t.g.evaluate('Domain.R.save()'); r = T.Realm.load(d); check(f'{n}：存檔在 Python 重播，結果一樣', V.digest(r.s) == d['digest'])
def flat(p):
    t = P(p, flat=True, teach=True); g = t.g; t.bugs(); check('平面圖：第一課教點旗子', '有旗子' in g.inner_text('#sgc')); g.click('#sgc [data-k=lok]'); q = t.cue('feast'); r, c = T.rc(q['at']); b = g.evaluate("([r,c])=>{const p=Domain.M.spot(c+.5,r+.5),q=Domain.M.c.getBoundingClientRect();return [q.left+p.x,q.top+p.y]}", [r, c]); g.mouse.click(*b); check('平面圖：點地圖，選到那一格', g.evaluate('Domain.U.sel') == q['at']); t.bugs(); check('有名字、大小、編號', '1 公里 × 1 公里' in g.inner_text('.tc') and q['at'] in g.inner_text('.tc')); g.wait_for_timeout(200); check('第二課教走進去', '走進去' in g.inner_text('#sgc')); g.click('#sgc [data-k=lok]')
    g.click('.ev [data-tq=enter][data-as=see]'); t.ready(); t.bugs(); check('平面場景：看得到這一段在做什麼', '人慢慢到' in g.inner_text('.hud')); g.wait_for_timeout(250); check('場景裡接著教', '點地面' in g.inner_text('#sgc')); g.click('#sgc [data-k=lok]'); g.wait_for_timeout(200); check('再教選一件事', '選一件事' in g.inner_text('#sgc')); g.click('#sgc [data-k=lok]'); g.keyboard.press('1'); check('按 1 選第一個做法', t.st['on']['act'].get('come') == 'wood'); g.keyboard.press(' '); check('空白鍵暫停', g.evaluate('Domain.V.speed') == 0); a = t.st['on']['t']; g.wait_for_timeout(1300); check('暫停時時間不走', t.st['on']['t'] == a); g.keyboard.press(' '); g.wait_for_timeout(2300); check('再按就繼續走', t.st['on']['t'] > a)
    same(t, '場景中'); g.reload(); g.click('[data-act=domain]'); t.ready(); check('重新整理以後還在同一個場景', t.st['on']['id'] == 'e1'); t.ticks(120); t.bugs(); g.wait_for_timeout(200); g.click('#sgc [data-k=lok]') if g.evaluate("!!document.querySelector('#sgc.on')") else None; g.keyboard.press('Escape'); check('還沒結束就離開，會先問一次', '還沒有結束' in g.inner_text('.hud')); g.click('.hud [data-tq=leave]'); t.out(); t.bugs(); check('離開後場景的資料清空', t.st['on'] == {}); check('卡片寫出留下什麼', '一圈燒過的灰' in g.inner_text('.cw') and '人去' in g.inner_text('.cw')); g.wait_for_timeout(200); check('最後一課講剩下什麼', '只剩這些' in g.inner_text('#sgc')); g.click('#sgc [data-k=lok]'); g.click('.cw [data-tq=ok]'); check('右邊多一筆紀錄', g.evaluate("document.querySelectorAll('.lg0').length") == 1); g.click('.lg0'); check('點紀錄可以再看', '節慶' in g.inner_text('.cw')); g.keyboard.press('Escape'); same(t, '離開後')
    for k in ('rite', 'fleet', 'battle'): q = t.cue(k); g.evaluate('k=>Domain.pick(k)', q['at']); t.bugs(); g.click('.ev [data-tq=send]'); t.bugs(); check(f'交給別人辦：{T.B["kind"][k]["name"]}有紀錄', t.st['log'][-1]['k'] == k and t.st['log'][-1]['by'] == 'auto'); g.click('.cw [data-tq=ok]')
    g.click('[data-tq=day][data-v="10"]'); g.click('[data-tq=day][data-v="10"]'); g.click('[data-tq=day][data-v="10"]'); t.bugs(); same(t, '過了三十天'); g.click('[data-tq=newmap]'); t.bugs(); g.click('[data-tq=side][data-v="500000"]'); check('換地圖時寫出整張多大', '9 公里 × 6 公里' in g.inner_text('.cw')); g.click('[data-tq=make]'); check('換成一格 500 公尺', t.st['side'] == 500000 and '500 公尺' in g.inner_text('.dt')); t.bugs(); g.click('[data-tq=exit]'); check('可以回到開頭', g.evaluate("document.querySelector('#start').classList.contains('on')")); t.end()
    t = P(p, 390, 844, flat=True); g = t.g; t.bugs(); q = t.cue('battle'); g.evaluate('k=>Domain.pick(k)', q['at']); t.bugs(); g.click('.ev [data-as=lead]'); t.ready(); t.ticks(60); t.bugs(); g.click('.ros [data-tq=grp][data-v="1"]'); check('手機寬度：選得到自己的隊伍', g.evaluate('Domain.U.own') == 1); g.click('.ros [data-tq=ord][data-v=hold]'); check('下令有效', t.st['on']['gr'][1]['od'] == 'hold' and t.st['on']['gr'][1]['by'] == 1); t.bugs(); t.leave(); t.bugs(); t.end()
    d = T.Realm(dict(seed='kid', side=1000000, me=dict(nm='小禾', sx='f', y=12))).save(); t = P(p, flat=True, save=json.dumps(d)); g = t.g; q = t.cue('battle'); g.evaluate('k=>Domain.pick(k)', q['at']); check('十二歲：戰場進不去，寫出原因', '滿十八歲才能去' in g.inner_text('.ev') and g.evaluate("[...document.querySelectorAll('.ev [data-tq=enter]')].every(b=>b.disabled)")); q = t.cue('rite'); g.evaluate('k=>Domain.pick(k)', q['at']); check('十二歲：祭祀可以看，不能主祭', g.evaluate("document.querySelectorAll('.ev [data-tq=enter]').length") == 1); t.end()
CORN = "S=>{const f=(o,a,b)=>{const p=o(a,b);return [p.x,p.y]};const v=Domain.V;v.draw(.05);return [f((a,b)=>v.proj(a,b),0,0),f((a,b)=>v.proj(a,b),v.S,0),f((a,b)=>v.proj(a,b),0,v.S)]}"
def scene(p):
    t = P(p); g = t.g; t.bugs(); q = t.cue('feast'); r, c = T.rc(q['at']); g.evaluate("([r,c])=>{Domain.M.near(r,c,9);Domain.M.draw(.05);Domain.M.draw(.05)}", [r, c]); hit = [g.evaluate("([r,c])=>{const p=Domain.M.spot(c+.5,r+.5),q=Domain.M.c.getBoundingClientRect(),h=Domain.M.hit(q.left+p.x,q.top+p.y);return h&&[h.r,h.c]}", [a, b]) for a, b in ((r, c), (r - 1, c), (r, c + 1), (r + 1, c - 1))]; check('沙盤：點在哪一格就選到哪一格', hit == [[r, c], [r - 1, c], [r, c + 1], [r + 1, c - 1]]); g.evaluate('k=>Domain.pick(k)', q['at']); t.bugs(); pts = [[137000, 260000], [512000, 500000], [905000, 777000]]
    for k, al, n in (('feast', 'see', 150), ('rite', 'lead', 180), ('fleet', 'lead', 260), ('battle', 'lead', 240)):
        q = t.cue(k); r, c = T.rc(q['at']); g.evaluate("([a,i,l])=>{Domain.pick(a);Domain.enter(a,i,l)}", [q['at'], q['i'], al]); t.ready(); t.stop(); nm = T.B['kind'][k]['name']; s = t.st; check(f'{nm}：場景邊長和格子一樣', g.evaluate('Domain.V.S') * 1000 == s['side']); L = T.L(s); f = T.frame(s, q['at'])['origin_mm']; h = g.evaluate("l=>l.map(([x,y])=>Domain.V.h(x/1e3,y/1e3))", pts); check(f'{nm}：畫出來的高度就是規則算的高度', all(abs(a * 1000 - L.height(f[0] + x, f[1] + y)) < 1e-6 for a, (x, y) in zip(h, pts)))
        g.evaluate("()=>{const v=Domain.V;v.look('all');v.fly=0;v.draw(.05);v.draw(.05)}"); a = g.evaluate(CORN, 0); m = g.evaluate("([r,c])=>{const M=Domain.M;M.w=0;M.size();M.over(r,c);M.draw(.02);const f=(x,z)=>{const p=M.spot(x,z);return [p.x,p.y]};return [f(c,r),f(c+1,r),f(c,r+1)]}", [r, c]); e = max(abs(a[i][j] - m[i][j] * (g.evaluate('Domain.V.w/Domain.M.w'))) for i in range(3) for j in range(2)); wide = a[1][0] - a[0][0]; check(f'{nm}：從地圖切進場景，那一格的邊對得上（差 {e:.0f} 像素，邊長 {wide:.0f}）', e < wide * .07)
        t.ticks(n); t.bugs(); check(f'{nm}：畫面上的人數和規則一樣', k == 'fleet' or g.evaluate("(()=>{const v=Domain.V;v.step(.1);return v.men.filter(m=>!m.dead).length===Domain.R.s.on.gr.reduce((a,g)=>a+g.n,0)})()")); g.evaluate("()=>{const v=Domain.V;v.look('me');v.step(.1);v.draw(.05);v.fx(.1);v.draw(.05)}")
        if k == 'feast':
            w = t.st['on']['me']; g.evaluate("()=>Domain.V.pick({x:Domain.R.s.on.me.x/1e3+20,z:Domain.R.s.on.me.y/1e3,g:-1,inn:true},{},0)"); t.ticks(8); check('點地面，人真的走過去', t.st['on']['me']['x'] - w['x'] > 9000); g.evaluate("()=>Domain.V.pick({x:-5,z:9,g:-1,inn:false},{},0)"); check('走到邊界會說明', '邊' in g.inner_text('#toast'))
        if k == 'battle':
            g.evaluate("()=>{const v=Domain.V;v.look('mid');for(let i=0;i<3;i++)v.draw(.05);Domain.V.pick({x:0,z:0,g:2,inn:true},{},0);const e=Domain.R.s.on.gr.findIndex(q=>q.sd===1&&q.n&&!['flee','gone'].includes(q.st));Domain.V.pick({x:0,z:0,g:e,inn:true},{},0)}"); o = t.st['on']['gr'][2]; check('帶兵：點自己的隊伍再點敵人，就去打', o['od'] == 'hit' and o['by'] == 1 or o['st'] in ('flee', 'gone')); t.bugs()
        t.leave(); t.bugs(); w = g.evaluate('Domain.U.left.mem'); z = w['now']; check(f'{nm}：離開後顯示卡裡全部歸零（拆之前 {w["was"]["geo"]} 個模型、{w["was"]["tex"]} 張貼圖）', all(v == 0 for v in z.values()) and w['was']['geo'] > 20); check(f'{nm}：畫布只剩地圖那一張', g.evaluate("document.querySelectorAll('#domain canvas').length") == 1); check(f'{nm}：留下的紀錄不到 1.2 KB（{g.evaluate("Domain.U.left.bytes")} 位元組）', g.evaluate('Domain.U.left.bytes') < 1200); g.evaluate('Domain.act.ok()')
    same(t, '四種場合都走過以後'); k = t.st['log'][-1]['at']; g.evaluate("k=>Domain.enter(k,0,'see')", k); t.ready(); t.stop(); check('再走進剛打完仗的地方，看得到留下的墳', g.evaluate("!!(Domain.V.old.grave&&Domain.V.old.grave.length)")); t.leave(); t.end()
def mem(p):
    t = P(p, 900, 600); g = t.g; H = "()=>{gc();gc();return performance.memory.usedJSHeapSize/1048576}"; g.evaluate("()=>{window.WR=[]}"); L = []; q = t.cue('feast'); k = q['at']
    for i in range(8):
        g.evaluate("k=>Domain.enter(k,0,'see')", k); t.ready(); g.evaluate("()=>{WR.push(new WeakRef(Domain.V),new WeakRef(Domain.V.scene),new WeakRef(Domain.V.r))}"); t.stop(); t.leave(); g.evaluate('Domain.act.ok()'); g.wait_for_timeout(120); L.append(round(g.evaluate(H), 1))
    print('    每次離開後的記憶體 MB：', L); check('進出八次，記憶體沒有越來越多', L[-1] - L[2] < 6); g.wait_for_timeout(300); g.evaluate(H); n = g.evaluate("WR.filter(w=>w.deref()).length"); check(f'舊場景的物件都被回收（還在的 {n} 個）', n <= 3); t.end()
def size(p):
    for S in (500000, 2000000, 5000000):
        t = P(p, 1100, 700, save=json.dumps(T.Realm(dict(seed='size', side=S)).save())); g = t.g
        for k in ('feast', 'battle', 'fleet'):
            q = t.cue(k); t0 = time.time(); g.evaluate("([a,i])=>Domain.enter(a,i,'see')", [q['at'], q['i']]); t.ready(); t.stop(); s = time.time() - t0; check(f'一格 {S // 1000} 公尺的{T.B["kind"][k]["name"]}：場景邊長 {g.evaluate("Domain.V.S"):.0f} 公尺，{s:.0f} 秒做好', g.evaluate('Domain.V.S') * 1000 == S); t.ticks(120); g.evaluate("()=>{const v=Domain.V;v.step(.1);v.draw(.05)}"); t.bugs(); t.leave(); check('全部歸零', all(v == 0 for v in g.evaluate('Domain.U.left.mem.now').values())); g.evaluate('Domain.act.ok()')
        t.end()
if __name__ == '__main__':
    with sync_playwright() as p:
        for n, f in (('flat', flat), ('scene', scene), ('mem', mem), ('size', size)):
            if part in (n, 'all'): print(f'== {n}', flush=True); f(p)
    print(f'{ok} 項 OK，{bad} 項有問題'); sys.exit(1 if bad else 0)
