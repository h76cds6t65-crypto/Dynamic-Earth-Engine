import unittest
from src.boundary_split_reference import boundary_step,sediment_split,NG
from src.flux_refinement_reference import flux_step,entrainment_exact,entrainment_discrete
from tools.experiment_m0r25 import run

class BoundarySplit(unittest.TestCase):
    def test_constant_head(self):
        w=(1000*NG,)*6
        self.assertEqual(boundary_step(w,1,250000000),(w,0))
    def test_linear_compatibility(self):
        for f in (1,2,4,8):
            m=(1000//f)**2*10**6; w=(1000*m,)+(2000*m,)*(5*f); dt=m//4000
            self.assertEqual(boundary_step(w,f,dt,quadratic=False),flux_step(w,f,dt))
    def test_boundary_domain(self):
        w=(1000*NG,)*6
        for f,dt,a in [(True,1,w),(1,0,w),(1,250000001,w),(1,1,w[:-1]),(1,1,(0,)+w[1:])]:
            with self.assertRaises(ValueError):boundary_step(a,f,dt)
    def test_spatial_diagnostic(self):
        rows=[run(f) for f in (1,2,4,8)]; old=[run(f,quadratic=False) for f in (1,2,4,8)]
        for r,o in zip(rows,old):
            self.assertEqual(r['residual_ng'],0);self.assertLess(r['relative_error'],o['relative_error']);self.assertLess(r['rmse_mm'],o['rmse_mm'])
        self.assertTrue(all(a['rmse_mm']>b['rmse_mm'] for a,b in zip(rows,rows[1:])))
        # Preserve observed screen failure rather than treating a failing screen as a unit failure.
        self.assertGreater(rows[2]['relative_error'],rows[1]['relative_error'])
        self.assertLessEqual(rows[-1]['relative_error'],.1)
    def test_temporal_diagnostic(self):
        rows=[run(4,d) for d in (4,8,16,32)];diff=[abs(r['export_kg_per_m']-rows[-1]['export_kg_per_m']) for r in rows[:-1]]
        self.assertTrue(diff[0]>diff[1]>diff[2]>0)
    def test_sediment(self):
        s,e,_=entrainment_exact(1);rows=[sediment_split(d) for d in (4,8,16,32)]
        for d,r in zip((4,8,16,32),rows):
            self.assertEqual(r['residual_ng'],0); self.assertEqual(r['eroded_kg'],10)
            old=entrainment_discrete(d)
            self.assertLess(abs(r['export_kg']-e),abs(old['export_kg']-e))
        for key,exact in [('suspension_kg',s),('export_kg',e)]:
            errors=[abs(r[key]-exact) for r in rows]; self.assertTrue(all(a>b for a,b in zip(errors,errors[1:])));self.assertLessEqual(errors[-1]/exact,.05)
    def test_sediment_cache_and_domain(self):
        for d in (4,8,16,32):self.assertEqual(sediment_split(d),sediment_split(d,cached=False))
        for d,b in [(True,1000*NG),(3,1000*NG),(4,10*NG-1)]:
            with self.assertRaises(ValueError):sediment_split(d,bed_ng=b)
