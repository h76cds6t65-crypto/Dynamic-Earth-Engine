import unittest
from tools.experiment_m0r264_e015 import science

class E015(unittest.TestCase):
    def test_selection(self):
        s=science();self.assertEqual(s['selection_pairs'],1200);self.assertEqual(s['stable_ids'],200);self.assertEqual(s['rejections'],21)
