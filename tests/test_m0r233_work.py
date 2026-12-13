import unittest
from fractions import Fraction as F
from src.column_work_candidate import exchange,batch
from tools.experiment_m0r233_work import fixtures,science,endpoint

class ColumnWork(unittest.TestCase):
    def test_oracle(self):
        r=science();self.assertEqual(r['exact_total_checks'],504);self.assertEqual(r['invalid_rejected'],4)
    def test_lifting(self):
        g=((1,0,2500),(1,0,2500));s=((2500,1000),(0,0))
        end,rows,total=exchange(g,s,(2500,0))
        self.assertEqual(rows[0][1],-9810);self.assertEqual(rows[1][1],0)
        self.assertEqual(total,-9810)
    def test_cross_path(self):
        g,s,t=fixtures()[0];a,_,ea=exchange(g,s,(t[0],0));b,_,eb=exchange(g,s,(0,t[1]));end,_,e=exchange(g,s,t)
        self.assertEqual(e,ea+exchange(g,a,(0,t[1]))[2]);self.assertEqual(e,eb+exchange(g,b,(t[0],0))[2])
        self.assertNotEqual(ea,exchange(g,b,(t[0],0))[2])
    def test_cache(self):
        cases=fixtures();self.assertEqual(batch(cases),batch(cases,cached=True))
        g,s,t=cases[0];bad=((True,0,2500),g[1]);
        with self.assertRaises(ValueError):batch((cases[0],(bad,s,t)),cached=True)
    def test_reject(self):
        g,s,t=fixtures()[0]
        for args in ((g,s,(1001,0)),(g,s,(0,-1)),(g,s,(True,0)),(g,((-1,0),(0,0)),(0,0))):
            with self.assertRaises(ValueError):exchange(*args)
