"""權力交接：兩邊算得一樣、朝代不改、小孩要有人代管、親戚的年紀說得通、史料的大勢對得上。"""
import json, shutil, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import heir_candidate as R
class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = R.load(ROOT / 'page'); cls.caps = sorted(p['cap'] - 1 for p in cls.h.w.H['pol'].values()); cls.L = {c: cls.h.chain(c) for c in cls.caps}; cls.all = [p for l in cls.L.values() for p in l]
    def share(s, q, f): l = [p for p in s.all if q(p)]; return sum(map(f, l)) / len(l)
    def test_built(s):
        a = (ROOT / 'content/world/heir.json').read_text('utf-8'); s.assertEqual(a, (ROOT / 'page/heir.json').read_text('utf-8')); subprocess.run([sys.executable, '-m', 'tools.build_heir'], cwd=ROOT, check=True, capture_output=True); s.assertEqual(a, (ROOT / 'content/world/heir.json').read_text('utf-8'))
    def test_same_in_page(s):
        if not shutil.which('node'): s.skipTest('no node')
        a = subprocess.run([sys.executable, '-m', 'tests.fuzz_heir', '10', '300', '4'], cwd=ROOT, capture_output=True); b = subprocess.run(['node', 'tests/check_heir.js'], cwd=ROOT, input=a.stdout, capture_output=True); s.assertIn('"bad":0', b.stdout.decode(), b.stderr.decode()[-400:] + b.stdout.decode()[-600:])
    def test_no_gap(s):
        """一位接一位，中間沒有空白，也沒有人在位負年"""
        for l in s.L.values():
            for a, b in zip(l, l[1:]): s.assertEqual(a['b'], b['a']); s.assertGreater(a['b'], a['a'])
    def test_dynasty_kept(s):
        """地圖上的朝代一個都沒有改：開國那年換一家，中間不管怎麼換都是同一家"""
        for c, l in s.L.items():
            r, D = s.h.dyn(c)
            for a, b, n in D:
                q = [p for p in l if a <= p['a'] < b]; s.assertTrue(q and q[0]['a'] == a, (r, n))
                if a >= -4000: s.assertIn(q[0]['how'], ('new', 'first'))
                home = [p for p in q[1:] if s.h.home(p['k']) and p['how'] not in ('pick', 'vote', 'vice', 'lot', 'queen')]; s.assertTrue(all(p['hs'] == l[p['root']]['hs'] and p['rel'] != 'none' for p in home), (r, n))
    def test_child_needs_regent(s):
        for p in s.all: s.assertEqual(bool(p['reg']), p['a'] - p['born'] < 18); s.assertEqual(bool(p['by']), bool(p['reg'])); s.assertTrue(not p['reg'] or s.h.F['set'][p['k']]['kid'] or p['how'] in ('first', 'new'), p)
    def test_kin(s):
        """孩子比父母至少小十五歲；最多往上追五代；追到的都是更早的人"""
        for c, l in s.L.items():
            for p in l:
                if p['rel'] == 'child': s.assertGreaterEqual(p['born'] - l[p['pa']]['born'], 14, p)
                w = s.h.path(c, p['g']); s.assertLessEqual(len(w), 6); s.assertEqual(w, sorted(set(w)))
    def test_history(s):
        """大勢：王朝時代將近一半不得善終；長子繼承的王國比較穩；草原比較亂；現代照任期換"""
        bad = lambda p: p['end'] in ('kill', 'out', 'fall', 'lost'); q = lambda *k: (lambda p: p['k'] in k and p['how'] not in ('war',)); dy = s.share(q('dynasty.iron', 'dynasty.song'), bad); s.assertTrue(.28 < dy < .60, dy)
        s.assertLess(s.share(q('kingdom.song'), bad), s.share(q('kingdom.old'), bad)); s.assertGreater(s.share(q('nomad.old', 'nomad.song'), bad), .3); s.assertGreater(s.share(q('nation.now'), lambda p: p['end'] == 'term'), .7); s.assertLess(s.share(q('nation.now'), lambda p: p['end'] in ('kill', 'out')), .03)
    def test_odds(s):
        """條件怎麼改，機會就往說得通的方向走"""
        o = dict(kids=[24, 20, 17], named=1, bro=1, mom=0, gen=0, mood=60); f = lambda k, **x: s.h.odds(k, {**o, **x}); g = lambda k, **x: s.h.hold(k, {**o, **x})
        for k in ('dynasty.iron', 'dynasty.song', 'kingdom.song', 'kingdom.old', 'nomad.old'):
            s.assertEqual(sum(f(k).values()), 1000); s.assertGreater(f(k, named=0)['fight'], f(k)['fight']); s.assertGreater(f(k, gen=1)['coup'], f(k)['coup']); s.assertEqual(f(k, kids=[])['son'], 0); s.assertEqual(f(k, bro=0)['bro'], 0); s.assertGreaterEqual(f(k, mood=20)['fight'], f(k)['fight'])
            s.assertGreater(g(k), g(k, named=0)); s.assertGreater(g(k), g(k, gen=1)); s.assertGreater(g(k), g(k, kids=[6], mom=1)); s.assertGreater(g(k), g(k, mood=15))
        s.assertEqual(f('nomad.old', kids=[5])['son'] + f('nomad.old', kids=[5])['any'] < f('nomad.old')['son'], True); s.assertEqual(f('nation.now'), f('nation.now', kids=[]))
    def test_every_set_complete(s):
        for k, S in s.h.F['set'].items(): s.assertEqual(sum(S['w'].values()), 1000); s.assertEqual(set(S['l']), {'gov', 'war', 'house', 'dep'})
    def test_history_untouched(s):
        a = json.dumps(s.h.w.Z['st']); s.h.chain(5); s.assertEqual(a, json.dumps(s.h.w.Z['st']))
if __name__ == '__main__': unittest.main()
