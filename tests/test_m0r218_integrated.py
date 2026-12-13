import unittest
from tools.experiment_m0r218_integrated import run
class LongIntegrated(unittest.TestCase):
    def test_matched_long(self):
        a,_=run(4,8,'standard')
        for mode in ('joined','wire'):self.assertEqual(run(4,8,mode)[0],a)
    def test_invalid(self):
        for args in ((4,0,'standard'),(4,2,'bad'),(1,2,'joined')):
            with self.assertRaises(ValueError):run(*args)
