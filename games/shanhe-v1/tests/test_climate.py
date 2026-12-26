"""氣候：底子對不對、改了有沒有用、改錯會不會被擋。規則在 src/climate_candidate.py，說明在 docs/map/CLIMATE_RULES.md。"""
import shutil, subprocess, sys, unittest
from pathlib import Path
from src import climate_candidate as K
ROOT = Path(__file__).resolve().parents[1]; P = ROOT / 'page'; mk = lambda L=None: K.load(P, L); NAMES = {'路公渡': 176, '瀾南都城': 127, '墨川': 100}
class Climate(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.c = mk(); cls.N = cls.c.n
    def test_same_in_page(self):
        if not shutil.which('node'): self.skipTest('no node')
        for a, b in (('fuzz_climate', 'check_climate'), ('fuzz_clim_road', 'check_clim_road')):
            x = subprocess.run([sys.executable, '-m', 'tests.' + a, *(['200'] if a == 'fuzz_climate' else [])], cwd=ROOT, capture_output=True); y = subprocess.run(['node', f'tests/{b}.js'], cwd=ROOT, input=x.stdout, capture_output=True); self.assertIn('"bad":0', y.stdout.decode(), (a, y.stdout.decode()[-300:], y.stderr.decode()[-300:], x.stderr.decode()[-300:]))
    def test_same_when_untouched(self):
        """沒改過，每一縣每一年的倍數剛好是一千，寫出去的是空的"""
        c = self.c
        for y in (-3000, 1, 1082, 1650, 2026, 2900):
            for i in range(0, self.N, 7): self.assertEqual((c.food(i, y), c.wont(i, y), c.dry(i, y), c.wet(i, y)), (1000,) * 4)
        self.assertTrue(all(q == '' for q in c.out())); self.assertEqual(c.world(1500), 0)
    def test_real_numbers(self):
        """1961 到 1990 年的平均，和真的測站差不多：北邊冷、南邊熱、季風區夏天的雨多"""
        c = self.c; hot = [i for i in range(self.N) if abs(c.lat[i]) < 150]; cold = [i for i in range(self.N) if c.lat[i] > 480]
        av = lambda l, y=1975: sum(sum(c.year(i, y)[0]) for i in l) / 120 / len(l)
        self.assertGreater(av(hot), 22); self.assertLess(av(cold), 3)
        T, R = c.year(127, 1975); self.assertGreater(sum(R[4:9]), 1.4 * sum(R[10:] + R[:3])); self.assertTrue(T.index(max(T)) in (6, 7))
    def test_past_and_future(self):
        """六千年前比工業化以前暖，小冰期冷，現代最暖"""
        r = lambda y: self.c.real(176, y); self.assertGreater(r(-3500), r(1700)); self.assertLess(r(1650), r(1000) + 5); self.assertGreater(r(2026), r(1900) + 80)
    def test_colder_means_less_food_in_the_north(self):
        c = mk([dict(a=1300, b=1850, t=-20)]); n = [i for i in range(self.N) if 300 < c.lat[i] < 450 and self.c.cap(i, 1500)[2] > 400]; v = [c.food(i, 1600) for i in n]; self.assertLess(sum(v) / len(v), 960); self.assertGreater(min(v), 500)
        self.assertEqual({c.food(i, 1200) for i in n}, {1000}); self.assertTrue(all(990 <= c.food(i, 2100) <= 1010 for i in n))      # 還沒改的年份、改完很久以後都和原本一樣
    def test_people_follow_slowly(self):
        """糧少了，人不是當年就少；二、三十年才降到新的數目"""
        c = mk([dict(a=1000, b=1400, t=-40)]); i = min(range(self.N), key=lambda i: c.ratio(i, 1200) if self.c.cap(i, 1200)[2] > 500 else 9999); r = c.ratio(i, 1200); self.assertLess(r, 900)
        a, b, d = c.food(i, 1010), c.food(i, 1040), c.food(i, 1150); self.assertGreater(a, b); self.assertGreater(b + 1, d); self.assertLess(abs(d - r), 25)
    def test_dry_and_wet(self):
        d = mk([dict(a=0, b=2000, p=-400)]); w = mk([dict(a=0, b=2000, p=500)]); i = 199; self.assertGreater(d.dry(i, 1000), 1400); self.assertLess(d.wet(i, 1000), 600); self.assertGreater(w.wet(i, 1000), 1800); self.assertLess(w.dry(i, 1000), 900)
    def test_places(self):
        """只改一塊地方，別的地方不動"""
        c = mk([dict(a=0, b=2000, t=-50, w=['at', 176, 500])]); self.assertLess(c.edit(176, 1000)[0], -450); far = [i for i in range(self.N) if c.km(176, i) > 800]; self.assertTrue(far and all(c.food(i, 1000) == 1000 for i in far))
        n = mk([dict(a=0, b=2000, t=-50, w=['lat', 330, 480])]); self.assertTrue(all(n.food(i, 1000) == 1000 for i in range(self.N) if n.lat[i] < 280)); one = mk([dict(a=0, b=2000, t=30, w=['c', 5, 9])]); self.assertEqual([i for i in range(self.N) if one.edit(i, 1000)[0]], [5, 9])
    def test_snow_and_ice(self):
        c, w = self.c, mk([dict(a=0, b=2000, t=-60)]); S = lambda k: sum(k.snow(*k.year(i, 1000), 0, 500) > 2 for i in range(0, self.N, 3)); I = lambda k: sum(k.ice(i, 1000, 0) for i in range(0, self.N, 3)); self.assertGreater(S(w), S(c)); self.assertGreater(I(w), I(c)); self.assertFalse(c.ice(127, 1000, 6))
    def test_days_add_up(self):
        """一天一天的天氣加起來，和那一個月的平均差不多；同樣的條件每次都一樣"""
        c = self.c; T, R = c.year(127, 1082); d = [c.day(127, 1082, x, 3) for x in range(365)]; self.assertEqual(d, [c.day(127, 1082, x, 3) for x in range(365)]); self.assertLess(abs(sum(v[0] for v in d) / 365 - sum(T) / 12), 25); self.assertTrue(.5 < sum(v[1] for v in d) / sum(R) < 1.7)
    def test_packed(self):
        """寫進 disaster.json 的那一串，讀回來要和直接算的差不多"""
        c = mk([dict(a=-1000, b=300, t=-25), dict(a=1200, b=1210, p=-600)]); o = c.out()
        for i in range(0, self.N, 41):
            for y in range(-3900, 2950, 137): self.assertLessEqual(abs(K.lift(o[i], y) - c.food(i, y)), 45, (i, y))
    def test_bad_input(self):
        for L in ([dict(a=5, b=5, t=1)], [dict(a=0, b=10, t=101)], [dict(a=0, b=10, p=-901)], [dict(a=0, b=10, t=1.5)], [dict(a=-5000, b=10, t=1)], [dict(a=0, b=10, w=['lat', 5, 1])], [dict(a=0, b=10, w=['at', 999, 500])], [dict(a=0, b=10, w=['c'])], [dict(a=0, b=10, w=['x'])], [dict(a=0, b=10)] * 61, 'x'):
            with self.assertRaises(ValueError): mk(L)
if __name__ == '__main__': unittest.main()
