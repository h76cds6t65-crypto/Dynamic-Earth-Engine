import unittest
from tools.experiment_m0r84_limits import cap_case, entropy_cases, film_cases
from src.swe_film_candidate import regime

class Limits(unittest.TestCase):
    def test_actual_cap_and_retry(self):
        r=cap_case(1e-6,1.)
        self.assertEqual(r['audit'][0][1],4)
        self.assertLessEqual(r['courant'][0],.5)
        self.assertEqual(r['retry'][0][0],'reject')
        self.assertEqual(r['retry'][-1][0],'accept')
        self.assertEqual(sum(a[1] for a in r['accepted_audit']),0)
        self.assertGreater(r['trace']['raw'][2],.99e-6)
        self.assertAlmostEqual(r['trace']['limited'][2],.99e-6,places=17)
    def test_control(self):
        self.assertEqual(cap_case(1e-4,.1)['audit'][0][1],0)
    def test_energy(self):
        for r in entropy_cases():
            self.assertFalse(r['increase_indices'])
            self.assertLessEqual(max(abs(v) for row in r['residuals'] for v in row),1e-12)
    def test_film(self):
        rows=film_cases(); self.assertEqual(len(rows),45)
        self.assertTrue(all(r['loss_pass'] and r['loss']>=0 for r in rows))
        self.assertTrue(all(r['q_error']<=1e-24+1e-9*max(abs(r['initial']),abs(r['reference'])) for r in rows))
    def test_regime_not_extended(self):
        for h in (1e-6,1e-10):
            self.assertEqual(regime((h,0.,0.),(0.,0.),1e-6,1.,smooth=True,front=False),'swe')
