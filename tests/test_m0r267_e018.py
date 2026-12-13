import unittest
from tools.experiment_m0r267_e018 import science
from tools.check_m0r267_reference import check
class E018(unittest.TestCase):
    def test_subcycle(self):
        s=science();self.assertEqual(s['steps'],720);self.assertEqual(s['rejections'],4);self.assertTrue(all(c['convergence_screen'] for c in s['cases']))
    def test_reference(self):
        self.assertTrue(all(c['passed'] for c in check()))
