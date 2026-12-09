import unittest
from src.flux_refinement_reference import flux_step,entrainment_exact,entrainment_discrete
from tools.experiment_m0r24 import run

class FluxRefinement(unittest.TestCase):
    def test_constant_head(self):
        w=(1000*10**12,)*6
        self.assertEqual(flux_step(w,1,250000000),(w,0))
    def test_invalid_domain(self):
        w=(1000*10**12,)*6
        for f,dt,v in [(True,1,w),(1,250000001,w),(1,1,w[:-1]),(1,1,(0,)+w[1:]),(1,1,w[:-1]+(2001*10**12,))]:
            with self.assertRaises(ValueError):flux_step(v,f,dt)
    def test_spatial(self):
        rows=[run(f) for f in (1,2,4,8)]
        self.assertTrue(all(r['residual_ng']==0 for r in rows))
        self.assertTrue(all(a['rmse_mm']>b['rmse_mm'] and a['relative_error']>b['relative_error'] for a,b in zip(rows,rows[1:])))
        self.assertLessEqual(rows[-1]['relative_error'],.1)
    def test_temporal(self):
        r=[run(4,d) for d in (4,8,16,32)];diff=[abs(x['export_kg_per_m']-r[-1]['export_kg_per_m']) for x in r[:-1]]
        self.assertTrue(diff[0]>diff[1]>diff[2]>0)
    def test_cached_exact(self):
        self.assertEqual(run(4),run(4,cached=False))
    def test_entrainment(self):
        s,e,d=entrainment_exact(1);self.assertAlmostEqual(s+e+d,10,places=12)
        rows=[entrainment_discrete(i) for i in (4,8,16,32)]
        for r in rows:
            self.assertEqual(r['residual_ng'],0);self.assertEqual(r['eroded_kg'],10)
        for k,v in [('suspension_kg',s),('export_kg',e)]:
            errs=[abs(r[k]-v) for r in rows];self.assertTrue(all(a>b for a,b in zip(errs,errs[1:])));self.assertLessEqual(errs[-1]/v,.05)
    def test_entrainment_domain(self):
        for t in (0,2,float('nan'),True):
            with self.assertRaises(ValueError):entrainment_exact(t)
        with self.assertRaises(ValueError):entrainment_discrete(3)
