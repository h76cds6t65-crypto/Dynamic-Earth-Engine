"""婚姻的畫面：用瀏覽器實際走過。用法：python3 -m tests.wed_ui 頁面.html
走完各階級的婚事，檢查步驟、聘禮、比較表、婚後的兩個人、3D 場面、引導。"""
import json, pathlib, sys, time
from playwright.sync_api import sync_playwright
from src import saga_candidate as S, valley_candidate as V
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']; page = str(pathlib.Path(sys.argv[1]).resolve()); ok = bad = 0
def check(n, x):
    global ok, bad
    ok += bool(x); bad += not x; print(('OK  ' if x else 'BAD ') + n, flush=True)
BUG = """()=>{const e=document.querySelector('#saga'),t=e.innerText,o=[];for(const w of ['undefined','NaN','null','[object','{'])if(t.includes(w))o.push(w);if(document.documentElement.scrollWidth>innerWidth+1)o.push('page-x');for(const q of ['.mid','.sm aside','.sp','.cmpb','.wtr','.gift'])for(const m of e.querySelectorAll(q))if(m.scrollWidth>m.clientWidth+1)o.push(q+'-x');return o}"""
class T:
    def __init__(s, p, w=1440, h=900, flat=True, teach=False, seed='wd'):
        s.b = p.chromium.launch(args=A); s.g = s.b.new_context(viewport=dict(width=w, height=h)).new_page(); s.err = []; s.B = []
        s.g.on('pageerror', lambda e: s.err.append(str(e)[:300])); s.g.on('console', lambda m: s.err.append(m.text[:200]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
        s.g.add_init_script(f"window.VALLEY_STILL=true;window.SAGA_SEED={json.dumps(seed)};" + ('window.VALLEY_FLAT=true;' if flat else '')); s.g.goto('file://' + page); s.g.evaluate("t=>{localStorage.clear();if(!t)localStorage.setItem('valley.saga.lessons.v1','{\"_off\":1}')}", teach); s.g.reload(); s.g.click('[data-act=saga]')
    def pick(s, **k): [s.g.click(f'[data-sg=pick][data-to={a}][data-set="{b}"]') for a, b in k.items()]
    st = property(lambda s: s.g.evaluate('Lifetime.state')); tip = property(lambda s: s.g.evaluate('window.__sgc'))
    def bugs(s): s.B += s.g.evaluate(BUG)
    def wait(s):
        for _ in range(600):
            if s.g.evaluate('!document.querySelector(".stage.wait")&&!Cast.pending()'): break
            time.sleep(.15)
    def end(s): check(f'沒有錯誤 {s.err[:3]}', not s.err); check(f'沒有缺字或超出 {sorted(set(s.B))}', not s.B); s.b.close()
def start(t, so, era, cls, sex=''): t.pick(so=so); t.pick(era=era); t.pick(cls=cls) if S.B['cls'][so][era].__len__() > 1 else None; t.pick(sex=sex) if sex else None; t.bugs(); t.g.click('[data-sg=born18]')
def through(t, pol='c'):
    n = 0; ks = []
    while n < 60:
        s = t.st
        if not s['wd']: break
        t.bugs(); k = s['wd']['steps'][s['wd']['n']]; ks.append(k); want = t.g.evaluate("p=>Saga.W.prefer(Lifetime.state,p)", pol); t.g.click(f'.wedp [data-sg=wed][data-k="{want}"]'); n += 1
    t.bugs(); return ks
def main(p):
    t = T(p); g = t.g; g.set_viewport_size(dict(width=1440, height=900)); t.pick(so='farm', era='iron', cls='lord'); a = g.inner_text('[data-sa=wset]'); check('開始畫面寫出地主要走 14 步', '14 步' in a and '六禮' in a); t.pick(cls='tenant'); b = g.inner_text('[data-sa=wset]'); check('佃農是 5 步，要先問主家', '5 步' in b and '主家' in b); t.pick(cls='bond'); check('奴婢是主人配的，2 步', '2 步' in g.inner_text('[data-sa=wset]'))
    g.click('[data-sg=cmp]'); r = g.locator('.cmpb section').count(); check('比較表列出同一個時代的每種人家', r == sum(len(S.B['cls'][so].get('iron', {})) for so in S.B['order'])); t.bugs(); check('標出你家', g.locator('.cmpb section.me').count() == 1)
    for e in ('stone', 'song', 'clean', 'now'): g.click(f'[data-sg=cera][data-to={e}]'); t.bugs(); check(f'換到{e}，數目對', g.locator('.cmpb section').count() == sum(len(S.B['cls'][so].get(e, {})) for so in S.B['order']))
    g.keyboard.press('Escape'); check('Esc 關掉比較表，還在開始畫面', g.locator('.cmpw').count() == 0 and g.locator('[data-sa=wset]').count() == 1); t.end()
    seen = {}
    for so, era, cls, sex, w, h in [('farm', 'iron', 'lord', 'm', 1440, 900), ('farm', 'iron', 'lord', 'f', 1920, 1080), ('farm', 'iron', 'tenant', 'm', 1366, 768), ('farm', 'iron', 'bond', 'f', 1280, 720), ('farm', 'song', 'lord', 'f', 1024, 700), ('farm', 'song', 'tenant', 'm', 390, 844), ('forage', 'iron', 'common', 'm', 1440, 900), ('tribe', 'iron', 'common', 'm', 1366, 768), ('herd', 'iron', 'common', 'm', 1440, 900), ('herd', 'song', 'chief', 'f', 1280, 720), ('town', 'clean', 'official', 'f', 1440, 900), ('town', 'clean', 'labor', 'm', 390, 844), ('farm', 'stone', 'owner', 'f', 1024, 700), ('town', 'now', 'official', 'f', 1440, 900), ('farm', 'now', 'tenant', 'm', 390, 844), ('tribe', 'now', 'common', 'f', 1366, 768), ('herd', 'now', 'common', 'm', 1280, 720)]:
        t = T(p, w, h, seed=f'w{so}{era}{cls}'); start(t, so, era, cls, sex); s = t.st; check(f'{so} {era} {cls} {sex} {w}x{h}：從十八歲開始說親', bool(s['wd']) and s['wd']['me'] == 1); ks = []
        for _ in range(30):
            if t.st['wd']: ks = through(t)
            s = t.st
            if s['over'] or s['who'] and s['p'][s['who']]['sp']: break
            t.g.click('[data-sg=seek]') if t.g.locator('[data-sg=seek]').count() and not s['ev'] else [t.g.locator('.evc .opt').first.click() if t.st['ev'] else t.g.click('[data-sg=labauto]') if t.st['lab'].get('x') else t.g.keyboard.press(' ')]
        seen[so, era, cls, sex] = ks; s = t.st
        if s['who'] and s['p'][s['who']]['sp']: check(f'  走完 {len(ks)} 步，成了家', t.g.locator('.cpl').count() == 1); x = t.g.inner_text('.mid'); check('  寫出走了幾步', '走了' in x and '走了 0 步' not in x) if t.g.locator('.wdone').count() else None
        d = t.g.evaluate("JSON.parse(localStorage.getItem('valley.saga.v1'))"); check('  存檔在 Python 重播相同', V.digest(S.Life.load(d).s) == d['digest']); t.end()
    check('地主走的步驟比佃農多', len(seen['farm', 'iron', 'lord', 'm']) > len(seen['farm', 'iron', 'tenant', 'm'])); check('佃農要問主家，地主不用', 'lord' in seen['farm', 'iron', 'tenant', 'm'] and 'lord' not in seen['farm', 'iron', 'lord', 'm'])
    t = T(p, flat=False, teach=True, seed='wfarmironlord'); t.g.click('#sgc [data-sg=never]') if False else None
    while t.tip: t.g.click('#sgc [data-sg=ok]')
    start(t, 'farm', 'song', 'lord', 'f'); t.wait(); les = []; props = set(); crown = 0
    for _ in range(60):
        while t.tip: les.append(t.tip); t.bugs(); t.g.click('#sgc [data-sg=ok]')
        s = t.st
        if not s['wd']: break
        k = s['wd']['steps'][s['wd']['n']]; pr = t.g.evaluate('(Cast.stage().pr||[]).length'); props.add(k) if pr else None; crown |= t.g.evaluate("Cast.stage().P.some(p=>p.g.userData.o.wed&&(p.g.userData.o.wed.veil||p.g.userData.o.wed.crown))") and k in ('up', 'door', 'bow', 'cup')
        want = t.g.evaluate("Saga.W.prefer(Lifetime.state,'c')"); t.g.click(f'.wedp [data-sg=wed][data-k="{want}"]'); t.wait()
    while t.tip: les.append(t.tip); t.g.click('#sgc [data-sg=ok]')
    check(f'引導講過步驟、兩家人、聘禮 {les}', {'wway', 'wbars'} <= set(les)); check(f'婚禮有東西看 {sorted(props)}', len(props) >= 3); check('新娘有蓋頭或花冠', bool(crown)); t.end()
with sync_playwright() as p: main(p)
print(f'{ok} OK, {bad} BAD'); sys.exit(bool(bad))
