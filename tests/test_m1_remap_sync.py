import unittest
from dataclasses import replace
from fractions import Fraction as F

from src import m1_remap_columns as r
from src import m1_tracer_sync as t
from tools.m1_coast_rebuild import criterion
from tools.experiment_m1_remap_sync import MASKS, basin, tiny, roundtrip


class Criteria(unittest.TestCase):
    def test_threshold(self):
        self.assertTrue(criterion([70, 90, 100])['candidate_pass'])
        self.assertFalse(criterion([80, 90, 100])['candidate_pass'])
        self.assertFalse(criterion([70, 89, 100])['candidate_pass'])
        self.assertFalse(criterion([1, 0, 0])['candidate_pass'])
        for seq in ([True, 2, 3], [1, 2], [-1, 2, 3]):
            with self.assertRaises(ValueError):
                criterion(seq)


class ColumnTests(unittest.TestCase):
    def setUp(self):
        self.p = tiny()
        self.args = (1, 2, 500, self.p, {(0, 0), (0, 1)})
        self.cells, _ = r.refine(*self.args)

    def test_owner_receipts(self):
        self.assertEqual(roundtrip(*self.args)['splits'], 2)

    def test_carrier(self):
        with self.assertRaises(ValueError):
            replace(self.p[0], dissolved=r.Carbon(1))
        for bad in ((-1, F(0)), (0, F(-1, 3)), (1, F(1)), (True, F(0))):
            with self.assertRaises(ValueError):
                r.Carbon(*bad)

    def test_persistence_of_remainders(self):
        self.assertEqual(r.restore(*self.args, reversed(self.cells))[0], self.p)
        self.assertTrue(all(c.dissolved.exact == F(1, 4) for c in self.cells[4:]))
        for c in self.cells:
            self.assertEqual(sum(m.ng for _, _, m in c.layers), c.state.solid.ng)
            self.assertEqual(sum(m.debt for _, _, m in c.layers), c.state.solid.debt)

    def test_reject_edits(self):
        cells = self.cells
        swapped = list(cells)
        swapped[4] = replace(cells[4], dissolved=cells[5].dissolved)
        swapped[5] = replace(cells[5], dissolved=cells[4].dissolved)
        for bad in (cells[1:], cells+(cells[0],), swapped,
                    (replace(cells[0], state=replace(cells[0].state, tick=7)),)+cells[1:],
                    (replace(cells[0], state=replace(cells[0].state, history='alien')),)+cells[1:]):
            with self.assertRaises(ValueError):
                r.restore(*self.args, bad)
        self.assertEqual(r.restore(*self.args, cells)[0], self.p)

    def test_no_mixed_parent(self):
        for edit in (dict(tick=5), dict(history='different')):
            p = (self.p[0], replace(self.p[1], state=replace(self.p[1].state, **edit)))
            with self.assertRaises(ValueError):
                r.refine(1, 2, 500, p, {(0, 0)})


class SyncTests(unittest.TestCase):
    def setUp(self):
        m, initial = basin(MASKS[0], 'pulse')
        self.args = (m, initial, F(1, 1000), 4, 2)
        self.good = t.run(*self.args)

    def test_equal_and_repeat(self):
        self.assertEqual(t.run(*self.args, shared=False), self.good)
        self.assertEqual(t.run(*self.args), self.good)
        self.assertEqual(t.audit(*self.args, self.good)['end_ns'], 4_000_000)

    def test_schedule(self):
        for bad in ((F(1), 4, 2), (F(1, 3), 4, 2), (F(1, 1000), 3, 2),
                    (F(0), 4, 2), (F(1, 1000), 4, True)):
            with self.assertRaises(ValueError):
                t.run(*self.args[:2], *bad)

    def test_face_and_clock(self):
        first, *tail = self.good.intervals
        rec = first.payments
        for invalid in (replace(first, payments=rec[1:]),
                        replace(first, payments=(rec[1],)+rec[1:]),
                        replace(first, payments=tuple(reversed(rec))),
                        replace(first, payments=(rec[0][:3]+(rec[0][3]+1,),)+rec[1:]),
                        replace(first, end_ns=5),
                        replace(first, after=(F(-1),)+first.after[1:])):
            with self.assertRaises(ValueError):
                t.audit(*self.args, replace(self.good, intervals=(invalid, *tail)))
        with self.assertRaises(ValueError):
            t.audit(*self.args, replace(self.good, intervals=tuple(tail)))

    def test_bad_hydro_and_head(self):
        (a, b, rec, pub, cfl), *tail = self.good.log
        for bad in ((a, b, rec[:-1], pub, cfl), (a, b, rec, pub, 0.9),
                    (a, b, rec, tuple(reversed(pub)), cfl)):
            with self.assertRaises(ValueError):
                t.audit(*self.args, replace(self.good, log=(bad, *tail)))
        with self.assertRaises(ValueError):
            t.audit(*self.args, replace(self.good, carbon=tuple(reversed(self.good.carbon))))
