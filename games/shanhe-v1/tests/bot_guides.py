"""機器人只點亮起來的地方，用電腦版畫面把每個身分玩完一整年，再用窄視窗玩一次。檢查引導不會卡住、畫面不出錯。"""
import json, sys, pathlib
from playwright.sync_api import sync_playwright
from tools.build_web import build
LESSONS = [l['id'] for l in json.loads(pathlib.Path('content/valley/guides.json').read_text('utf-8'))['lessons']]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
def draft_save():
    from src import valley_candidate as V
    g = V.Game('river-valley-1', 'ye-lan'); g.send('policy', dict(kind='EXPAND', v='A', ex='zhou-mu', lv=2)); g.send('step'); return g.save()
def tired_save():
    from src import valley_candidate as V
    g = V.Game('river-valley-1', 'lu-yuan')
    while g.s['people']['lu-yuan']['load'] < 780:
        for i in sorted(g.s['ev']): g.send('choose', dict(id=i, k=V.EV['events'][g.s['ev'][i]['e']]['opts'][-1]['k']))
        while g.s['slots'] and not g.s['road'] and g.s['people']['lu-yuan']['load'] < 800: g.send('haul')
        if g.s['people']['lu-yuan']['load'] < 780: g.send('step')
    g.send('step'); return g.save()
def ship_save():
    from src import valley_candidate as V
    g = V.Game('river-valley-1', 'lu-yuan')
    while not any(c['st'] == 'ACCEPT' for c in g.s['contracts'].values()):
        if g.s['t'] == 1: g.send('offer', dict(buyer='B', q=20, price=12))
        for i in sorted(g.s['ev']): g.send('choose', dict(id=i, k=V.EV['events'][g.s['ev'][i]['e']]['opts'][-1]['k']))
        g.send('step')
    return g.save()
def play(ctx, who, page_url, limit=900, save=None, only=None):
    g = ctx.new_page(); g.add_init_script('window.VALLEY_FLAT = true'); errs = []; g.on('pageerror', lambda e: errs.append(str(e)[:300])); g.on('console', lambda m: errs.append(m.text[:200]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
    g.goto(page_url); g.evaluate("localStorage.clear()"); 
    if save: g.evaluate("([s,l])=>{localStorage.setItem('valley.save.v1',JSON.stringify(s));localStorage.setItem('valley.lessons.v1',JSON.stringify(l))}", [save, {i: 1 for i in LESSONS if i != only}])
    g.reload()
    if who == 'me' and not save: g.click('[data-act=maker]'); g.click('#maker nav [data-set=place]'); g.click('#maker [data-to=preg][data-set="15"]')
    elif not save: g.click(f'[data-act=pickme][data-to={who}]')
    g.click('[data-act=resume]' if save else '[data-act=mkgo]' if who == 'me' else f'[data-act=play][data-to={who}]'); trail = []; same = 0; last = None; shots = 0
    for _ in range(limit):
        c = g.evaluate('window.__coach')
        if g.locator('#sheet .card h2', has_text='這一年').count() and g.locator('[data-act=next]').is_disabled(): break
        if c:
            key = (c['id'], c['n'], c['anchor'], g.evaluate("document.querySelector('.slots').getAttribute('aria-label')+(document.querySelector('.date b')||document.querySelector('#top small')).textContent")); same = same + 1 if key == last else 0; last = key
            if same > 6: errs.append(f'STUCK {c}'); break
            if not trail or trail[-1][:2] != [c['id'], c['n']]: trail.append([c['id'], c['n'], c['anchor']])
            if OUT and shots < 40 and same == 0: g.wait_for_timeout(260); g.screenshot(path=str(OUT / f'{who}-{g.viewport_size["width"]}-{shots:02d}.png')); shots += 1
            if c['ack']: g.click('[data-act=ack]')
            else: g.locator(f'[data-anchor="{c["anchor"]}"]:visible').first.click(timeout=3000); g.wait_for_timeout(40)
        elif g.locator('#dialog.on').count(): g.click('[data-act=yes], [data-act=no]')
        elif g.locator('#sheet [data-act=heir]').count(): g.locator('#sheet [data-act=heir]').first.click()
        elif g.locator('#sheet [data-act=nameless]').count(): g.click('#sheet [data-act=nameless]')
        elif g.locator('#sheet [data-act=namekid]').count(): g.locator('#sheet [data-act=pickname]').first.click(); g.click('#sheet [data-act=namekid]')
        elif g.locator('#sheet [data-op=labor]:not([disabled])').count(): a = g.locator('#sheet [data-anchor="labor.auto"]'); (a if a.count() else g.locator('#sheet [data-op=labor]:not([disabled])').first).click()
        elif g.locator('#sheet.on').count():
            o = g.locator('#sheet .pick > button[data-op=choose]:not([disabled])'); (o.first if o.count() else g.locator('[data-anchor="sheet.close"]')).click()
        else:
            hot = g.locator('.todo button.hot[data-to^="event"], .todo button.hot[data-op]'); (hot.first if hot.count() else g.locator('[data-act=next]')).click()
    r = g.evaluate("({lessons:JSON.parse(localStorage.getItem('valley.lessons.v1')||'{}'),save:JSON.parse(localStorage.getItem('valley.save.v1'))})"); wide = g.evaluate("document.documentElement.scrollWidth>innerWidth")
    if OUT: g.screenshot(path=str(OUT / f'{who}-{g.viewport_size["width"]}-end.png'))
    g.close(); return dict(who=who, errors=errs, wide=wide, lessons=sorted(k for k, x in r['lessons'].items() if x == 1), trail=trail, save=r['save'])
if __name__ == '__main__':
    p = pathlib.Path('/tmp/valley_bot.html'); p.write_text(build(), 'utf-8'); need = {l['id']: l['who'] for l in json.loads(pathlib.Path('content/valley/guides.json').read_text('utf-8'))['lessons']}; bad = 0; got = set()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for who, (w, h) in (('me', (1440, 900)), ('shen-he', (1440, 900)), ('ye-lan', (1366, 768)), ('lu-yuan', (1920, 1080)), ('observer', (1024, 700)), ('me', (390, 844))):
            c = b.new_context(viewport=dict(width=w, height=h), has_touch=w < 500, is_mobile=w < 500); r = play(c, who, p.as_uri()); c.close(); got |= set(r['lessons']); end = r['save']['cmds'][-1:]
            from src import valley_candidate as V
            same = V.Game.load(r['save']).s; print(who, f'{w}x{h}', 'errors', r['errors'], 'overflow', r['wide'], 'year', same['t'], 'python digest OK', 'lessons', r['lessons'], [x['ok'] for x in V.goals(same, same['ctrl'])], 'deaths', V.flag(same, 'deaths')); bad += len(r['errors']) + r['wide'] + (same['t'] < 36)
        from tests import scenes; lost = scenes.find('still'); lost.send('labor', dict(id=next(iter(lost.s['labor'])), k='name', name='')); lost.send('step')
        for only, save in (('L08', draft_save()), ('L14', tired_save()), ('L06', ship_save()), ('L27', scenes.find('trans').save()), ('L28', lost.save())):
            c = b.new_context(viewport=dict(width=1440, height=900)); g_who = V.Game.load(save).s['ctrl']; r = play(c, g_who, p.as_uri(), 6, save, only); c.close(); ok = [t[0] for t in r['trail'][:1]] == [only] and V.Game.load(r['save'])
            print('prepared', only, 'errors', r['errors'], 'shown', r['trail'][:2], 'commands added', len(r['save']['cmds']) - len(save['cmds'])); got |= {only} if ok and not r['errors'] and len(r['save']['cmds']) > len(save['cmds']) else set(); bad += len(r['errors'])
        b.close()
    print('never appeared', sorted(set(need) - got)); sys.exit(bool(bad or set(need) - got))
