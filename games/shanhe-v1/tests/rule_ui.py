"""實際打開網頁，玩跨地塊的大事和「誰說了算」。用法：python3 -m tests.rule_ui 網頁.html [flat|big|voyage|front|flood|pilgrim|rule|link|size|all]。沒有顯示卡時 big 很久，可以分成 voyage、front、flood、pilgrim 四次跑。"""
import json, pathlib, sys, time
from playwright.sync_api import sync_playwright
PAGE = 'file://' + str(pathlib.Path(sys.argv[1]).resolve()); WHAT = sys.argv[2] if len(sys.argv) > 2 else 'all'; ok = []; ERR = []
A = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
def yes(c, t): ok.append((bool(c), t)); print('OK ' if c else 'BAD', t, flush=True)
def page(p, w=1440, h=860, flat=0, teach=0):
    b = p.chromium.launch(args=A); g = b.new_context(viewport=dict(width=w, height=h)).new_page(); g.set_default_timeout(60000); g.on('pageerror', lambda e: ERR.append('PE ' + str(e)[:500])); g.on('console', lambda m: ERR.append(m.text[:300]) if m.type == 'error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
    g.add_init_script(f"window.VALLEY_STILL=true;window.VALLEY_HANDS_OFF=true;{'window.VALLEY_FLAT=true;' if flat else ''}Math.random=(()=>{{let s=7;return()=>(s=(s*16807)%2147483647)/2147483647}})()"); g.goto(PAGE); g.evaluate("t=>{localStorage.clear();if(!t)for(const k of ['valley.polity.lessons.v1','valley.tile.lessons.v1'])localStorage.setItem(k,'{\"_off\":1}')}", teach); g.reload(); g.wait_for_selector('[data-act=polity]'); return b, g
def world(g, side=1000000, y=24): g.evaluate("([side,y])=>{if(Domain.R)Domain.close();if(Regime.G)Regime.close();Tiles.init(VALLEY_DATA.TL);localStorage.setItem('valley.tile.v1',JSON.stringify(new Tiles.Realm({seed:'a',side,me:{y}}).save()))}", [side, y]); g.reload(); g.wait_for_selector('[data-act=domain]'); g.click('[data-act=domain]'); g.wait_for_selector('#domain.on .cu')
def pick(g, k): g.evaluate("k=>{for(let n=0;n<9;n++){const q=Domain.R.s.cue.find(c=>c.k===k);if(q.d0<=Domain.R.s.day)break;Domain.act.day({v:1})}}", k); g.click(f'.cu:has(i.{k})')
def idle(g): g.wait_for_function("!Domain.U.run&&!Domain.U.busy")
def go_on(g, opts=None, till='false', n=80):
    for _ in range(n):
        if g.evaluate(f"!Domain.R.s.big.id||({till})"): return
        a = g.evaluate("Domain.R.s.big.ask")
        if a: g.evaluate("([a,o])=>Domain.act.opt({v:o[a]||VALLEY_DATA.TL.big[Domain.R.s.big.k].ask[a].opt.find(q=>q[3]==='c')[0]})", [a, opts or {}])
        else: g.evaluate("Domain.act.bpass({v:60})"); idle(g)
def big(p, flat):
    b, g = page(p, flat=flat); n0 = 'flat ' if flat else ''; world(g, 5000000)
    yes(g.locator('.ds h3', has_text='占好幾塊地的大事').count() == 1, n0 + '清單把占好幾塊地的事分開列'); pick(g, 'voyage'); c = g.evaluate("Domain.R.s.cue.find(q=>q.k==='voyage')"); t = g.inner_text('.ev.voyage'); yes('塊地同時占住' in t and '公里' in t, n0 + '還沒開始就看得到占幾塊、多長'); z = g.evaluate("(Domain.M.zn||[...Array(Domain.M.mk.d.length/4).keys()].filter(i=>Domain.M.mk.d[i*4+3])).length"); yes(z >= 8, n0 + f'地圖上同時亮起 {z} 格')
    g.click('[data-tq=bdraw]'); yes(g.locator('#domain .note').count() == 1, n0 + '可以自己排路線'); far = g.evaluate("(()=>{const L=Tiles.L(Domain.R.s),b=new Set(Span.plan(Domain.R.s,'voyage'));const k=L.cells.find(k=>Span.nav(L,k)&&!b.has(Tiles.cid(...k))&&L.mid[Tiles.cid(...k)]<-30000);return Tiles.cid(...k)})()"); g.evaluate("k=>Domain.M.pick(...Tiles.rc(k))", far); yes(g.evaluate("Domain.U.via.length") == 1, n0 + '點一格就加進路線'); land = g.evaluate("Tiles.cid(...Tiles.L(Domain.R.s).place.farm1.k)"); g.evaluate("k=>Domain.M.pick(...Tiles.rc(k))", land); yes(g.evaluate("Domain.U.via.length") == 1 and '陸地' in g.inner_text('#toast'), n0 + '船不能走陸地，會說明'); g.click('[data-tq=bclr]'); g.click('[data-tq=bdraw]')
    g.click('.ds [data-tq=bgo][data-v=lead]'); yes(g.locator('.bigc').count() == 1 and g.locator('.trk button').count() == 8, n0 + '開始以後看得到每一艘船在路線上的位置'); go_on(g, dict(order='go', gap='on'), "Domain.R.s.big.t>5*3600&&Span.spread(Domain.R.s.big)>3e7", 30); d = g.evaluate("Span.spread(Domain.R.s.big)/1e6"); yes(d > 30, n0 + f'船隊前後差 {d:.0f} 公里'); yes(len(set(g.evaluate("Span.where(Domain.R.s,Domain.R.s.big)"))) > 2, n0 + '船分散在好幾格'); g.evaluate("Domain.act.bpass({v:10})"); idle(g); yes(g.locator('.bp').count() >= 2, n0 + '地圖上每一群船都有名牌')
    i = g.evaluate("Domain.R.s.big.gr.findIndex(z=>z.st==='sail')"); g.click(f'.prt [data-tq=ben][data-on="{i}"]'); g.wait_for_function("Domain.V&&!Domain.U.busy"); x = g.evaluate("[Domain.R.s.on.me.on,Domain.R.s.on.gr.filter(z=>z.st!=='off').length,Domain.R.s.on.at]"); yes(x[0] == i and x[1] >= 1, n0 + '走進那一格，跟著那艘船'); yes('整隊差' in g.inner_text('.hud .card'), n0 + '場景裡看得到整隊差多遠')
    g.evaluate("()=>{const v=Domain.V;for(let n=0;n<80&&!Domain.R.s.on.nx&&!Domain.R.s.on.end;n++)Domain.R.send('run',{n:60});v.sync(Domain.R.s,Domain.R.s.on);v.speed=60;v.tick(.05)}"); nx = g.evaluate("Domain.R.s.on.nx"); g.wait_for_timeout(300)
    if nx: yes(g.locator('[data-tq=bnext]').count() == 1, n0 + '船走出這一格，會問要不要跟過去'); g.click('[data-tq=bnext]'); g.wait_for_function("Domain.V&&!Domain.U.busy"); yes(g.evaluate("Domain.R.s.on.at") == nx and g.evaluate("Domain.R.s.on.me.on") == i, n0 + '跟著走進下一格')
    else: yes(g.evaluate("!!Domain.R.s.on.end"), n0 + '船在這一格到了')
    g.evaluate("Domain.act.leave()"); g.wait_for_function("!Domain.V&&!Domain.U.busy"); yes(g.evaluate("JSON.stringify(Domain.R.s.on)") == '{}' and g.locator('.dh canvas').count() == 1, n0 + '離開以後場景不見了'); g.reload(); g.click('[data-act=domain]'); g.wait_for_selector('#domain.on .cu'); yes(g.evaluate("!!Domain.R.s.big.id") == (g.locator('.bigc').count() == 1), n0 + '重新打開，大事還在原來的地方'); go_on(g, dict(gap='on')); g.wait_for_selector('.dc.on .wt'); t = g.inner_text('.dc'); yes('同時占了' in t and '第 8 艘' in t and '經過的地方' in t, n0 + '結束後留下一張紀錄，寫每一艘的結果'); g.click('.dc [data-tq=ok]')
    b.close()
def more(p, flat, kinds=('front', 'flood', 'pilgrim')):
    b, g = page(p, flat=flat); n0 = 'flat ' if flat else ''
    for k, w in ((k, dict(front='左邊', flood='堤', pilgrim='老人')[k]) for k in kinds):
        world(g); pick(g, k); g.click('.ds [data-tq=bgo][data-v=lead]'); go_on(g, None, "Domain.R.s.big.t>5400" if k != 'front' else "Domain.R.s.big.sec[1].st==='fight'", 40); yes(w in g.inner_text('.bigc'), n0 + f'{k}：面板寫得出每一部分'); g.evaluate("Domain.act.ben({v:Domain.R.s.big.cells[1],on:'-1'})") if k != 'pilgrim' else g.evaluate("Domain.act.ben({v:Span.where(Domain.R.s,Domain.R.s.big)[0],on:'0'})"); g.wait_for_function("Domain.V&&!Domain.U.busy"); g.evaluate("()=>{Domain.R.send('run',{n:20});Domain.V.sync(Domain.R.s,Domain.R.s.on)}"); yes(g.evaluate("Domain.R.s.on.gr.length") > 0 and g.locator('.hud .card h3').count() == 1, n0 + f'{k}：走得進去'); g.evaluate("Domain.act.leave()"); g.wait_for_function("!Domain.V&&!Domain.U.busy"); go_on(g); g.wait_for_selector('.dc.on .wt'); yes(g.evaluate("Object.values(Tiles.audit(Domain.R.s)).every(v=>v===0)"), n0 + f'{k}：辦完，人和東西對得上'); g.click('.dc [data-tq=ok]')
    world(g, y=15); pick(g, 'voyage'); yes(g.locator('.ds [data-tq=bgo]:not([disabled])').count() == 0, n0 + '未滿十八歲不能出海'); b.close()
def rule(p, flat):
    b, g = page(p, flat=flat); n0 = 'flat ' if flat else ''; g.click('[data-act=polity]'); g.wait_for_selector('.st0'); yes(g.locator('.fms button').count() == 7, n0 + '七種社會可以選'); n = {}
    for f in ('band', 'tribe', 'nomad', 'city', 'kingdom', 'dynasty', 'nation'):
        if not g.locator('.st0').count(): g.click('[data-pq=again]')
        g.click(f'[data-pq=sform][data-v={f}]'); g.click('[data-pq=srole][data-v=head]'); g.click('[data-pq=sgo]'); g.wait_for_selector('.dc:not(.on)', state='attached'); n[f] = g.locator('.pw').count(); bad = g.evaluate("""()=>{const R=[...document.querySelectorAll('.pw')].map(e=>e.getBoundingClientRect()),p=document.querySelector('.pg').getBoundingClientRect();let o=0;for(let i=0;i<R.length;i++){if(R[i].left<p.left-2||R[i].right>p.right+2)o++;for(let j=0;j<i;j++){const x=Math.min(R[i].right,R[j].right)-Math.max(R[i].left,R[j].left),y=Math.min(R[i].bottom,R[j].bottom)-Math.max(R[i].top,R[j].top);if(x>6&&y>6)o++}}return o}"""); yes(bad == 0, n0 + f'{f}：{n[f]} 個位子，沒有疊在一起也沒有跑出去')
        g.click(f'.pw >> nth={4 if f == "nation" else 1}'); yes(g.locator('.opg button').count() >= 4 and g.locator('.pbs').count() == 1, n0 + f'{f}：點一個位子，看得到是誰、管什麼、能怎麼動'); g.click('.opg [data-v=more]'); g.wait_for_selector('.dc.on .pl'); t = g.inner_text('.pl'); yes(({'dynasty': '下詔', 'nation': '送國會表決', 'city': '送到廣場表決'}.get(f) or '先不要') in t, n0 + f'{f}：改之前先看，用自己的辦法決定'); g.click('[data-pq=nogo]')
    yes(n['band'] < n['tribe'] < n['dynasty'] < n['nation'], n0 + '越複雜的社會，位子越多')
    # 皇帝裁掉丞相府
    g.click('[data-pq=again]'); g.click('[data-pq=sform][data-v=dynasty]'); g.click('[data-pq=sgo]'); g.click('.pw:has-text("丞相府")'); g.click('.opg [data-v=cut]'); g.wait_for_selector('.dc.on .pl'); yes('派官' in g.inner_text('.ch') and '→' in g.inner_text('.ch'), n0 + '裁掉以前，看得到哪一件事會做不完'); g.click('[data-pq=go]'); yes(g.locator('.pw:has-text("丞相府")').count() == 0 and '派官' in g.inner_text('.pw >> nth=0'), n0 + '下詔就算數，事情落到皇帝身上')
    seen = 0
    for _ in range(14):
        if g.evaluate("!!Regime.G.s.cr.k"): seen += 1; t = g.inner_text('.crx'); yes(len(g.inner_text('.crx .why')) > 5, n0 + '出事的時候寫得出為什麼') if seen == 1 else None; g.click('.crx .os button >> nth=0'); yes('還有 8 季' in g.inner_text('.gv'), n0 + '出事以後有兩年比較肯改') if seen == 1 else None
        else: g.click('[data-pq=skip]'); g.wait_for_function("!Regime.U.run")
        if seen > 2: break
    yes(seen > 0, n0 + '「到下一件事」會停在出事的地方'); yes(g.locator('.ptl .cr').count() > 1, n0 + '時間線上標出出事的時候')
    if g.evaluate("!Regime.G.s.cr.k") and g.locator('.iss [data-pq=try]').count(): k = g.locator('.pw').count(); a = g.locator('.iss [data-pq=try]').first; g.evaluate("Regime.act.un()"); a.click(); g.wait_for_selector('.dc.on .pl'); g.click('[data-pq=go]'); yes(not g.evaluate("!!Regime.U.plan"), n0 + '照建議改，成功了')
    # 部落：一個一個去談
    g.click('[data-pq=again]'); g.click('[data-pq=sform][data-v=tribe]'); g.click('[data-pq=sgo]'); g.click('.pw:has-text("祭司")'); g.click('.opg [data-v=split]'); g.wait_for_selector('.md'); g.click('.md .chips button >> nth=1'); g.wait_for_selector('.dc.on .pl'); n1 = g.evaluate("PolityCore.plan(Regime.G.s,Regime.U.plan).vote.l[0][3]"); q = g.locator('[data-pq=lobby]'); yes(g.locator('.vt>div').count() == 4, n0 + '四個氏族各自怎麼想，都看得到')
    if q.count(): q.first.click(); yes(g.evaluate("PolityCore.plan(Regime.G.s,Regime.U.plan).vote.l.map(q=>q[3]).reduce((a,b)=>a+b)") > 0 and '談過了' in g.inner_text('.pl'), n0 + '去談過，會記得')
    g.keyboard.press('Escape'); yes(not g.evaluate("!!Regime.U.plan"), n0 + 'Esc 可以關掉'); g.click('.pw:has-text("祭司")') if not g.locator('.opg').count() else None; g.click('.opg [data-v=under]'); yes(g.locator('.pw.pickable').count() >= 3, n0 + '要選別的位子時，圖上會亮起來'); g.click('[data-pq=mno]')
    # 只看、坐其中一個位子
    g.click('[data-pq=again]'); g.click('[data-pq=sform][data-v=dynasty]'); g.click('[data-pq=srole][data-v=see]'); g.click('[data-pq=sgo]'); g.evaluate("()=>{for(let i=0;i<120;i++)Regime.G.send('tick',{n:1});Regime.render()}"); yes(g.locator('.bk2 li').count() > 3 and g.locator('.opg').count() == 0, n0 + '只看：三十年自己過，全部記下來'); g.click('[data-pq=again]'); g.click('[data-pq=sform][data-v=dynasty]'); g.click('[data-pq=srole][data-v=seat]'); g.click('[data-pq=sseat][data-v=gong]'); g.click('[data-pq=sgo]'); yes(g.locator('.pw.mine').count() == 1, n0 + '坐在工部，圖上標出來'); g.click('.pw.mine'); g.click('.opg [data-v=more]'); g.wait_for_selector('.dc.on .pl'); g.click('[data-pq=go]'); yes(('聽了' in g.inner_text('#toast')) or ('再想想' in g.inner_text('#toast')) or ('不夠' in g.inner_text('#toast')), n0 + '去勸皇帝，他會回答')
    d = g.evaluate("[Regime.G.s.t,Regime.G.rows.length]"); g.click('[data-pq=exit]'); g.wait_for_selector('#start.on'); g.reload(); g.click('[data-act=polity]'); g.wait_for_selector('.pw'); yes(g.evaluate("[Regime.G.s.t,Regime.G.rows.length]") == d, n0 + '離開再回來，進度還在'); b.close()
def link(p):
    b, g = page(p, flat=1); g.evaluate("""()=>{const P=PolityCore,B=VALLEY_DATA.PL;P.init(B);let g;for(let k=0;k<60;k++){g=new P.Polity({seed:'l'+k,form:'dynasty',role:'head'});for(let i=0;i<300;i++){if(g.s.cr.k){if(g.s.cr.k==='flood')break;g.send('face',{k:B.cr[g.s.cr.k].opt[0].k})}else if(g.s.role!=='head')break;else g.send('tick',{n:1})}if(g.s.cr.k==='flood')break}localStorage.setItem('valley.polity.v1',JSON.stringify(g.save()))}"""); g.reload(); g.click('[data-act=polity]'); g.wait_for_selector('.crx'); g.click('[data-pq=errand]'); g.wait_for_selector('#domain.on .ev.flood'); yes(True, '潰堤：可以親自走進天下，直接選到水災'); g.click('.ds [data-tq=bgo][data-v=lead]'); go_on(g, dict(send='town', cut='leave')); g.wait_for_selector('[data-tq=back]'); g.click('[data-tq=back]'); g.wait_for_selector('#polity.on .crx'); yes(g.evaluate("Regime.G.s.cr.use") == 1 and '親自去過' in g.inner_text('.crx'), '把結果帶回去，算過一次'); g.click('.crx .os button >> nth=0'); g.click('[data-pq=exit]'); g.wait_for_selector('#start.on'); yes(True, '離開回到開頭')
    world(g); g.evaluate("Domain.pick(Tiles.cid(...Tiles.L(Domain.R.s).place.tribe.k))"); g.click('[data-tq=regime]'); g.wait_for_selector('#polity.on .pw'); yes(g.evaluate("Regime.G.s.form") == 'tribe' and g.evaluate("Regime.G.s.name") == g.evaluate("Tiles.L(new Tiles.Realm(JSON.parse(localStorage.getItem('valley.tile.v1')).o).s).place.tribe.name"), '天下的部落：看得到這裡誰說了算'); g.click('[data-pq=exit]'); g.wait_for_selector('#domain.on .cu'); yes(True, '看完回到天下'); b.close()
def teach(p):
    b, g = page(p, flat=1, teach=1); g.click('[data-act=polity]'); g.wait_for_selector('#sgc.on .tip'); got = [g.inner_text('#sgc h3')]; g.click('#sgc [data-k=lok]'); g.click('[data-pq=sgo]'); g.wait_for_selector('#sgc.on .tip'); got.append(g.inner_text('#sgc h3')); g.click('#sgc [data-k=lok]'); g.wait_for_timeout(200); got.append(g.inner_text('#sgc h3')); yes(got[:3] == ['先選一種社會', '圓越大，權越大', '讓時間走'], f'第一次玩會一步一步教：{got}'); b.close()
def size(p):
    for w, h in ((1920, 1080), (1366, 768), (1024, 768), (390, 844)):
        b, g = page(p, w, h, 1); g.click('[data-act=polity]'); g.wait_for_selector('.st0'); g.click('[data-pq=sform][data-v=nation]'); g.click('[data-pq=sgo]'); g.click('.pw >> nth=2'); o = g.evaluate("[document.documentElement.scrollWidth-innerWidth,document.querySelector('.ps0').scrollWidth-document.querySelector('.ps0').clientWidth]"); yes(o[0] <= 1 and o[1] <= 1, f'{w}×{h}：誰說了算沒有跑出畫面'); world(g); pick(g, 'voyage'); g.click('.ds [data-tq=bgo][data-v=lead]'); o = g.evaluate("[document.documentElement.scrollWidth-innerWidth,document.querySelector('.ds').scrollWidth-document.querySelector('.ds').clientWidth]"); yes(o[0] <= 1 and o[1] <= 1, f'{w}×{h}：大事的面板沒有跑出畫面'); b.close()
if __name__ == '__main__':
    t = time.time()
    with sync_playwright() as p:
        if WHAT in ('flat', 'all'): big(p, 1); more(p, 1); rule(p, 1)
        if WHAT in ('link', 'all'): link(p); teach(p)
        if WHAT in ('size', 'all'): size(p)
        if WHAT in ('big', 'voyage', 'all'): big(p, 0)
        if WHAT in ('big', 'all'): more(p, 0)
        if WHAT in ('front', 'flood', 'pilgrim'): more(p, 0, (WHAT,))
        if WHAT in ('rule', 'all'): rule(p, 0)
    yes(not ERR, f'沒有錯誤訊息 {ERR[:3]}'); n = sum(1 for c, _ in ok if c); print(f'{n}/{len(ok)}', round(time.time() - t), '秒'); sys.exit(n != len(ok))
