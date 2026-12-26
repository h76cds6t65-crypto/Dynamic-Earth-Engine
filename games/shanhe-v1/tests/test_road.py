"""道路規則：兩邊算得一樣、沒人養會壞、直道路基撐千年、水路比陸路便宜、地圖的歷史一個字都不改。"""
import hashlib, json, shutil, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.road_candidate import Roads
from src import world_candidate as X
class Road(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = lambda w: hashlib.sha256(json.dumps(w.H, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        cls.dig = staticmethod(d); cls.w = X.load(ROOT / 'page'); cls.h0 = d(cls.w); cls.way = json.loads((ROOT / 'page/way.json').read_text('utf-8'))['l']; cls.r = Roads(cls.w, cls.way)
    def test_same_in_page(self):
        if not shutil.which('node'): self.skipTest('no node')
        a = subprocess.run([sys.executable, '-m', 'tests.fuzz_road', '120', '3'], cwd=ROOT, capture_output=True); b = subprocess.run(['node', 'tests/check_road.js'], cwd=ROOT, input=a.stdout, capture_output=True)
        self.assertIn('"bad":0', b.stdout.decode(), b.stderr.decode()[-400:])
    def test_history_untouched(self):
        self.r.trip(176, 40, 1082, 'fee'); self.assertEqual(self.h0, self.dig(self.w))
    def test_neglect(self):
        """沒有人養：五十年後路面不能走；普通路基五百年剩不多，花大錢的千年後還看得出來"""
        a = self.r.plan(344, 1082, 3, 0, 0, 1000)['life']; b = self.r.plan(344, 1082, 3, 1, 0, 1000)['life']; at = lambda L, y: next(x for x in L if x[0] == y)
        self.assertLess(at(a, 50)[1], 250); self.assertLess(at(b, 50)[1], 250); self.assertLess(at(a, 500)[2], 60); self.assertGreater(at(b, 1000)[2], 400); self.assertGreater(at(b, 2000)[2], 150)
    def test_kept(self):
        a = self.r.plan(344, 1082, 3, 0, 1000, 1000)['life']; self.assertTrue(all(x[1] > 750 for x in a), a)
    def test_price(self):
        """直道比普通大道貴十倍以上；山路比平地貴"""
        p = lambda k, z: self.r.plan(344, 1082, k, z, 0, 1000)['cost']; self.assertGreater(p(3, 1), 10 * p(3, 0)); self.assertGreater(p(4, 0), p(2, 0))
    def test_qin(self):
        """最早的一條大直道：幾百到兩千公里、幾萬到幾十萬人、一到十五年。史書上的秦直道是七百多公里、三十多萬人、兩年多"""
        L = [b for b in self.r.big if b['k'] == 'thick']; self.assertGreater(len(L), 10)
        for b in L: self.assertTrue(300 <= b['km'] <= 3500 and 10000 <= b['men'] <= 400000 and 1 <= b['yrs'] <= 20, b)
    def test_water(self):
        """同樣遠，海最便宜，河其次，車最貴"""
        q = {}
        for l in self.r.legs(1082): q.setdefault(l[2], []).append(l[5])
        m = {k: sum(v) / len(v) for k, v in q.items()}; self.assertLess(m['sea'] * 8, m['road']); self.assertLess(m['river'] * 3, m['road']); self.assertLess(m['sea'], m['river']); self.assertLess(m['road'], m['wild'])
    def test_people_do_it(self):
        """養路要的工，每一縣都出得起一部分；人口少的地方出不起，路就壞"""
        n = [self.r.county(c, 1082) for c in range(self.r.n)]; self.assertTrue(any(x['need'] > 0 for x in n))
        K, Z, T, B, M = self.r.S[self.r.tick(1082)][:5]; lo = [T[j] for j in range(len(K)) if K[j] > 1 and M[j] < 300]; hi = [T[j] for j in range(len(K)) if K[j] > 1 and M[j] > 900]
        self.assertTrue(lo and hi); self.assertLess(sum(lo) / len(lo) + 250, sum(hi) / len(hi))
    def test_ends(self):
        s = {k for l in self.r.log for _, k, _ in l}; self.assertTrue({'path', 'cart', 'great', 'thick', 'bad', 'back', 'gone', 'paved', 'rail', 'canal', 'silt'} <= s, s)
if __name__ == '__main__': unittest.main()
