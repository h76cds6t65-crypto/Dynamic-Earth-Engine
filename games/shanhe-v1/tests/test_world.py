"""接點：地圖的一縣一年，落到一個人身上。每一條對應 docs/V011_RECONCILE.md 裡的一列；通過這裡不等於通過 v0.11。"""
import copy, hashlib, json, pathlib, random, re, shutil, subprocess, unittest
from src import fate_candidate as F, life_candidate as L, polity_candidate as P, saga_candidate as S, tile_candidate as T, valley_candidate as V, world_candidate as X
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ('world.json', 'history.json', 'culture.json', 'lore.json', 'marks.json', 'disaster.json', 'tech.json', 'relief.json')
core = lambda s: V.digest({k: x for k, x in s.items() if k != 'v'})  # v 只是收過幾道指令
sums = lambda: {f: hashlib.sha256((ROOT / 'page' / f).read_bytes()).hexdigest() for f in DATA if (ROOT / 'page' / f).exists()}
W = X.load(ROOT / 'page')
def life(c, y, seed='t', **k):
    b = W.born(c, y, seed, S.B['cls']); return S.Life(dict(dict(seed=seed, so=b['so'], era=b['era'], cls=b['cls'], sex='', die=1, w=dict(c=c, y=y, r='base')), **k))
def feed(g, n=0):
    while not F.ready(g.s, n): w = g.s['w']; g.send('world', W.facts(w['c'], w['fed'] + 1))
def step(g):
    """照慣例過一步；要走幾季就先餵幾季。"""
    s = g.s
    if s['lab']: return g.send('labauto', {})
    if s['wd']: return g.send('wedauto', dict(by='c'))
    if s['over']: feed(g, 24); return g.send('follow', dict(to=(S.heirs(s) or ['next'])[0]))
    feed(g, S.span(s)); return g.send('pass', dict(by='c'))
def run(g, n):
    for _ in range(n):
        if g.s['end'] or g.s['over'] and not S.heirs(g.s): break
        step(g)
    return g

class World(unittest.TestCase):
    def test_era_reads_place_not_year(s):
        """E057、E124、E313、CV12：不用年份解鎖。同一年各縣不同，同一縣會退回。"""
        for y in (0, 1082, 1900, 2026): s.assertGreater(len({W.era(c, y) for c in range(W.n)}), 1, y)
        rank = {e: i for i, e in enumerate(F.ERAS)}; back = 0
        for c in range(0, W.n, 5):
            e = [rank[W.era(c, y)] for y in range(-4000, 3001, 50)]; back += any(b < a for a, b in zip(e, e[1:]))
        s.assertGreater(back, 0)
    def test_no_state_is_not_forced(s):
        """E058、E122：沒有國家的地方，不會被換成王朝。"""
        n = 0
        for c in range(0, W.n, 7):
            if not W.own(c, -2000): n += 1; s.assertIn(W.form(c, -2000), ('band', 'tribe', 'nomad')); s.assertFalse(W.seat(c, -2000)['realm'])
        s.assertGreater(n, 50)
    def test_ways_have_a_class(s):
        """每一縣每一個時代，抽得到的人家都真的存在。"""
        for c in range(0, W.n, 9):
            for y in (-4000, -500, 700, 1500, 1890, 2026, 2990):
                b = W.born(c, y, f'{c}{y}', S.B['cls']); s.assertIn(b['cls'], S.B['cls'][b['so']][b['era']]); s.assertEqual(b['era'], W.era(c, y))
    def test_reading_does_not_write(s):
        """E016、E037、E301：讀不改寫。"""
        a = sums(); keep = V.digest(W.D['P'][:20]); [W.facts(c, y) for c in range(0, 573, 40) for y in range(-4000, 3001, 700)]; run(life(445, 408), 60)
        s.assertEqual(a, sums()); s.assertEqual(keep, V.digest(W.D['P'][:20]))
    def test_disaster_ids_are_the_maps(s):
        """E148、E163：災只有地圖那一套，編號一樣。"""
        n = 0
        for c in range(0, 573, 30):
            for i, _ in W.by[c][:60]:
                e = W.Z['ev'][i]
                for h in W.facts(c, e['y'])['hits']: s.assertEqual(W.Z['ev'][h['i']]['y'], e['y']); s.assertEqual(W.kind[W.Z['ev'][h['i']]['k']], h['k']); n += 1
        s.assertGreater(n, 100)

class Life(unittest.TestCase):
    def test_must_be_fed(s):
        """E022：沒有那一年的事實就不能走，不會默默跳過。"""
        g = life(445, 408)
        while g.s['lab']: g.send('labauto', {})
        with s.assertRaises(V.Rejected) as e: g.send('pass', dict(by='c'))
        s.assertEqual(str(e.exception), 'NO_FACTS')
    def test_feed_is_idempotent(s):
        """E009、E290：同一份重送沒有第二次效果，內容不同就拒絕，狀態不變。"""
        g = life(445, 408); f = W.facts(445, 408); g.send('world', f); a = core(g.s); g.send('world', copy.deepcopy(f)); s.assertEqual(a, core(g.s))
        with s.assertRaises(V.Rejected) as e: g.send('world', dict(f, luck=0 if f['luck'] else 1))
        s.assertEqual(str(e.exception), 'CONFLICT'); s.assertEqual(a, core(g.s))
        for bad in ({}, dict(f, y=411), dict(f, c=9), dict(f, era='gold'), dict(W.facts(445, 409), hits=[1])):
            with s.assertRaises(V.Rejected): g.send('world', bad)
            s.assertEqual(a, core(g.s))
    def test_view_never_holds_the_future(s):
        """E022、E083、E159、E289：先領到的年份，畫面和旁白都看不到。"""
        for c, y in ((445, 408), (554, 225), (176, 1078)):
            g = life(c, y)
            for _ in range(F.AHEAD + 1): w = g.s['w']; g.send('world', W.facts(w['c'], w['fed'] + 1))
            with s.assertRaises(V.Rejected) as e: g.send('world', W.facts(c, y + F.AHEAD + 1))  # 再遠就不收
            s.assertEqual(str(e.exception), 'TOO_SOON')
            seen = json.dumps(S.view(g.s), ensure_ascii=False); s.assertNotIn('"hits"', seen); s.assertNotIn('"w"', seen); s.assertNotIn('"fed"', seen)
            s.assertFalse([z for z in g.s['log'] if z[1] in ('hit', 'news', 'era')])
            for _ in range(60):
                if g.s['over'] or g.s['end']: break
                step(g); s.assertFalse([z for z in g.s['log'] if z[0] > g.s['t']])
    def test_plague_reaches_the_family(s):
        """E053：湄屯 425 年那一場，落在同一年，編號一樣，只來一次。"""
        big = max((h for h in W.hits(445, 425) if h['k'] == 'plague'), key=lambda h: h['d']); n = 0
        for i in range(12):
            g = run(life(445, 408, f'p{i}'), 90); h = [z for z in g.s['log'] if z[1] == 'hit' and z[3]['i'] == big['i']]
            s.assertLessEqual(len(h), 1); n += len(h)
            for z in h: s.assertEqual(408 + z[0] // 4, 425)
        s.assertGreater(n, 3)
    def test_replay(s):
        """E022、E161：存檔重播，一個位元都不差。"""
        for c, y in ((445, 408), (7, 740), (390, 1900)): g = run(life(c, y, f'r{c}'), 120); h = S.Life.load(json.loads(json.dumps(g.save()))); s.assertEqual(V.digest(g.s), V.digest(h.s))
    def test_order_of_feeding_ahead(s):
        """E161、E308：一次多領幾年，和剛好才領，過出來的一輩子一樣（只差領到哪一年）。"""
        a, b = life(554, 225, 'o'), life(554, 225, 'o')
        for _ in range(60):
            if a.s['over'] or a.s['end']: break
            while b.s['w']['fed'] < F.year(b.s) + F.AHEAD: b.send('world', W.facts(b.s['w']['c'], b.s['w']['fed'] + 1))
            step(a); step(b)
        x, y = copy.deepcopy(a.s), copy.deepcopy(b.s); [z.pop('w') for z in (x, y)]; s.assertEqual(core(x), core(y))
    def test_without_the_map_nothing_changed(s):
        """單獨打開的玩法沒有動到：沒有 w 就不認得 world。"""
        g = S.Life(dict(seed='old', so='farm', era='song', cls='owner', sex='f', die=1)); s.assertNotIn('w', g.s)
        with s.assertRaises(V.Rejected): g.send('world', W.facts(1, 1))
    def test_adults_only(s):
        """任何時代，滿十八歲才成家、懷孕。地圖的災不會繞過這條。"""
        for i in range(10):
            g = life((i * 57) % 573, (-2500, 400, 1300, 1880, 2020)[i % 5], f'a{i}')
            for _ in range(150):
                if g.s['end'] or g.s['over'] and not S.heirs(g.s): break
                step(g); p = g.s['p']
                for z in g.s['log'][-6:]:
                    if z[1] in ('wed', 'preg') and z[2] in p: s.assertGreaterEqual((z[0] - p[z[2]]['b']) // 4, 18)

class Realm(unittest.TestCase):
    def test_polity(s):
        g = P.Polity(dict(seed='x', form=W.form(176, 1082), role='head', name='瀾南', ppl=48000000, w=dict(c=176, y=1082, r='base')))
        with s.assertRaises(V.Rejected): g.send('tick', dict(n=8))
        t0 = g.s['t']
        for y in range(1082, 1092):
            g.send('world', W.realm_facts(176, y)); a = core(g.s); g.send('world', W.realm_facts(176, y)); s.assertEqual(a, core(g.s))
            for _ in range(4):
                if g.s['cr']: g.send('face', dict(k=P.B['cr'][g.s['cr']['k']]['opt'][0]['k']))
                g.send('tick', dict(n=1))
        s.assertGreater(g.s['t'], t0); s.assertEqual(V.digest(P.Polity.load(json.loads(json.dumps(g.save()))).s), V.digest(g.s))
    def test_land(s):
        """走進去的地：真的高低進得了格子；不給地勢，跟原來一模一樣。"""
        a = T.Realm(dict(seed='l', geo=W.geo(176, 1082), side=1000000)); s.assertEqual(V.digest(a.s), V.digest(T.Realm.load(json.loads(json.dumps(a.save()))).s)); s.assertNotEqual(V.digest(a.s), V.digest(T.Realm(dict(seed='l', side=1000000)).s))

class Book(unittest.TestCase):
    x = dict(id='L-a-p1', k='life', c=1, y0=10, y1=20, who='甲', sx='f', rev=3, end=0, tx='')
    def test_receipts(s):
        """E093、E290、E301、E309：收據在歷史旁邊；重送無效，倒退或改寫拒收。"""
        b = X.Book(); s.assertEqual([b.add(s.x), b.add(dict(s.x))], [1, 0]); s.assertEqual(b.add(dict(s.x, rev=4, y1=25)), 1)
        for bad in (dict(s.x, rev=4, y1=26), dict(s.x, rev=9, y1=12), dict(s.x, rev=9, y1=30, y0=5), dict(s.x, rev=9, y1=30, k='tile'), dict(s.x, id=''), {}):
            with s.assertRaises(X.Conflict): b.add(bad)
        b.add(dict(s.x, rev=5, y1=30, end=1))
        with s.assertRaises(X.Conflict): b.add(dict(s.x, rev=6, y1=31))
        s.assertEqual(len(b.r), 1)
    def test_page_has_no_way_back(s):
        """只有一個寫入者：人物那一層送出的訊息裡，沒有一種能改地圖。"""
        t = (ROOT / 'web/link.js').read_text('utf-8'); ops = set(re.findall(r"post\(\{ op: '(\w+)'", t)); s.assertEqual(ops, {'need', 'map', 'home', 'life', 'receipt', 'face', 'liveas', 'ready', 'cls', 'rects', 'top', 'toast', 'key', 'shown'})
        u = (ROOT / 'page/live.js').read_text('utf-8'); s.assertNotRegex(u, r'\b[DH]\.\w+(\[[^\]]*\])?\s*=[^=]'); s.assertIn("e.source !== frame.contentWindow", u)

@unittest.skipUnless(shutil.which('node'), '沒有 node')
class TwoCores(unittest.TestCase):
    """Python 和網頁是同一套規則：逐題、逐步比對。"""
    def pipe(s, a, js):
        p = subprocess.run(['python3', '-m', 'tests.fuzz_world', *a], capture_output=True, text=True, cwd=ROOT); s.assertEqual(p.returncode, 0, p.stderr[-800:])
        q = subprocess.run(['node', f'tests/{js}'], input=p.stdout, capture_output=True, text=True, cwd=ROOT); s.assertEqual(q.returncode, 0, (q.stdout + q.stderr)[-800:]); s.assertRegex(q.stdout, r'(?i)bad["\': ]*0\b')
    def test_life(s): s.pipe(('10', '160', '900'), 'check_saga.js')
    def test_polity(s): s.pipe(('10', '50', '900', 'polity'), 'check_polity.js')
    def test_tile(s): s.pipe(('6', '60', '900', 'tile'), 'check_tile.js')
    def test_valley(s): s.pipe(('5', '80', '900', 'valley'), 'check_core.js')
    def test_joint(s):
        """接點本身：同一題，兩邊答案要一字不差。"""
        r = random.Random(11); ask = []; mine = []; js = dict(realm_facts='realmFacts'); names = sorted(W.K, key=W.K.get)
        for _ in range(260):
            c, y = r.randrange(573), r.randrange(-4000, 2991)
            for f in ('facts', 'seat', 'place', 'realm_facts', 'geo', 'guard'): ask.append([js.get(f, f), c, y]); mine.append(getattr(W, f)(c, y))
            ask.append(['born', c, y, f'k{c}{y}']); mine.append(W.born(c, y, f'k{c}{y}', S.B['cls']))
        q = subprocess.run(['node', 'tests/world_node.js'], capture_output=True, text=True, cwd=ROOT, input=json.dumps(dict(keys=names, names=W.nm, cls=S.B['cls'], ask=ask), ensure_ascii=False)); s.assertEqual(q.returncode, 0, q.stderr[-500:]); s.assertEqual(q.stdout, X.canon(mine))
if __name__ == '__main__': unittest.main()
