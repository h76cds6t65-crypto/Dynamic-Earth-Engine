import unittest
from src.m0 import Rejected
from m1_coast_budget import allocate, correct, isolated, c, ORIGINAL


def row(q, j):
    return dict(kind='T', i=0, j=j, axis=0, k=0, paid=q/c.KG, v=q/c.KG)


class Donor(unittest.TestCase):
    def test_minimum_change(self):
        # Rounded 0.6+0.7+0.69 = 3 against 2 ng. The least costly decrement is 0.6.
        raw = dict(rows=[row(.6,1), row(.7,2), row(.69,3)])
        x, changes = correct(dict(cells=[dict(id='test', susp_ng=2)]), raw)
        self.assertEqual([round(v['paid']*c.KG) for v in x['rows']], [0,1,1])
        self.assertEqual(changes[0]['excess_ng'], 1)
        self.assertEqual(raw['rows'][0]['paid'], .6/c.KG)
        self.assertIs(c.project, ORIGINAL)
        with isolated():
            self.assertIsNot(c.project, ORIGINAL)
        self.assertIs(c.project, ORIGINAL)

    def test_true_overdraw_and_bad_payment(self):
        for payments in ([.6, .7, .71], [-.5, 1], [float('nan')], [3]):
            with self.assertRaises(Rejected):
                allocate([2], [(i, row(q, i+1)) for i,q in enumerate(payments)])

    def test_duplicate_or_no_excess(self):
        for rows in ([row(1,1), row(1,1)], [row(.3,1)]):
            with self.assertRaises(Rejected):
                correct(dict(cells=[dict(id='test', susp_ng=1)]), dict(rows=rows))
