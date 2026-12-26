"""行軍和補給：隊伍多長、吃多少、糧送得到多遠、斷了會怎樣。規則在 src/march_candidate.py，說明在 docs/map/MARCH_RULES.md。"""
import json, shutil, subprocess, sys, unittest
from pathlib import Path
from src import climate_candidate as K, march_candidate as M, road_candidate as RD, world_candidate as X
ROOT = Path(__file__).resolve().parents[1]; P = ROOT / 'page'
class Army(unittest.TestCase):
    @classmethod
    def setUpClass(cls): W = X.load(P); cls.g = M.March(W, RD.Roads(W, json.loads((P / 'way.json').read_text('utf-8'))['l']), K.load(P)); cls.W = cls.g.wars()
    def run_(self, **o): return self.g.run({**dict(a=127, b=113, y=1082, d=245, n=30000, feed='both', seed=1), **o})
    def test_same_in_page(self):
        if not shutil.which('node'): self.skipTest('no node')
        a = subprocess.run([sys.executable, '-m', 'tests.fuzz_march', '60', '7'], cwd=ROOT, capture_output=True); b = subprocess.run(['node', 'tests/check_march.js'], cwd=ROOT, input=a.stdout, capture_output=True); self.assertIn('"bad":0', b.stdout.decode(), b.stderr.decode()[-300:] + a.stderr.decode()[-300:])
    def test_column_length(self):
        """三萬人的縱隊好幾十公里長，隊頭紮營的時候隊尾還沒出發；人多一倍，隊伍就長一倍左右"""
        m = self.g.make(127, 1082, 30000); a = self.g.length(self.g.column(m, 4)); b = self.g.length(self.g.column(self.g.make(127, 1082, 60000), 4)); self.assertTrue(30000 < a < 90000, a); self.assertTrue(1.8 < b / a < 2.2); self.assertGreater(a, self.g.length(self.g.column(m, 15)))      # 路寬，並排的人多，隊伍就短
        kinds = [z[0] for z in self.g.column(m, 4)]; self.assertEqual((kinds[0], kinds[-1]), ('cav', 'cav')); self.assertLess(kinds.index('foot'), kinds.index('cart'))      # 騎兵在前後，車在步兵後面
    def test_every_age(self):
        """每個時代的隊伍長得不一樣"""
        o = {}
        for y in (-3000, -800, 500, 1082, 1700, 1880, 2000): m = self.g.make(127, y, 5000); o[y] = (m['k'], {z[0] for z in self.g.column(m, 5)})
        self.assertIn('porter', o[-3000][1]); self.assertIn('cav', o[1082][1]); self.assertIn('gun', o[1700][1]); self.assertEqual(o[2000][1], {'scout', 'tank', 'truck', 'gun', 'supply'}); self.assertEqual([v[0] for v in o.values()], sorted(v[0] for v in o.values()))
    def test_porters_eat_the_load(self):
        """沈括算過：靠人挑糧，走十幾天，挑的就快被自己吃完了。這裡挑夫送得到的距離也在兩百公里上下"""
        g = self.g; h = M.HAUL[M.HK['porter']]; far = lambda km: h['cap'] * 100 - h['eat'] * (2 * km * 100 // h['v'] + M.P['TURN'] * 100) // 10 > h['cap'] * 8; km = max(k for k in range(10, 900, 5) if far(k)); self.assertTrue(180 <= km <= 320, km); self.assertTrue(9 <= km / h['v'] <= 18)
    def test_boats_beat_carts_beat_men(self):
        """同樣多的人手，走水路送到的最多，牛車其次，人挑最少"""
        r = {}
        for k in ('porter', 'ox', 'boat'): h = M.HAUL[M.HK[k]]; d = 2 * 150 * 100 // h['v'] + 200; r[k] = (h['cap'] * 100 - h['eat'] * d // 10) / d / h['men']
        self.assertGreater(r['ox'], 2 * r['porter']); self.assertGreater(r['boat'], 5 * r['ox'])
    def test_cut_supply(self):
        """糧道斷了就餓肚子、有人逃；派人護糧，被襲的次數變少"""
        o = dict(a=198, b=113, mode='land', feed='line', crew=40000, y=1082, d=60, n=20000); a = self.run_(**o); b = self.run_(**o, cut=[[4, 60]]); self.assertGreater(b['dead']['hunger'], a['dead']['hunger']); self.assertGreater(max(f[11] for f in b['F']), max(f[11] for f in a['F'])); q = {**o, 'a': 127, 'b': 198, 'crew': 60000}; raids = lambda g: sum(sum(1 for e in self.run_(**q, guard=g, seed=s)['ev'] if M.EV[e[1]] == 'raid') for s in range(6)); self.assertGreater(raids(0), raids(400))
    def test_distance_kills_supply(self):
        """離家越遠，同樣的人手送到的糧越少"""
        r = self.run_(a=127, b=198, mode='land', feed='line', crew=30000, n=30000); F = [f for f in r['F'] if f[0] == 0]; n = len(F); self.assertGreater(sum(f[4] for f in F[3:n // 4]) / max(1, n // 4 - 3), 1.3 * sum(f[4] for f in F[-n // 5:]) / max(1, n // 5))
    def test_snow_slows(self):
        """同一條路，冬天走得比秋天慢"""
        f = lambda d: self.run_(a=198, b=324, y=1082, d=d, n=8000, mode='land'); a, b = f(250), f(5); t = lambda r: max(x[1] for x in r['F'][:40]); self.assertGreater(t(a), t(b)); self.assertLess(min(f[6] for f in b['F'][:30]), min(f[6] for f in a['F'][:30]))
    def test_edited_climate_changes_the_march(self):
        """把那幾年改冷八度、多下雪，同一支軍隊走得更慢、死得更多"""
        c = M.March(self.g.w, self.g.r, K.load(P, [dict(a=1080, b=1090, t=-80, p=600)])); o = dict(a=198, b=324, y=1082, d=330, n=20000, mode='land', seed=1); a, b = self.g.run(o), c.run(o); t = lambda r: r['F'][min(30, len(r['F']) - 1)]; self.assertGreater(t(a)[1], t(b)[1]); self.assertGreater(sum(b['dead'].values()) / len(b['F']), sum(a['dead'].values()) / len(a['F']))
    def test_result_shape(self):
        r = self.run_(); self.assertEqual(r['men'] + sum(r['dead'].values()), 30000); self.assertIn(r['res'], ('win', 'lose', 'quit', 'gone')); self.assertEqual([e[0] for e in r['ev']], sorted(e[0] for e in r['ev'])); self.assertTrue(all(len(f) == 13 and 0 <= f[1] <= r['km'] for f in r['F'])); self.assertEqual(r, self.run_())
    def test_bad_input(self):
        for o, c in ((dict(b=127), 'BAD_ARGS'), (dict(a=-1), 'BAD_ARGS'), (dict(y=9999), 'BAD_ARGS'), (dict(d=400), 'BAD_ARGS'), (dict(n=10), 'MEN'), (dict(n=10 ** 8), 'MEN'), (dict(feed='x'), 'BAD_ARGS'), (dict(mode='fly'), 'BAD_ARGS'), (dict(guard=900), 'BAD_ARGS'), (dict(crew=-1), 'BAD_ARGS'), (dict(cut=[[1]]), 'BAD_ARGS'), (dict(n=1.5), 'BAD_ARGS')):
            with self.assertRaises(ValueError) as e: self.run_(**o)
            self.assertEqual(str(e.exception), c, o)
    def test_past(self):
        """歷史上每一次換人管，都推得出一條走得通的路；算兩次一樣；大多數打得下來"""
        self.assertGreater(len(self.W), 100); r = [self.g.past(i, self.W) for i in range(0, len(self.W), 9)]; r = [x for x in r if x]; self.assertGreater(len(r), 10); self.assertGreater(sum(x['res'] == 'win' for x in r), len(r) * .6); self.assertEqual(self.g.past(9, self.W), self.g.past(9, self.W)); 
        for x in r: self.assertTrue(self.W[x['war']['i']]['y0'] <= x['o']['y'] <= self.W[x['war']['i']]['y1'])
    def test_graft(self):
        """寫進歷史：從下一個年份起換人管，原本的歷史下一次讓它換人管就照原本的；打下它的國丟了都城，也還回去"""
        Y = [0, 10, 20, 30, 40, 50]; own = [[0, 1], [0, 2, 4, 3], [0, 2]]; cap = {1: 1, 2: 3, 3: 2}; self.assertEqual(M.graft(own, Y, cap, [dict(y=12, to=1, c=[1])])[1], [0, 2, 2, 1, 4, 3]); self.assertEqual(M.graft(own, Y, cap, []), own); own2 = [[0, 1, 3, 2], [0, 2], [0, 2]]; self.assertEqual(M.graft(own2, Y, cap, [dict(y=0, to=1, c=[1])])[1], [0, 2, 1, 1, 3, 2]); self.assertEqual(M.graft(own, Y, cap, [dict(y=0, to=1, c=[0])]), own); self.assertEqual(M.graft(own, Y, cap, [dict(y=99, to=1, c=[1])]), own)
        for bad in ('x', [dict(y=0, to=99, c=[1])], [dict(y=0, to=1, c=[])], [dict(y=0, to=1, c=[1, 1])], [dict(y=.5, to=1, c=[1])], [dict(y=0, to=1, c=[1])] * 41):
            with self.assertRaises(ValueError): M.warcheck(bad, 3, {1, 2, 3})
if __name__ == '__main__': unittest.main()
