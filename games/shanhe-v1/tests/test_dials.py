import copy
import unittest

from src import dials_candidate as D
from src import lore_rules_candidate as L
from src import script_rules_candidate as S
from src import econ_rules_candidate as E


class Check(unittest.TestCase):
    SPEC = {'script.GROW': (1223, 1000, 1600), 'cul.MU': (1300, 0, 3900)}

    def ok(self, s, spec=None):
        return D.check({'format': D.FORMAT, 'set': s}, spec)

    def test_good(self):
        self.assertEqual(self.ok({'script.GROW': 1000}, self.SPEC), ({'script.GROW': 1000}, []))

    def test_bad(self):
        for s in ({'script.GROW': 1.5}, {'script.GROW': True}, {'script.GROW': '1000'}, {'script.GROW': 99999}, {'magic.X': 3}):
            o, bad = self.ok(s, self.SPEC)
            self.assertEqual(o, {})
            self.assertEqual(len(bad), 1)
        self.assertEqual(D.check({'set': {}})[1], ['不是這一種檔案'])
        self.assertEqual(D.check([1])[1], ['不是這一種檔案'])


class Use(unittest.TestCase):
    def setUp(self):
        self.keep = D.CFG

    def tearDown(self):
        D.CFG = self.keep

    def test_nothing_changes_by_default(self):
        D.CFG = {}
        a = copy.deepcopy(S.P)
        self.assertEqual(D.use('script', S).P, a)
        self.assertEqual(D.v('cul.MU'), 1.3)
        self.assertEqual(D.v('cul.LX'), 11)

    def test_values_land_in_the_right_place(self):
        class M:
            P = {'A': 1, 'B': (1, 2, 3), 'C': {'x': 5, 3: 7}}
            WORDS = {'base': ('名', 100, '例')}
        D.CFG = {'verse.A': 9, 'verse.B.1': 8, 'verse.C.x': 6, 'verse.C.3': 4, 'verse.WORDS.base.1': 200, 'other.A': 1}
        D.use('verse', M)
        self.assertEqual(M.P, {'A': 9, 'B': (1, 8, 3), 'C': {'x': 6, 3: 4}})
        self.assertEqual(M.WORDS['base'], ('名', 200, '例'))

    def test_unknown_number_is_an_error(self):
        D.CFG = {'lore.NOPE.x': 1}
        self.assertRaises(Exception, D.use, 'lore', type('M', (), {'P': dict(L.P)}))

    def test_generator_numbers(self):
        D.CFG = {'cul.MU': 2600, 'eco.WEAR.金': 1}
        self.assertEqual(D.v('cul.MU'), 2.6)
        self.assertEqual(D.table('eco.WEAR')['金'], 1)
        self.assertEqual(D.table('eco.WEAR')['銀'], 110)

    def test_engine_part(self):
        D.CFG = {'haz.quake': 0, 'tech.copy': 5, 'node.steam': 20}
        self.assertEqual((D.part('haz'), D.part('tech'), D.part('node')), ({'quake': 0}, {'copy': 5}, {'steam': 20}))

    def test_every_group_has_numbers(self):
        self.assertEqual(len({g[0] for g in D.GROUPS}), len(D.GROUPS))
        self.assertTrue(all(len(x) == 2 and x[1] in (1, 1000) for x in D.GEN.values()))
        self.assertGreater(E.P['BIND'], E.P['LOOSE'])


if __name__ == '__main__':
    unittest.main()
