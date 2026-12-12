import unittest
from fractions import Fraction as F
from src.event_deficit_candidate import describe, audit_column
from src.m0 import Rejected
from tools.experiment_m0r179_deficit import science,reference,fixtures

class Deficit(unittest.TestCase):
    def test_growth(self):
        r=describe(100,100000000,400000,1999993000)
        self.assertEqual(F(r['deficit_ppm_num'],r['deficit_ppm_den']),F(2000007,10))
        self.assertEqual(r['available_ng'],2000007000)
        self.assertIsNone(r['legacy_interval'])
    def test_reference(self):
        for x in fixtures():reference(x)
    def test_saturation_fraction(self):
        q=describe(1,1,1,0)
        self.assertEqual((q['available_ng'],q['fractional_pore_ng_num']),(0,1))
        self.assertEqual(describe(100,100000000,400000,4000000000)['deficit_ppm_num'],0)
    def test_existing_event(self):
        col=dict(config=[100,100000000,400000],event=[2000000000,200,200000],cumulative=200)
        self.assertEqual(audit_column(col,2000000200)['existing_event'],col['event'])
        self.assertIsNone(audit_column(col,2000000200)['hypothesis'])
        with self.assertRaises(Rejected):audit_column(col,2000000199)
    def test_actual_history(self):
        q=science();self.assertEqual((q['history_cases'],q['terminal_rejections'],q['native_event_rejections'],q['native_np_rejections']),(6,6,3,3))
        self.assertEqual(q['invalid_rejections'],8)
