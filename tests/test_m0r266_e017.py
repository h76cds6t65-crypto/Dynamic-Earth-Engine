import unittest
from tools.experiment_m0r266_e017 import science

class E017(unittest.TestCase):
    def test_batch(self):
        s=science();self.assertEqual(s['transitions'],240);self.assertEqual(s['rejections'],5)
