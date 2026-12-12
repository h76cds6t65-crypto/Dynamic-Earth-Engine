import copy,unittest
from src.interior_heat_candidate import evolve
from tools.experiment_m0r134_heat import fixture,science

class Heat(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()['cases']),12)
    def test_uniform(self):
        r,k,c=fixture(8);v=evolve(r,k,c,[300]*8,[0]*8,[None,None],10,3);self.assertEqual(v['steps'][-1]['temperature_k'],[300]*8);self.assertEqual(v['residual_j'],0)
    def test_source(self):
        v=evolve([100,200],[10],[1000],[300],[2],[None,None],10,2);self.assertAlmostEqual(v['steps'][-1]['temperature_k'][0],300.04)
    def test_invalid(self):
        for args in (([0,100],[10],[1000],[300],[0],[None,None],10,1),([100,200],[10],[1000],[300],[0],[400,300],1e12,1),([100,200],[True],[1000],[300],[0],[None,None],10,1)):
            with self.assertRaises(ValueError):evolve(*args)
    def test_immutable(self):
        r,k,c=fixture(8);a=(r,k,c,[300]*8,[0]*8,[400,None],10,3);b=copy.deepcopy(a);self.assertEqual(evolve(*a,cached=False),evolve(*a,cached=True));self.assertEqual(a,b)
