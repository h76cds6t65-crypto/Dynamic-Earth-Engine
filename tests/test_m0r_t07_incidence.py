import unittest,random
from src.mixed_exchange_candidate import geometry,rates,advance
from src.mixed_incidence_candidate import compile_incidence,advance_indexed
from src.mixed_ledger_candidate import line
from tools.experiment_m0r101_incidence import workload
class IncidenceTests(unittest.TestCase):
    def test_order(self):
        m=geometry(3,4,501,{(0,0),(1,2)});c=compile_incidence(m)
        for i,row in enumerate(c.rows):self.assertEqual(row,tuple((k,-1 if a==i else 1) for k,(a,b,_,_) in enumerate(m.faces) if a==i or b==i))
    def test_seeded_wet_dry(self):
        rng=random.Random(101)
        for _ in range(40):
            m=geometry(3,4,500,{(r,c) for r in range(3) for c in range(4) if rng.randrange(2)})
            u=tuple((h,h*rng.uniform(-.2,.2),h*rng.uniform(-.2,.2)) for h in (rng.choice((0.,1e-8,.1,.2)) for k in m.keys));idx=compile_incidence(m)
            rate,flux=rates(m,u,9.81);dt=min(.001,.2/rate) if rate else .001
            self.assertEqual(line(advance(m,u,dt,rate,flux)),line(advance_indexed(idx,u,dt,rate,flux)))
    def test_invalid(self):
        m=geometry(2,2,500,set());u=((.1,0.,0.),)*4;idx=compile_incidence(m);r,f=rates(m,u,9.81)
        for dt in (-1.,1.,float('nan')):
            with self.assertRaises(ValueError):advance_indexed(idx,u,dt,r,f)
        with self.assertRaises(ValueError):advance_indexed(idx,u,.001,r,f[::-1])
        with self.assertRaises(ValueError):advance_indexed(idx,u,.001,r,f[:-1])
    def test_water_and_exact(self):
        for exact in (False,True):
            a,_,ad=workload(8,'checker',exact,False);b,_,bd=workload(8,'checker',exact,True)
            self.assertEqual(a,b);self.assertEqual(ad,bd)
