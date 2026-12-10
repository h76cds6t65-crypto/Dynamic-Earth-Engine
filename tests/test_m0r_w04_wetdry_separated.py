import unittest
from math import fsum
from tools.experiment_m0r80_wetdry import fixture,metrics,trial,valid
from tools.experiment_m0r59_shore import PERIOD

class WetDrySeparated(unittest.TestCase):
    def test_independent_reference_mass(self):
        for kind,length,total,t in [('ritter',10.,.25,1.),('thacker',4.,2/15,PERIOD/4)]:
            for n in (32,64,128):
                for time in (0.,t/2,t):
                    z,u=fixture(kind,n,time)
                    self.assertEqual(len(z),2*n)
                    self.assertAlmostEqual(fsum(x[0] for x in u)*length/n*.5,total,places=12)
                    self.assertGreaterEqual(min(x[0] for x in u),0.)
    def test_discrete_front_not_mass(self):
        a=((.1,0.,0.),(0.,0.,0.));b=tuple(reversed(a))
        m=metrics(a,b,.1,1.,.5,.1)
        self.assertEqual(m['front_m'],.25)
        self.assertEqual(m['depth_l1'],2.)
        self.assertEqual(m['tails'],1)
    def test_accepted_fixed_step(self):
        for kind,count in [('ritter',32),('thacker',64)]:
            a=trial(kind,32,count)
            self.assertTrue(valid(a))
            self.assertEqual(len(a['log']),count)
            self.assertTrue(all(x[1]==a['dt'] for x in a['log']))
            self.assertTrue(any(x['newly_wet'] for x in a['rows']))
    def test_fixed_step_rejection_not_silent(self):
        a=trial('ritter',128,2)
        self.assertFalse(valid(a))
        self.assertEqual(a['error'],'fixed dt rejected')
        self.assertTrue(any(x[0]=='reject' for x in a['log']))
    def test_no_claim_for_invalid_run(self):
        self.assertFalse(valid({'error':'synthetic guard'}))
        with self.assertRaises(ValueError):trial('ritter',32,3)
