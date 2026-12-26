"""一輩子：用瀏覽器實際玩。用法：python3 -m tests.saga_ui 頁面.html [play|look|all]
play：每個社會各玩幾代，隨機做決定，檢查錯誤、缺字、橫向捲動、存檔重播。look：固定種子的畫面檢查。"""
import json, random, sys, time
from playwright.sync_api import sync_playwright
from src import saga_candidate as S, valley_candidate as V
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']; page, part = sys.argv[1], (sys.argv + ['all'])[2]; ok = bad = 0
def check(n, x):
    global ok, bad
    ok += bool(x); bad += not x; print(('OK  ' if x else 'BAD ') + n, flush=True) if not x or part != 'play' else None
class T:
    def __init__(s, p, w=1440, h=900, flat=True, teach=False, seed='bot'):
        s.b = p.chromium.launch(args=A); s.g = s.b.new_context(viewport=dict(width=w, height=h)).new_page(); s.err = []
        s.g.on('pageerror', lambda e: s.err.append(str(e)[:300])); s.g.on('console', lambda m: s.err.append(m.text[:200]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
        s.g.add_init_script(f"window.VALLEY_STILL=true;window.SAGA_SEED={json.dumps(seed)};" + ('window.VALLEY_FLAT=true;' if flat else '')); s.g.goto('file://' + page); s.g.evaluate("t=>{localStorage.clear();if(!t)localStorage.setItem('valley.saga.lessons.v1','{\"_off\":1}')}", teach); s.g.reload(); s.g.click('[data-act=saga]')
    def pick(s, **k): [s.g.click(f'[data-sg=pick][data-to={a}][data-set="{b}"]') for a, b in k.items()]
    st = property(lambda s: s.g.evaluate('Lifetime.state'))
    def bugs(s): return s.g.evaluate("""()=>{const e=document.querySelector('#saga'),t=e.innerText,o=[];for(const w of ['undefined','NaN','null','[object','{'])if(t.includes(w))o.push(w);if(document.documentElement.scrollWidth>innerWidth+1)o.push('page-x');for(const q of ['.mid','.sm aside','.sp','.cmpb','.wtr']){const m=e.querySelector(q);if(m&&m.scrollWidth>m.clientWidth+1)o.push(q+'-x')}for(const b of e.querySelectorAll('button'))if(b.offsetParent&&!b.innerText.trim()&&!b.getAttribute('aria-label'))o.push('empty-button');return o}""")
    def wait(s):
        for _ in range(600):
            if s.g.evaluate('!document.querySelector(".stage.wait")&&!Cast.pending()'): break
            time.sleep(.2)
    def end(s): s.b.close()
def play(p):
    seen = set(); L = [('forage', 'stone', 'common', 1440, 900), ('tribe', 'iron', 'common', 1440, 900), ('tribe', 'clean', 'head', 1024, 700), ('farm', 'song', 'tenant', 1366, 768), ('farm', 'iron', 'bond', 1920, 1080), ('herd', 'song', 'hand', 1440, 900), ('town', 'song', 'merchant', 390, 844), ('town', 'clean', 'labor', 1280, 720)]
    for so, era, cls, w, h in L:
        r = random.Random(so + era + cls); t = T(p, w, h, seed=f'{so}{era}{cls}'); t.pick(so=so, era=era, cls=cls); t.g.click('[data-sg=born]'); lives = n = wn = 0; B = []; gen = 1
        while n < 190:
            n += 1; s = t.st; gen = max(gen, s['gen']); x = t.bugs(); B += x; seen |= {e['k'] for e in s['ev']}
            if n % 23 == 0: [(t.g.click(f'[data-sg=tab][data-to={k}]'), B.extend(t.bugs())) for k in ('fam', 'day', 'life')]
            if s['lab'].get('x'): (t.g.keyboard.press(str(r.randint(1, 4))) if r.random() < .6 else t.g.click('[data-sg=labauto]')); continue
            if s['over']:
                lives += 1; b = t.g.locator('.heirs button')
                if s['end'] or not b.count(): break
                b.nth(r.randrange(b.count())).click(); continue
            if s['wd']: wn += 1; o = t.g.locator('.wedp .opt,.wedp .mates button'); (o.nth(r.randrange(o.count())).click() if r.random() < .8 else t.g.click('[data-sg=wedauto]')); continue
            if s['mr']: B += [] if t.g.locator('.cpl').count() or not s['p'][s['who']]['sp'] else ['no-couple']
            if s['ev']: o = t.g.locator('.evc').first.locator('.opt,.mates button'); o.nth(r.randrange(o.count())).click(); continue
            if r.random() < .2: a = t.g.locator('[data-sg=aim]'); a.nth(r.randrange(a.count())).click(); continue
            if r.random() < .12: t.g.click('[data-sg=fast]'); continue
            t.g.keyboard.press(' ')
        d = t.g.evaluate("JSON.parse(localStorage.getItem('valley.saga.v1'))"); same = V.digest(S.Life.load(d).s) == d['digest']; check(f'{so} {era} {cls} {w}x{h}: {n} 步、婚事 {wn} 步、{lives} 個人、第 {gen} 代、存檔在 Python 重播相同', same); check(f'{so} {era} {cls} 沒有錯誤 {t.err[:3]}', not t.err); check(f'{so} {era} {cls} 沒有缺字或超出 {sorted(set(B))}', not B); t.end()
    print('遇到過的事', len(seen), '/', len(S.EV))
def look(p):
    t = T(p, flat=False, teach=True, seed='demo1'); t.wait(); g = t.g; tip = lambda: g.evaluate('window.__sgc'); check('開始畫面有五種社會', g.locator('.socs button').count() == 5); check('引導先講一百個點', tip() == 'odds'); g.click('#sgc [data-sg=ok]')
    a = g.inner_text('.odds2'); t.pick(so='town', era='clean', cls='official'); check('換地方，活下來的人數會變', g.inner_text('.odds2') != a); t.pick(so='forage'); check('狩獵採集沒有階級可選', g.locator('[data-to=cls]').count() == 1); t.pick(so='town', era='iron'); check('奴婢只在有奴婢的時代', g.locator('[data-set=bond]').count() == 1); t.pick(era='clean'); check('消毒之後沒有奴婢', g.locator('[data-set=bond]').count() == 0)
    t.pick(so='tribe', era='iron', cls='common'); g.click('[data-sg=born]'); t.wait(); check('出生由大人決定', '這是你的出生' in g.inner_text('.mid')); check('引導：你的出生', tip() == 'lab'); g.keyboard.press('Enter'); g.click('[data-sg=labauto]'); t.wait(); s = t.st; check('生下來了', s['who'] and not s['over']); check('舞台上有媽媽抱著孩子', g.evaluate('Cast.stage().P.some(p=>p.g.userData.o.infant)')); les = set()
    for _ in range(60):
        x = tip()
        if x: les.add(x); g.click('#sgc [data-sg=ok]'); continue
        s = t.st
        if any(e['k'] == 'brow' for e in s['ev']): break
        if s['lab'].get('x'): g.click('[data-sg=labauto]')
        elif s['wd']: g.click('[data-sg=wedauto]')
        elif s['ev']: g.locator('.evc .opt').first.click()
        else: g.keyboard.press(' ')
    check(f'引導出現過 {sorted(les)}', {'risk', 'ev', 'aim', 'pass'} <= les); s = t.st; w = s['who']; check('活到要刺平安紋的年紀', any(e['k'] == 'brow' for e in s['ev'])); check('說明是家裡的人替你決定', '家裡的人替你決定' in g.inner_text('.evc')); x = tip(); check('引導：臉上的第一道紋', x in ('brow', None) or x == 'auto')
    while tip(): g.click('#sgc [data-sg=ok]')
    c = g.locator('.evc', has_text='臉上的第一道紋'); check('刺紋的危險寫出來', '千分之 3' in c.inner_text()); c.locator('.opt').first.click(); t.wait(); check('紋進了狀態', 'brow' in t.st['p'][w]['mk']); check('3D 臉上有紋', g.evaluate("w=>Cast.stage().P.some(p=>(p.g.userData.o.marks||[]).includes('brow')&&p.g.userData.o.age<9)", w)); g.click('[data-to="1"]'); g.click('[data-sg=tab][data-to=day]'); check('同一天出生的有七個地方', g.locator('.tb .fm').count() == 7); g.click('[data-sg=tab][data-to=fam]'); check('家人頁有走了的人或住在一起的人', '住在一起' in g.inner_text('.tb')); check('沒有臉的小孩排在自己的位置上', g.evaluate("[...document.querySelectorAll('.tb .fm>i.nof')].every(e=>{const a=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();return a.x>=b.x-1&&a.y>=b.y-1})")); g.click('[data-sg=menu]'); g.click('[data-sg=resume]'); check('可以接著上次繼續', t.st['who'] == w); g.select_option('.sh select', 'c')
    for _ in range(130):
        s = t.st
        if s['over']: break
        while tip(): g.click('#sgc [data-sg=ok]')
        g.click('[data-sg=labauto]') if s['lab'].get('x') else g.click('[data-sg=wedauto]') if s['wd'] else g.click('[data-sg=pass]')
    t.wait(); check('自動過完一生', t.st['over']); m = g.inner_text('.mid'); check('走了以後可以選下一個人', '接下來，你是誰' in m or t.st['end']); check('告別的畫面有燈', g.evaluate('Cast.stage().pr.length>0'))
    if g.locator('.heirs button').count(): o = t.st['who']; g.locator('.heirs button').first.click(); check('換人接著過', t.st['who'] != o or t.st['lab'])
    g.keyboard.press('Escape'); g.click('[data-sg=exit]'); check('回得到河谷一年', g.locator('#start.on').count() == 1 and '河谷一年' in g.inner_text('#start')); check(f'沒有錯誤 {t.err[:3]}', not t.err); t.end()
with sync_playwright() as p:
    if part in ('look', 'all'): look(p)
    if part in ('play', 'all'): play(p)
print(f'{ok} OK, {bad} BAD'); sys.exit(bool(bad))
