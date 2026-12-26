import random
import unittest

from src import tech_history as H
from src import tech_rules_candidate as T


class Tree(unittest.TestCase):
    def test_no_dangling_and_no_loop(self):
        self.assertEqual(T.audit(), [])
        self.assertEqual(len(T.KEYS), len(set(T.KEYS)))
        for i, k in enumerate(T.KEYS):
            for q in T.NODES[k]['need'] + [[T.NODES[k]['mode']]]:
                for p in q:
                    if p:
                        self.assertLess(T.KI[p], i, k)

    def test_audit_catches_mistakes(self):
        bad = {k: dict(v) for k, v in T.NODES.items()}
        bad['steam'] = dict(bad['steam'], need=[['pump'], ['magic']], mode='iron', stuff=['mithril'])
        self.assertEqual(len(T.audit(bad)), 3)

    def test_newton_needs_a_new_way_of_thinking(self):
        """同一條理管天也管地：要先知道沒擋住就一直動、地球繞太陽、圖形可以寫成算式，還要有星表、望遠鏡、火炮、鐘攢出來的怪事"""
        n = T.NODES['laws']
        self.assertEqual({p for q in n['need'] for p in q}, {'inertia', 'sun', 'coord'})
        self.assertTrue({'cal', 'scope', 'gun', 'clock'} <= set(n['odd']))
        for k in ('plane', 'space'):
            self.assertEqual(T.NODES[k]['mode'], 'laws')

    def test_everything_new_rests_on_something(self):
        for k, v in T.NODES.items():
            if k not in T.GIVEN:
                self.assertTrue(v['need'], k)

    def test_more_than_one_way(self):
        """有的格子不只一條路：底子寫成 a/b，有一樣就行；真的有這樣的格子，而且每一條路都先存在"""
        two = [k for k, v in T.NODES.items() if any(len(q) > 1 for q in v['need'])]
        self.assertGreater(len(two), 10)

    def test_big_enough(self):
        self.assertGreater(len(T.KEYS), 250)
        self.assertEqual({v['lane'] for v in T.NODES.values()}, set(range(len(T.LANES))))

    def test_held_out_difficulty_was_not_fitted(self):
        """拿來檢查的那一半，難度只能是原本填的數字加上整體的平移：平移只看原本的難度、手藝、是不是想法、有多深"""
        p = {k: float(v) for k, v in (x.split(':') for x in H.PRIOR.split())}
        by = {}
        for k in H.HELD:
            v = T.NODES[k]
            by.setdefault((p[k], v['hand'], v['lane'] == 0, bool(v['mode']), H.depth(k)), set()).add(v['hard'])
        # 有十幾格是難度定好以後才補上第二條路，疊的層數可能少算一層，所以容許差半級
        self.assertTrue(all(max(s) - min(s) <= .5 for s in by.values()), by)

    def test_held_out_list(self):
        self.assertFalse(set(H.CAL) & set(H.HELD))
        self.assertEqual(set(H.CAL) | set(H.HELD) | set(H.FUTURE) | set(H.GIVEN) | set(H.LATER) | set(H.ADDED), set(T.KEYS))
        self.assertFalse((set(H.CAL) | set(H.HELD)) & set(H.ADDED))


class Spark(unittest.TestCase):
    def test_without_the_idea_it_is_fifty_times_harder(self):
        a, b = (T.spark(20, 100, 700, 3, 0, m, False, 1000) for m in (True, False))
        self.assertAlmostEqual(b / a, T.P['BLIND'] / 1000)

    def test_no_puzzle_no_new_idea(self):
        self.assertEqual(T.spark(20, 100, 1000, 4, 0, True, False, 0), 0)
        self.assertGreater(T.spark(20, 100, 1000, 4, 0, True, False, 900), T.spark(20, 100, 1000, 4, 0, True, False, 300))

    def test_more_heads_help_and_hearing_helps(self):
        f = lambda w, h=False: T.spark(5, w, 1000, 3, 0, True, h, 1000)
        self.assertGreater(f(200), f(100))
        self.assertAlmostEqual(f(100, True) / f(100), T.P['HEARD'])

    def test_each_level_is_harder(self):
        v = [T.hard(i) for i in range(7)]
        self.assertEqual(v, sorted(v))
        self.assertLess(v[0], v[1])

    def test_odds_stay_below_one(self):
        self.assertEqual(T.odds(0, 100), 0)
        self.assertLess(T.odds(5, 1000), 1)


class People(unittest.TestCase):
    def test_nobody_teaches_nobody(self):
        self.assertEqual(T.pupils(0, 50, 100, 0, 9), 0)
        self.assertEqual(T.shake(0, 20, 999), 0)

    def test_never_more_than_the_place_can_feed(self):
        for m in (1, 5, 40, 300):
            self.assertLessEqual(T.pupils(m, 60, 200, 0, 9), max(m, 60))

    def test_books_help_hard_crafts(self):
        self.assertGreater(T.pupils(4, 100, 25, 3, 5), T.pupils(4, 100, 25, 3, 0))
        self.assertEqual(T.pupils(4, 100, 25, 0, 5), T.pupils(4, 100, 25, 0, 0))

    def test_a_book_steadies_a_small_craft(self):
        for u in (0, 200, 900):
            self.assertLess(abs(T.shake(3, 20, u, 1) - 3), abs(T.shake(3, 20, u) - 3))
        self.assertGreater(T.pupils(4, 100, 25, 0, 5, 1000, True), T.pupils(4, 100, 25, 0, 0, 1000, True))

    def test_few_masters_are_fragile(self):
        """三個師傅的手藝，比三百個的容易斷"""
        def alive(m0):
            r = random.Random(4)
            n = 0
            for _ in range(300):
                m = m0
                for _ in range(20):
                    x = T.shake(T.pupils(m, m0, 25, 2, 0), 25, r.randrange(1000))
                    m = max(0, int(x) + (r.random() < x - int(x))) if x > 0 else 0
                n += m > 0
            return n
        self.assertLess(alive(3), alive(12))
        self.assertEqual(alive(300), 300)
        self.assertGreater(alive(3), 40)


class Skill(unittest.TestCase):
    def test_practice_makes_it_solid(self):
        g = [T.grade(y, 100, 2) for y in (0, 20, 60, 200, 1000)]
        self.assertEqual(g, sorted(g))
        self.assertEqual(g[0], 100)
        self.assertLess(g[-1], 1000)
        self.assertGreater(T.grade(40, 100, 0), T.grade(40, 100, 3))

    def test_dial(self):
        self.assertEqual(T.grade(0, 100, 2, 0), 1000)
        self.assertLess(T.grade(30, 100, 2, 3000), T.grade(30, 100, 2))

    def test_half_steps(self):
        self.assertAlmostEqual(T.hard(2.5) ** 2, T.hard(2) * T.hard(3), delta=T.hard(3) ** 2 * 1e-6)


class Book(unittest.TestCase):
    def test_half_life(self):
        b = 1000.0
        for _ in range(19):
            b = T.rot(b, 10)
        self.assertAlmostEqual(b, 500, delta=15)

    def test_medieval_manuscripts(self):
        """六百五十年剩一成：這個拿來校準；書名還在的比例沒有拿來校準"""
        self.assertAlmostEqual(H.copies(650), .09, delta=.03)
        self.assertAlmostEqual(H.works(40614 / 1170, 3648 / 40614), .68, delta=.12)

    def test_shelf_only_fills_up(self):
        self.assertEqual(T.shelf(20, 5, 50), 20)
        self.assertLess(T.shelf(0, 10, 50), 10)

    def test_a_secret_craft_is_hard_to_write_or_read(self):
        self.assertEqual(list(T.WROTE), sorted(T.WROTE, reverse=True))
        self.assertEqual(list(T.READ), sorted(T.READ, reverse=True))
        self.assertLess(T.READ[3] * 50, T.READ[0])


class Judge(unittest.TestCase):
    def test_table(self):
        for a, w in {(3, 0, 0, 0, 0): 'know', (0, 9, 9, 1, 1): 'run', (0, 2, 5, 1, 0): 'book', (0, 2, 0, 1, 0): 'near', (0, 2, 0, 0, 0): 'lost', (0, 0, 9, 0, 0): 'lost'}.items():
            self.assertEqual(T.judge(*a), w, a)

    def test_islands(self):
        """十個太平洋的島：人越多、越常和別島來往，工具越多。只看趨勢"""
        s = [sum(H.isle(p, seed=k, visit=60 if c else 0) for k in range(6)) for _, p, c, _ in H.ISLE]
        self.assertGreater(H.rank(s, [v[3] for v in H.ISLE]), .6)


if __name__ == '__main__':
    unittest.main()
