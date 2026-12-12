import unittest
from fractions import Fraction as F
from tools.experiment_m0r189_heterogeneous_heat import reference,one,science
from src.interior_heat_candidate import evolve

class Heterogeneous(unittest.TestCase):
    def test_known_interface(self):
        # r=1,2,4; k=1,2 -> R*=1/2+1/8=5/8; delta=160
        for mode in (False,True):
            q,t=reference([1,2,4],[1,2],[400,300],[1,2,4],prefix=mode)
            self.assertEqual(q,160);self.assertEqual(t,[400,320,300])
    def test_reversal(self):
        r,k=[20,30,70],[1,1000];x=[20,25,30,50,70]
        q,t=reference(r,k,[400,200],x);a,b=reference(r,k,[200,400],x,prefix=True)
        self.assertEqual(q,-a);self.assertEqual([i+j for i,j in zip(t,b)],[600]*5)
    def test_invalid(self):
        for r,k,t,x in (([0,2],[1],[300,400],[1]),([1,1],[1],[300,400],[1]),([1,2],[0],[300,400],[1]),([1,2],[True],[300,400],[1]),([1,2],[1],[300,-1],[1]),([1,2],[1],[300,400],[3]),([1,2],[1,2],[300,400],[1])):
            for mode in (False,True):
                with self.assertRaises(ValueError):reference(r,k,t,x,prefix=mode)
        with self.assertRaises(ValueError):evolve([100,101,102],[1,1000],[1000,1000],[300,300],[0,0],[400,200],1e9,1)
    def test_isothermal(self):
        v=one([20,40,60],[1,1000],[300,300],8)
        self.assertEqual(v['heat_rate_w'],0);self.assertEqual(v['flux_error'],0);self.assertEqual(v['drift'],0)
    def test_science(self):
        self.assertEqual(len(science()['cases']),136)
