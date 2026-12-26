"""電腦版的滑鼠與鍵盤：停留說明、右鍵選單、快捷鍵、焦點、3D 河谷的拖曳與縮放。python3 -m tests.desk_ui"""
import pathlib, sys, time
from playwright.sync_api import sync_playwright
from src import valley_candidate as V
from tools.build_web import build
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']; bad = []
def ok(name, x):
    print('OK ' if x else 'BAD', name)
    if not x: bad.append(name)
def save(n=2):
    g = V.Game('river-valley-1', 'ye-lan')
    for _ in range(n):
        for i in sorted(g.s['ev']): g.send('choose', dict(id=i, k=V.EV['events'][g.s['ev'][i]['e']]['opts'][0]['k']))
        g.send('talk', dict(to='bob')); g.send('step')
    return g.save()
def open_page(b, url, w, h, flat, sv):
    c = b.new_context(viewport=dict(width=w, height=h)); g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: bad.append(str(e)[:300]) or print('ERR', e))
    g.add_init_script('window.VALLEY_STILL=true;' + ('window.VALLEY_FLAT=true;' if flat else '')); g.goto(url); g.evaluate("s=>{localStorage.setItem('valley.save.v1',JSON.stringify(s));localStorage.setItem('valley.lessons.v1',JSON.stringify({_off:true}))}", sv); g.reload(); g.click('[data-act=resume]'); return g
def main():
    p = pathlib.Path('/tmp/valley_desk.html'); p.write_text(build(), 'utf-8'); url = p.as_uri(); T = lambda g: g.inner_text('.date b'); on = lambda g, s: g.locator(s + '.on').count() == 1
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS); g = open_page(b, url, 1440, 900, True, save())
        g.hover('[data-tip="res:grain"]'); g.wait_for_timeout(400); ok('停在糧上有說明', on(g, '#hover') and '每旬要吃' in g.inner_text('#hover')); g.mouse.move(500, 500); g.wait_for_timeout(100); ok('移開就收起', not on(g, '#hover'))
        g.keyboard.press('3'); ok('按 3 到人物', g.locator('.plist').count() == 1); g.hover('[data-anchor="person.bob"]'); g.wait_for_timeout(400); ok('停在人上有近況', on(g, '#hover') and '信任' in g.inner_text('#hover'))
        g.click('[data-anchor="person.bob"]', button='right'); ok('右鍵開選單', on(g, '#ctx') and '拉攏' in g.inner_text('#ctx') and '%' in g.inner_text('#ctx')); r = g.evaluate("(()=>{const r=document.querySelector('#ctx').getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()"); ok('選單在畫面內', r)
        g.keyboard.press('ArrowDown'); g.keyboard.press('Enter'); g.wait_for_timeout(100); ok('方向鍵選單、Enter 執行', not on(g, '#ctx') and '聊' in g.inner_text('#toast')); g.click('[data-anchor="person.bob"]', button='right'); g.keyboard.press('Escape'); ok('Esc 關選單', not on(g, '#ctx'))
        g.click('[data-anchor="person.bob"]'); ok('左鍵開人物視窗，不擋住清單', g.locator('#sheet.dock .card.dock').count() == 1 and g.locator('.plist').is_visible()); g.hover('[data-tip^="act:sway"]'); g.wait_for_timeout(400); ok('停在操作上有算法', '親近' in g.inner_text('#hover'))
        t = T(g); g.mouse.move(500, 500); g.keyboard.press('Space'); ok('空白鍵過一旬', T(g) != t)
        while g.locator('#sheet .pick > button[data-op=choose]').count(): g.keyboard.press('1'); g.wait_for_timeout(50)
        ok('數字鍵決定事件', not g.locator('#sheet .pick > button[data-op=choose]').count()); g.keyboard.press('Escape'); g.keyboard.press('Escape'); ok('Esc 一層層關', g.locator('#sheet.on').count() == 0 and g.locator('#rail [aria-current=page]').get_attribute('data-to') == 'map')
        t = T(g); g.keyboard.press('Shift+Space'); ok('Shift＋空白鍵快轉', T(g) != t)
        for _ in range(12):
            if not g.locator('#sheet.on').count(): break
            g.keyboard.press('1' if g.locator('#sheet .pick > button[data-op=choose]').count() else 'Escape'); g.wait_for_timeout(40)
        g.keyboard.press('c'); ok('C 看自己', '壓力' in g.inner_text('#sheet')); g.keyboard.press('Escape'); g.keyboard.press('?'); ok('? 看按鍵', '空白鍵' in g.inner_text('#sheet')); g.keyboard.press('Escape'); g.keyboard.press('2'); g.click('[data-anchor="home.trade"]'); g.click('[data-anchor="trade.send"]'); ok('確認視窗', on(g, '#dialog')); n = len(g.evaluate("JSON.parse(localStorage.getItem('valley.save.v1')).cmds")); g.keyboard.press('Enter'); ok('Enter 確認', not on(g, '#dialog') and len(g.evaluate("JSON.parse(localStorage.getItem('valley.save.v1')).cmds")) == n + 1)
        g.keyboard.press('Escape'); g.keyboard.press('4'); t = T(g); g.locator('[data-anchor="nav.people"]').focus(); g.keyboard.press('Tab'); g.keyboard.press('Shift+Tab'); g.keyboard.press('Space'); ok('鍵盤停在按鈕上時，空白鍵只按那顆', T(g) == t and g.locator('.plist').count() == 1 and g.evaluate("document.activeElement.dataset.to") == 'people'); g.context.close()
        for w, h in ((1000, 680), (1100, 720), (1280, 720), (1366, 768), (1600, 900), (1920, 1080), (2560, 1440)):
            g = open_page(b, url, w, h, True, save()); g.keyboard.press('3'); g.click('[data-anchor="person.bob"]'); r = g.evaluate("""()=>{const o=[],W=innerWidth,H=innerHeight;document.querySelectorAll('#top .res,#foot button,#rail button,#panel,#sheet .card').forEach(e=>{const r=e.getBoundingClientRect();if(r.left<-1||r.right>W+1||r.top<-1||r.bottom>H+1)o.push(e.className+e.id+' '+[r.left|0,r.right|0,r.top|0,r.bottom|0])});const a=document.querySelector('#sheet .card').getBoundingClientRect(),b=document.querySelector('#panel').getBoundingClientRect();if(a.right>b.left)o.push('視窗蓋住清單');document.querySelectorAll('#foot button,#rail button,#panel button').forEach(e=>{if(e.scrollWidth>e.clientWidth+2)o.push('字被切掉 '+e.textContent.trim().slice(0,12))});return o}"""); ok(f'{w}x{h} 沒有超出或互相蓋住 {r}', not r); g.context.close()
        # 創建人物，到孩子出生
        c = b.new_context(viewport=dict(width=1440, height=900)); g = c.new_page(); g.on('pageerror', lambda e: bad.append(str(e)[:300]) or print('ERR', e)); g.add_init_script('window.VALLEY_STILL=true;window.VALLEY_FLAT=true;'); g.goto(url); g.click('[data-act=maker]'); tab = lambda k: g.click(f'#maker nav [data-set={k}]'); code = lambda: (tab('born'), g.click('[data-to=export]'), g.input_value('#mkCode'))[2]
        a = code(); g.fill('#maker [data-mk=name]', ''); ok('沒有名字不能開始', g.is_disabled('[data-act=mkgo]')); g.fill('#maker [data-mk=name]', '河小滿'); ok('有名字就可以', g.is_enabled('[data-act=mkgo]') and g.inner_text('#maker h1') == '河小滿')
        tab('face'); g.locator('#maker [data-mk="g:F01"]').fill('200'); ok('拉桿改到基因', g.inner_text('#maker .sl:has([data-mk="g:F01"]) output') == '200'); g.click('[data-to=two]'); m, f = (int(g.input_value(f'#maker [data-mk="g{i}:F01"]')) for i in (0, 1)); ok(f'兩份基因分開調（{m}、{f}）', (m + f) // 2 == 200); g.locator('#maker [data-mk="g0:F01"]').fill('10'); g.click('[data-to=two]'); ok('合起來就是平均', int(g.input_value('#maker [data-mk="g:F01"]')) == (10 + f) // 2)
        tab('mind'); g.locator('#maker [data-mk="t:2"]').fill('80'); ok('性格標籤跟著變', '體貼' in g.inner_text('#mkTags')); tab('path'); g.click('#maker [data-to="path.2"][data-set=heal]'); tab('skill'); ok('成長加到本事', '長大後' in g.inner_text('#maker .sl:has([data-mk="s:6"])')); tab('place'); g.click('#maker [data-to=mate][data-set="0"]'); ok('可以一個人', g.locator('#maker [data-to=preg]').count() == 0); g.click('#maker [data-to=mate][data-set="1"]'); g.click('#maker [data-to=preg][data-set="23"]'); g.click('#maker [data-to=era][data-set=song]'); g.click('#maker [data-to=die][data-set="0"]'); ok('選得到時代', '臍風' in g.inner_text('.mkp'))
        x = code(); ok('代碼會變', x != a and x.startswith('DEEP1-')); g.click('[data-to=rand]'); ok('重抽會變', code() != x); g.fill('#mkCode', x); g.click('[data-to=import]'); ok('貼回來一模一樣', code() == x); g.fill('#mkCode', 'DEEP1-e30='); g.click('[data-to=import]'); ok('壞代碼被退回，人沒有變', code() == x)
        r = g.evaluate("()=>{const o=[];for(const e of document.querySelectorAll('#maker button,#maker .sl')){const r=e.getBoundingClientRect();if(r.right>innerWidth+1||e.scrollWidth>e.clientWidth+2)o.push(e.textContent.trim().slice(0,14))}return o}"); ok(f'創建畫面沒有切字 {r}', not r); g.click('[data-act=mkgo]'); ok('進到河谷', '河小滿' in g.inner_text('#top')); g.keyboard.press('Escape')
        for _ in range(12):
            if g.locator('#sheet .steps').count(): break
            if g.locator('#sheet .pick > button[data-op=choose]').count(): g.keyboard.press('1')
            elif g.locator('#sheet.on').count() and not g.locator('#sheet.dock').count(): g.keyboard.press('Escape')
            else: g.keyboard.press('Space')
            g.wait_for_timeout(60)
        ok('生產打開了', g.locator('#sheet .steps .now').inner_text() == '開口期'); g.keyboard.press('Escape'); t = g.inner_text('.date b'); g.keyboard.press('Space'); ok('還沒生完，時間不往前', g.inner_text('.date b') == t); g.wait_for_timeout(50)
        if not g.locator('#sheet .steps').count(): g.click('.todo [data-to=labor]')
        n = g.locator('#sheet .hist li').count(); g.keyboard.press('1'); ok('按 1 做一件事，歷程多一筆', g.locator('#sheet .hist li').count() > n)
        for _ in range(30):
            if g.locator('#kidName').count(): break
            q = g.locator('#sheet [data-anchor="labor.auto"]'); (q if q.count() else g.locator('#sheet [data-op=labor]:not([disabled])').first).click()
        g.fill('#kidName', '12'); g.click('[data-act=namekid]'); ok('名字不對會說', '名字' in g.inner_text('#toast') and g.locator('#kidName').count() == 1); g.fill('#kidName', '小雨'); g.click('[data-act=namekid]'); ok('孩子有自己的頁', '小雨' in g.inner_text('#sheet') and '公斤' in g.inner_text('#sheet') and '接下來' in g.inner_text('#sheet')); g.locator('#sheet summary').first.click(); ok('看得到出生那天的歷程', '陣痛開始' in g.inner_text('#sheet')); z = V.Game.load(g.evaluate("JSON.parse(localStorage.getItem('valley.save.v1'))")); ok('存檔讀得回來，時代也在', z.era == dict(k='song', die=0)); c.close()
        # 備產、難產、過世、接著過下去
        from tests import scenes, test_life as TL
        h = TL.game('kit1', dict(k='iron', die=1), mate=dict(TL.made()['mate'], preg=15)); g = open_page(b, url, 1440, 900, True, h.save()); g.click('.todo [data-to^="preg:"]'); w = g.inner_text('#sheet'); ok('備產只列這個時代有的', '布繩' in w and '草蓆' in w and '產鉗' not in w and '煮過' not in w); g.click('[data-anchor="preg.kit.rope"]'); g.click('[data-anchor="preg.kit.straw"]'); ok('備好的打勾，一旬兩樣', g.locator('.kit [aria-pressed=true]').count() == 2 and g.locator('.kit button:not([disabled])').count() == 0); g.close()
        def at(k):
            g = open_page(b, url, 1440, 900, True, scenes.find(k).save())
            if k != 'fever' and not g.locator('#sheet .steps').count(): g.click('.todo [data-to=labor]')
            return g
        g = at('trans'); ok('橫位會提醒，也有辦法試', '先出來的是手' in g.inner_text('#sheet .alarm') and g.locator('#sheet [data-op=labor]', has_text='推回去').count() == 1); g.close()
        g = at('cut'); ok('斷臍有四種做法', g.locator('#sheet [data-op=labor]').count() == 5 and '火燒' in g.inner_text('#sheet .pick')); g.close()
        g = at('still'); ok('可以取名，也可以不取', '要替孩子取名字嗎' in g.inner_text('#sheet')); g.click('[data-act=nameless]'); ok('有一頁記得他', '林川的孩子' in g.inner_text('#sheet') and '沒有呼吸' in g.inner_text('#sheet') and 'b0' not in g.inner_text('#sheet')); g.keyboard.press('Escape'); g.keyboard.press('Space'); g.wait_for_timeout(80); g.keyboard.press('Escape'); g.keyboard.press('Escape')
        g.locator('.todo [data-to^="gone:"]').click(); g.click('[data-anchor="gone.bury.plain"]'); ok('安葬以後就不再催', '已經安葬' in g.inner_text('#sheet') and not g.locator('.todo [data-to^="gone:"]').count()); g.close()
        g = at('medead'); g.click('[data-act=nameless]'); ok('主角過世，選人接著過', '由誰接著過下去' in g.locator('#sheet .card').get_attribute('aria-label') and g.locator('[data-act=heir]').count() >= 4); g.click('[data-act=heir][data-to=mate]'); ok('接著用伴侶的身分過', '阿河' in g.inner_text('#top')); g.keyboard.press('2'); w = g.inner_text('#panel'); ok('家和孩子都還在', '我家' in w and '兒子' in w or '女兒' in w); g.keyboard.press('3'); ok('離開的人留在名單上', '林川' in g.locator('.lost').inner_text() and not g.locator('.plist [data-person=me]').count())
        for _ in range(3): g.keyboard.press('Escape')
        g.keyboard.press('Space'); g.wait_for_timeout(100); ok('時間繼續走', V.Game.load(g.evaluate("JSON.parse(localStorage.getItem('valley.save.v1'))")).s['ctrl'] == 'mate'); g.close()
        g = at('matedead'); g.fill('#kidName', '念安'); g.click('[data-act=namekid]'); w = g.inner_text('#sheet'); ok('父親替孩子取名，沒有母奶可選', '念安' in w and '不在了' in w and g.is_disabled('[data-anchor="baby.feed.milk"]')); g.close()
        g = at('fever'); g.click('.todo [data-to="person:mate"]'); g.click('[data-anchor="person.tend"]'); ok('守著發燒的她', '守在' in g.inner_text('#toast')); g.close()
        g = open_page(b, url, 1440, 900, False, save())
        for _ in range(600):
            if g.evaluate('!!window.Desk.world && !Cast.pending()'): break
            time.sleep(.2)
        ok('3D 河谷打開', g.evaluate('!!Desk.world')); r = g.evaluate("""()=>{const l=0,r=innerWidth-466;return [...document.querySelectorAll('#pins .pin.v:not([hidden])')].map(e=>{const b=e.getBoundingClientRect();return b.left>=l&&b.right<=r&&b.top>=58})}"""); ok(f'兩個村的名牌都看得到 {r}', len(r) == 2 and all(r))
        g.click('.fr [data-to="person:bob"]'); ok('點地圖上的人像開視窗', 'Bob' in g.inner_text('#sheet')); a = g.evaluate('({...Desk.world.to})'); g.mouse.move(640, 620); g.mouse.down(); g.mouse.move(540, 560, steps=4); g.mouse.up(); g.mouse.wheel(0, -300); g.wait_for_timeout(100); z = g.evaluate('({...Desk.world.to})'); ok('拖曳移動、滾輪拉近', z['x'] > a['x'] and z['d'] < a['d'])
        g.keyboard.press('Escape'); g.keyboard.press('5'); g.click('[data-act=low]'); ok('省電畫面', g.evaluate('Desk.world.q') == 4 and not g.evaluate('Desk.world.bush.visible')); g.click('[data-act=low]'); ok('換回最好的畫面', g.evaluate('Desk.world.q') == 0 and g.evaluate('Desk.world.bush.visible')); g.evaluate('Desk.world.pace(1800);for(let i=0;i<200;i++)Desk.world.pace(16)'); ok('載入時卡一下不會被當成太慢', g.evaluate('Desk.world.q') == 0); g.evaluate('for(let i=0;i<60;i++)Desk.world.pace(120)'); ok('太慢會自動調低', g.evaluate('Desk.world.q') >= 1); g.evaluate('Desk.world.level(0)'); g.keyboard.press('1'); g.keyboard.press('0'); ok('按 0 看整個河谷', g.evaluate('Desk.world.to.x') == 3); n = g.evaluate("(()=>{Desk.world.draw(0);const gl=Desk.world.r.getContext(),w=gl.drawingBufferWidth,h=gl.drawingBufferHeight,p=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,p);const S=new Set();for(let i=0;i<p.length;i+=4*97)S.add((p[i]>>3)<<10|(p[i+1]>>3)<<5|p[i+2]>>3);return S.size})()"); ok(f'畫面不是空的（{n} 色）', n > 200); b.close()
    print('BAD' if bad else 'ALL OK', bad); return bool(bad)
if __name__ == '__main__': sys.exit(main())
