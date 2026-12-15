"""Regression for imported R02 coupled physical paths."""
import unittest
from tools.experiment_r02_nonflat_feedback import science as nonflat
from tools.experiment_r02_wetdry_closed import science as wetdry


class M1IntegrationR02(unittest.TestCase):
    def test_nonflat_feedback(self):
        r = nonflat()
        self.assertEqual(len(r['cases']), 8)
        self.assertEqual(r['feedback_windows'], 16)
        self.assertEqual(r['exact_global_checks'], 64)
        self.assertEqual(r['exact_local_hydro_component_checks'], 2112)
        self.assertTrue(all(c['same_state_changed_windows'] == 1 for c in r['cases']))

    def test_closed_wetdry(self):
        r = wetdry()
        self.assertEqual(len(r['cases']), 6)
        self.assertEqual(r['windows'], 12)
        self.assertEqual(r['global_checks'], 48)
        self.assertEqual(r['local_hydro_checks'], 1584)
        self.assertTrue(all(c['error'] is None for c in r['cases']))
        self.assertEqual(sum(c['dry_deposits'] for c in r['cases']), 33)
