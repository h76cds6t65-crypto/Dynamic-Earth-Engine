import unittest
from math import fsum
from tools.experiment_m0r61_convergence import reference,trial,experiment,L,T

class Convergence(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.result=experiment()
    def test_reference(self):
        u=reference(16,0.); v=reference(16,L/(16*.4))
        self.assertAlmostEqual(fsum(s[2] for s in u),0.,places=14)
        self.assertLessEqual(max(abs(v[i][2]-u[(i-1)%16][2]) for i in range(32)),1e-14)
        self.assertTrue(all(s[:2]==(1.,.4) for s in v))
    def test_fixed_step_rejected(self):
        with self.assertRaisesRegex(ArithmeticError,'fixed dt rejected'): trial(16,1)
    def test_time(self):
        r=self.result
        self.assertTrue(r['temporal_pass'])
        self.assertEqual([v['steps'] for v in r['temporal']],[16,32,64])
        self.assertEqual(r['temporal_reference']['steps'],256)
        self.assertTrue(all(v['n']==16 and v['dt']*v['steps']==T for v in r['temporal']))
    def test_space(self):
        r=self.result
        self.assertTrue(r['spatial_pass'])
        self.assertEqual([v['n'] for v in r['spatial']],[16,32,64])
        self.assertTrue(all(v['steps']==128 and v['dt']==T/128 for v in r['spatial']))
        self.assertEqual(r['screen'],'PASS_BOUNDED')
