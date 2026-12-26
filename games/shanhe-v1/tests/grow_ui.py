"""長大的畫面：一天的時間、身高線、別的孩子、每一種活動的 3D 場面。用法：python3 -m tests.grow_ui 頁面.html [all|ui|scene]
ui：面板、比較、引導、手機寬度、現代的婚事。scene：把每一種活動排一次，不能有錯誤，人不能陷進地裡或飄起來。"""
import json, pathlib, sys, time
from playwright.sync_api import sync_playwright
from src import saga_candidate as S, valley_candidate as V
page, part = str(pathlib.Path(sys.argv[1]).resolve()), (sys.argv + ['all'])[2]; ok = bad = 0; A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
def check(n, x):
    global ok, bad
    ok += bool(x); bad += not x; print(('OK  ' if x else 'BAD ') + n, flush=True)
LIFE = """([o,age,want])=>{for(let k=0;k<160;k++){const g=new Saga.Life({...o,seed:o.seed+k,die:1});for(let i=0;i<300&&!g.s.over;i++){const s=g.s;if(Saga.going(s)){g.send('labauto');continue}if(Saga.W.on(s)){if(want&&s.wd.me)return g.save();g.send('wedauto',{by:'c'});continue}if(!want&&s.who&&Saga.yr(s,s.who)>=age)return g.save();g.send('pass',{by:'c'})}}return null}"""
class T:
    def __init__(s, p, w=1440, h=900, flat=True, teach=False):
        s.b = p.chromium.launch(args=A); s.g = s.b.new_context(viewport=dict(width=w, height=h)).new_page(); s.err = []
        s.g.on('pageerror', lambda e: s.err.append(str(e)[:300])); s.g.on('console', lambda m: s.err.append(m.text[:200]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
        s.g.add_init_script("window.VALLEY_STILL=true;" + ('window.VALLEY_FLAT=true;' if flat else '')); s.g.goto('file://' + page); s.g.evaluate("t=>{localStorage.clear();if(!t)localStorage.setItem('valley.saga.lessons.v1','{\"_off\":1}')}", teach); s.g.reload(); s.g.click('[data-act=saga]')
    def open(s, so, era, cls, sex, age, want=0): sv = s.g.evaluate(LIFE, [dict(seed='gu', so=so, era=era, cls=cls, sex=sex), age, want]); assert sv, (so, era, cls, age); s.g.evaluate('x=>Lifetime.open({save:x})', sv); s.wait()
    st = property(lambda s: s.g.evaluate('Lifetime.state'))
    def bugs(s): return s.g.evaluate("""()=>{const e=document.querySelector('#saga'),t=e.innerText,o=[];for(const w of ['undefined','NaN','null','[object','{'])if(t.includes(w))o.push(w);if(document.documentElement.scrollWidth>innerWidth+1)o.push('page-x');for(const q of ['.mid','.sm aside','.sp','.cmpb','.cmph'])for(const m of e.querySelectorAll(q))if(m.scrollWidth>m.clientWidth+1)o.push(q+'-x');return o}""")
    def wait(s):
        for _ in range(900):
            if s.g.evaluate('!document.querySelector(".stage.wait")&&!Cast.pending()'): break
            time.sleep(.1)
def ui(p):
    t = T(p); g = t.g
    for era in S.B['eras']['farm'] if type(S.B['eras']) is dict else ['iron', 'song', 'clean', 'now']:
        t.g.evaluate("Lifetime.open()"); g.click('[data-sg=pick][data-to=so][data-set=farm]'); g.click(f'[data-sg=pick][data-to=era][data-set={era}]'); check(f'開始畫面 {era}：四段年紀的一天', g.locator('[data-sa=gset] .hrs').count() == 4 and not t.bugs())
    for so, era, cls, sex, age, w, h in [('farm', 'song', 'owner', 'm', 9, 1440, 900), ('farm', 'song', 'tenant', 'f', 12, 390, 844), ('town', 'now', 'official', 'f', 15, 1280, 720), ('forage', 'stone', 'common', 'm', 6, 1024, 700), ('tribe', 'clean', 'common', 'f', 11, 1366, 768), ('herd', 'now', 'hand', 'm', 13, 390, 844)]:
        g.set_viewport_size(dict(width=w, height=h)); t.open(so, era, cls, sex, age); s = t.st; b = g.locator('.grow'); check(f'{so} {era} {cls} {age} 歲 {w}x{h}：有長大的面板', b.count() == 1 and g.locator('.grow .hrs i').count() >= 2 and g.locator('.hch path.me').count() == 1); check(f'  沒有缺字或超出 {t.bugs()}', not t.bugs()); tot = sum(int(x) for x in g.locator('.grow .hrs em').all_inner_texts()); check('  一天合起來 12 小時', tot == 12); me = g.evaluate("document.querySelector('.hch path.me').getAttribute('d').split('L').length"); check('  身高線一年一點', me == S.yr(s, s['who']) + 1)
        while t.st['ev']: g.locator('.evc .opt').first.click()
        if g.locator('[data-sg=aim][data-k=play]').count() and not t.st['over'] and not t.st['lab']: a = g.locator('.grow .hrs em').all_inner_texts(); g.click('[data-sg=aim][data-k=play]'); c = g.locator('.grow .hrs em').all_inner_texts(); check(f'  選「去玩」，時間會挪 {a}→{c}', int(c[-1]) >= int(a[-1]))
        if g.locator('[data-sg=gcmp]').count():
            g.click('[data-sg=gcmp]'); n0 = g.locator('.cmpb section').count(); check('  比較表打得開', n0 >= 5 and g.locator('.cmpb .me').count() == 1)
            for e in ('stone', 'iron', 'song', 'clean', 'now'): g.click(f'[data-sg=gset][data-to=gera][data-set={e}]'); check(f'  {e}：每一種人家都在', g.locator('.cmpb section').count() == sum(len(S.B['cls'][q].get(e, {})) for q in S.B['order']) and not t.bugs())
            for k in range(4): g.click(f'[data-sg=gset][data-to=gbd][data-set="{k}"]')
            g.click('[data-sg=gset][data-to=gsx][data-set=f]'); check('  換年紀和男女也沒有壞', not t.bugs()); g.keyboard.press('Escape'); check('  按 Esc 關上', g.locator('.cmpbg').count() == 0)
    for so, cls, sex in [('town', 'artisan', 'f'), ('town', 'official', 'm'), ('farm', 'tenant', 'm'), ('tribe', 'common', 'f'), ('herd', 'common', 'm'), ('forage', 'common', 'f')]:
        t.open(so, 'now', cls, sex, 18, 1); B = []; n = 0
        while t.st['wd'] and n < 24: n += 1; B += t.bugs(); o = g.locator('.wedp .opt,.wedp .mates button'); o.first.click()
        s = t.st; check(f'現代 {so} {cls} {sex}：婚事走了 {n} 步，沒有缺字 {B[:2]}', n >= 4 and not B); y = [(h[0] - a['b']) // 4 for a in s['p'].values() for h in a['hist'] if h[1] == 'wed']; check(f'  成家年齡 {y}', all(q >= 20 for q in y)); d = g.evaluate("JSON.parse(localStorage.getItem('valley.saga.v1'))"); check('  存檔在 Python 重播相同', V.digest(S.Life.load(d).s) == d['digest'])
    check(f'沒有錯誤 {t.err[:3]}', not t.err); t.b.close()
    t = T(p, teach=True); t.open('farm', 'song', 'owner', 'f', 8); les = []
    for _ in range(40):
        x = t.g.evaluate('window.__sgc')
        if x: les.append(x); t.g.click('#sgc [data-sg=ok]'); continue
        s = t.st
        if s['over'] or {'grow', 'gcmp'} <= set(les): break
        if s['lab']: t.g.click('[data-sg=labauto]')
        elif s['ev']: t.g.locator('.evc .opt').first.click()
        else: t.g.keyboard.press(' ')
    check(f'引導講到長大 {les}', {'grow', 'gcmp'} <= set(les)); t.b.close()
def scene(p):
    t = T(p, 900, 700, flat=False); g = t.g; g.evaluate("window.__d=SagaScene.daily;window.__r={...SagaScene.RK};window.__one=k=>{SagaScene.daily=k?()=>k:window.__d;for(const x in SagaScene.RK)delete SagaScene.RK[x]}")
    kinds = sorted({k for k in g.evaluate('Object.values(window.__r)') if k and k != 'face'} | {'toddle', 'weave', 'party', 'meal', 'spar', 'shoot', 'rest', 'haul', 'track', 'sheep'}); L = [('forage', 'iron', 'common', 'f', 8), ('tribe', 'song', 'common', 'm', 12), ('farm', 'song', 'owner', 'f', 10), ('farm', 'now', 'tenant', 'm', 9), ('herd', 'iron', 'common', 'm', 11), ('town', 'song', 'artisan', 'm', 30), ('town', 'clean', 'labor', 'f', 13), ('town', 'now', 'official', 'f', 34)]
    for j, k in enumerate(kinds):
        for q in (L[j % 8], L[(j + 3) % 8]):
            g.evaluate('k=>__one(k)', k); t.open(*q); r = g.evaluate("""()=>{const S=Cast.stage(),o=[];const P=[...S.P,...(S.C||[])];for(const p of P){if(p.g.userData.o?.infant)continue;const b=p.g.userData.bones||[];let lo=1e9;p.g.updateMatrixWorld(true);for(const x of b){if(/foot|toe/.test(x.name)){lo=Math.min(lo,x.matrixWorld.elements[13])}}if(b.length&&!p.fol&&(lo<-1.2||lo>3.2))o.push([+lo.toFixed(2)])}return {n:P.length,o,s:S.shown?1:0}}"""); check(f'{k}・{q[0]} {q[1]} {q[2]} {q[4]} 歲：{r["n"]} 個人 {r["o"][:3]} {t.err[:2]}', r['n'] >= 1 and not r['o'] and not t.err); t.err.clear()
    t.b.close()
with sync_playwright() as p:
    if part in ('ui', 'all'): ui(p)
    if part in ('scene', 'all'): scene(p)
print(f'{ok} OK, {bad} BAD'); sys.exit(bool(bad))
