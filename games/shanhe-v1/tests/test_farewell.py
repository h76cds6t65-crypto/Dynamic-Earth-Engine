"""生與死：兩邊一樣；七種政體、每個時代、每種人家都有規矩；階層高的花得多；預防要會了才有；數字和一生的表對得上。"""
import hashlib, json, shutil, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import farewell_candidate as F, world_candidate as X
class Farewell(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.f = F.load(ROOT / 'page'); cls.R = cls.f.F['rite']; cls.base = json.loads((ROOT / 'content/saga/base.json').read_text('utf-8'))
    def some(self):
        for c in range(0, self.f.w.n, 7):
            for y in range(-3900, 2950, 350): yield c, y
    def test_same_in_page(self):
        if not shutil.which('node'): self.skipTest('no node')
        a = subprocess.run([sys.executable, '-m', 'tests.fuzz_farewell', '250', '11'], cwd=ROOT, capture_output=True); b = subprocess.run(['node', 'tests/check_farewell.js'], cwd=ROOT, input=a.stdout, capture_output=True)
        self.assertIn('"bad":0', b.stdout.decode(), b.stderr.decode()[-400:])
    def test_built(self):
        """文字檔改了要記得重新產生"""
        old = (ROOT / 'content/world/farewell.json').read_bytes(); subprocess.run([sys.executable, '-m', 'tools.build_farewell'], cwd=ROOT, check=True, capture_output=True); self.assertEqual(old, (ROOT / 'content/world/farewell.json').read_bytes()); self.assertEqual(old, (ROOT / 'page/farewell.json').read_bytes())
    def test_all_forms(self):
        self.assertEqual({r['form'] for r in self.R.values()}, {'band', 'nomad', 'tribe', 'city', 'kingdom', 'dynasty', 'nation'})
        for form, ranks in dict(city='012345', kingdom='012345', dynasty='012345', nation='12345', nomad='1245', tribe='124', band='2').items():
            self.assertTrue(set(ranks) <= {x for r in self.R.values() if r['form'] == form for x in r['r']}, form)
    def test_every_house(self):
        """地圖上抽到的每一縣、每一年、每一種人家，都答得出怎麼生、怎麼防、怎麼送"""
        seen = set()
        for c, y in self.some():
            for so, cls, n, r, w in self.f.houses(c, y):
                t = self.f.rite(c, y, so, r); seen.add(t['k']); self.assertTrue(t['who'] and t['body'] and t['at'] and t['mark'] and t['bring'] and len(t['birth']) == 3 and t['day'] >= 1 and len(t['steps']) >= 3, (c, y, so, cls))
                d = [x[0] for x in t['steps']]; self.assertEqual(d, sorted(d)); self.assertEqual({k for k, _, _ in self.f.causes(c, y, so)}, {'baby', 'child', 'birth', 'plague', 'war', 'away', 'flood', 'old'}, (c, y, so)); self.assertTrue(self.f.guards(c, y, so, r), (c, y, so, cls))
        self.assertGreater(len(seen), 20)
    def test_rank(self):
        """同一套規矩裡，階層越高，花得越多、來的人越多、下葬不會更早（現代例外）"""
        for k, r in self.R.items():
            q = [r['r'][x] for x in sorted(r['r'])]; self.assertEqual([x[3] for x in q], sorted(x[3] for x in q), k); self.assertEqual([x[4] for x in q], sorted(x[4] for x in q), k); self.assertEqual([x[1] for x in q[:-1]], sorted(x[1] for x in q[:-1]), k)
    def test_known(self):
        """有出處的幾個數字：諸侯五個月、大夫三個月；宋代官員守二十七個月、皇帝以日易月二十七天；漏澤園一副棺六百文"""
        r = self.R; self.assertEqual((r['kingdom.iron']['r']['5'][1], r['kingdom.iron']['r']['4'][1]), (150, 90)); self.assertEqual((r['dynasty.song']['r']['5'][1:3], r['dynasty.song']['r']['4'][2]), ([210, 27], 820)); self.assertIn('六百文', r['dynasty.song']['r']['0'][5]); self.assertEqual(r['city.old']['r']['2'][1], 3)
    def test_guard_needs_tech(self):
        """沒有人會，就沒有；輪不到的，說得出輪不到"""
        f = self.f; g = {x['k']: x for x in f.F['guard']}; low = 0
        for c, y in self.some():
            for so, cls, n, r, w in f.houses(c, y):
                for k, v in f.guards(c, y, so, r):
                    self.assertTrue(f.can(g[k], c, y)); low += v == 1
        self.assertGreater(low, 100); self.assertEqual({k for k, x in g.items() if x['v'] < 0}, {'elixir'})
        for x in f.F['guard']:
            for t in x['tech']:
                for k in t.split('/'): self.assertIn(k, f.w.K, x['k'])
    def test_toll(self):
        """每年走的人占百分之幾：以前三到五，現在一上下。走的人裡孩子的比例越來越少"""
        f = self.f; a = f.toll(176, 1082, 1000000, 1000000); b = f.toll(176, 2026, 1000000, 1000000); self.assertTrue(28000 < a['dead'] < 50000 and 9000 < b['dead'] < 20000, (a, b)); self.assertGreater((a['baby'] + a['kid']) / a['dead'], .4); self.assertLess((b['baby'] + b['kid']) / b['dead'], .02); self.assertEqual(a['born'], a['dead'])
    def test_no_child_harm_words(self):
        s = (ROOT / 'content/world/farewell.txt').read_text('utf-8')
        for w in ('自殺', '上吊', '投河', '血淋', '屍塊', '斬首', '砍頭'): self.assertNotIn(w, s)
    def test_history_untouched(self):
        d = lambda w: hashlib.sha256(json.dumps([w.H, w.L['b']], sort_keys=True, ensure_ascii=False).encode()).hexdigest(); self.assertEqual(d(X.load(ROOT / 'page')), d(self.f.w))
if __name__ == '__main__': unittest.main()
