import unittest
from tools.experiment_m0r208_integrated import run, science

class Integrated(unittest.TestCase):
    def test_equal_outputs(self):
        rows=science(); self.assertEqual([x['commits'] for x in rows],[8,16])
    def test_invalid(self):
        for n,arm in [(1,'wire'),(4,'bad')]:
            with self.assertRaises(ValueError): run(n,arm)
