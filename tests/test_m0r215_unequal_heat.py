import unittest
from tools.experiment_m0r215_unequal_heat import mode,independent,reference,case

class UnequalHeat(unittest.TestCase):
    def test_unequal_interface_and_energy(self):
        for k,c in [([1,4],[1000,2000]),([4,1],[2000,1000]),([1,10],[1000,2000]),([2,1],[1000,4000])]:
            p=mode(k,c); q=independent(k,c,p)
            self.assertNotEqual(p[0],p[1]); self.assertLess(q['energy_balance'],1e-10); self.assertNotEqual(q['interface_rate'],0)
    def test_equal_diffusivity_reject(self):
        with self.assertRaises(ValueError):mode([1,2],[1000,2000])
    def test_reference_optimization(self):
        p=mode([1,4],[1000,2000]); r=[100,125,150,175,200];t=[0,1,10]
        self.assertEqual(reference(r,p,t),reference(r,p,t,fast=True));self.assertTrue(all(x[0]==x[-1]==300 for x in reference(r,p,t)))
    def test_pass_and_preserved_failure(self):
        for k,c,want in [([1,4],[1000,2000],True),([4,1],[2000,1000],False)]:
            v=case(k,c,1);self.assertTrue(v['temperature_pass']);self.assertTrue(v['ledger_pass']);self.assertEqual(v['flux_pass'],want)
