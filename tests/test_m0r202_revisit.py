from dataclasses import replace
import tempfile
import unittest
from unittest.mock import patch

from src.m0 import Rejected
from tools.experiment_m0r202_revisit import entries, fixture, revisits, verify, controls


class Revisit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data, self.mem, self.sources, self.plan = fixture(tmp.name)
        self.batch = entries(self.data, self.mem, self.sources, self.plan)

    def test_equal_fresh_objects_and_independent_oracle(self):
        report = revisits(self.plan.pin, self.batch, batched=True)
        self.assertEqual(report, revisits(self.plan.pin, self.batch))
        counts = verify(self.data, self.mem, self.batch, report)
        self.assertGreater(counts['unknown'], 0)
        self.assertGreater(counts['changed'], 0)
        self.assertEqual(report['frames'][2]['previous_index'], 0)

    def test_batch_rejections(self):
        self.assertEqual(controls(self.plan,self.mem,self.batch), 20)

    def test_changed_last_source_rejected_before_projection(self):
        l, s, q = self.batch[-1]
        k = next(iter(s))
        d, c = s[k]
        changed = {**s, k:(d,replace(c,payload=c.payload+' '))}
        with patch('src.regional_revisit_candidate.history') as call:
            with self.assertRaises(Rejected):
                revisits(l.pin, (*self.batch[:-1], (l,changed,q)), batched=True)
            call.assert_not_called()

    def test_budget_and_input_detachment(self):
        row = self.batch[0]
        result = revisits(self.plan.pin, (row,)*64, batched=True)
        row[2][2][0] = -123
        self.assertEqual(result['frames'][-1]['viewport_nm'][0], 0)
        self.assertEqual(result['frames'][-1]['previous_index'], 62)
        with self.assertRaises(Rejected):
            revisits(self.plan.pin, (row,)*65)
