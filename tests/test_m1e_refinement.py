import unittest, random
from fractions import Fraction as F
from src import coastal_refinement as c, coastal_reference as old, spatial as s, rate_sediment as r, shore_geometry as sh
from src.m0 import Rejected
from tools.experiment_coastal_refinement import abrupt,ramp_experiment
from tools.experiment_coastal import abrupt as previous

class FineCoast(unittest.TestCase):
    def test_geometry_legacy_exact(self):
        for side in (250,500,1000):self.assertEqual(c.geometry(5,6,side),s.geometry(5,6,side))
    def test_fine_grid_extent(self):
        g=c.geometry(40,40,125);self.assertEqual((len(g[0]),len(g[2]),g[-2],g[-1]),(1600,3120,15625000000,15625000))
    def test_legacy_flux_and_transport(self):
        rng=random.Random(20261209)
        for side in (250,500,1000):
            g=s.geometry(3,3,side);dt=g[-1]//4
            for _ in range(25):
                e={k:rng.randrange(-3,3) for k in g[0]};w={k:rng.randrange(10)*g[-2] for k in g[0]};sea=set(rng.sample(list(g[0]),3));bed=dict.fromkeys(w,100*g[-2]);u=dict.fromkeys(w,0)
                a=c.relax(e,w,sea,dt,3,3,side);self.assertEqual(a,old.relax(e,w,sea,dt,3,3,side))
                self.assertEqual(c.transport(bed,u,w,a[0],a[3],sea,side_mm=side,dt_ns=dt,faces=g[2]),r.transport(bed,u,w,a[0],a[3],sea,side_mm=side,dt_ns=dt,faces=g[2]))
    def test_original_three_resolution_diagnostic(self):
        for f in (1,2,4):
            a,b=abrupt(f),previous(f,True)
            for k in ('water_out_kg','sediment_out_kg','gross_erosion_kg','water_residual_ng','solid_residual_ng'):self.assertEqual(a[k],b[k])
    def test_fine_cache_exact_random_and_balance(self):
        rng=random.Random(221);g=c.geometry(4,4,125);dt=g[-1]//4
        for _ in range(100):
            e={k:rng.randrange(-5,5) for k in g[0]};w={k:rng.randrange(10)*g[-2] for k in g[0]};sea=set(rng.sample(list(g[0]),3));a=c.relax(e,w,sea,dt,4,4,125);b=c.relax(e,w,sea,dt,4,4,125,cached=False);self.assertEqual(a,b);self.assertEqual(sum(a[0].values()),sum(w.values())+a[1]-a[2]);self.assertTrue(all(v>=0 for v in a[0].values()));bed=dict.fromkeys(w,500*g[-2]);u=dict.fromkeys(w,0);p,q,rec=c.transport(bed,u,w,a[0],a[3],sea,side_mm=125,dt_ns=dt,faces=g[2]);self.assertEqual(sum(bed.values()),sum(p.values())+sum(q.values())+rec['sediment_out_ng'])
    def test_fine_coupled_cache_equivalence(self):
        a,b=abrupt(8,steps=8),abrupt(8,steps=8,cached=False)
        for k in ('state_hash','receipt_hash','water_residual_ng','solid_residual_ng'):self.assertEqual(a[k],b[k])
        self.assertEqual(a['water_residual_ng'],0);self.assertEqual(a['solid_residual_ng'],0)
    def test_invalid_extent_and_timestep(self):
        for args in ((65,1,125),(2,2,62),(True,1,125)):
            with self.assertRaises(Rejected):c.geometry(*args)
        g=c.geometry(1,2,125);w=dict.fromkeys(g[0],0)
        with self.assertRaises(Rejected):c.relax(w,w,(),g[-1]+1,1,2,125)
    def test_fine_sill_and_dry(self):
        g=c.geometry(1,2,125);a,b=g[0];e={a:0,b:1};w={a:g[-2],b:0};self.assertEqual(c.relax(e,w,{b},g[-1],1,2,125)[0],w)
        z=c.relax(e,dict.fromkeys(w,0),(),g[-1],1,2,125);self.assertEqual(z[:3],(dict.fromkeys(w,0),0,0))
    def test_invalid_flux_receipt(self):
        g=c.geometry(1,2,125);a,b=g[0];w=dict.fromkeys(g[0],100);u=dict.fromkeys(w,0);m=dict(source=a,destination=b,amount_ng=10,mode='internal')
        with self.assertRaises(Rejected):c.transport(w,u,w,w,[m],(),side_mm=125,dt_ns=g[-1],faces=g[2])

class Ramp(unittest.TestCase):
    def test_partial_wet_cell(self):
        self.assertEqual(sh.ramp(F(3,4)),((F(3,4),F(9,32)),(0,0),(0,0),(0,0)))
    def test_dry_and_full(self):
        self.assertEqual(sh.analytical(-1),(0,0));self.assertEqual(sh.ramp(0),((0,0),)*4);self.assertEqual(sh.analytical(4),(4,8));self.assertEqual(sh.analytical(5),(4,12))
    def test_general_exact_grid_invariance(self):
        for h in (F(-1),F(0),F(7,13),F(3,2),F(7),F(20)):
            for cells in (1,3,11,32):
                geom=dict(length=F(7,3),width=F(4,5),slope=F(3,2));rows=sh.ramp(h,cells=cells,**geom);self.assertEqual(tuple(map(sum,zip(*rows))),sh.analytical(h,**geom))
    def test_tide_cycle_sources_sinks(self):
        runs=ramp_experiment();reference=[(r['wet_area'],r['volume'],r['sea_in'],r['sea_out']) for r in runs[0]['tide']]
        for x in runs:
            self.assertEqual([(r['wet_area'],r['volume'],r['sea_in'],r['sea_out']) for r in x['tide']],reference);self.assertTrue(all(r['residual']==0 for r in x['tide']))
        self.assertEqual(reference[-1],(0,0,F(39,4),F(39,4)))
    def test_non_aligned_centre_bias(self):
        self.assertTrue(all(x['probe_centre_volume_error']>0 for x in ramp_experiment()))
    def test_invalid_geometry_and_float(self):
        for kw in (dict(length=0),dict(slope=0),dict(width=-1),dict(cells=0),dict(cells=True)):
            with self.assertRaises(Rejected):sh.ramp(1,**kw)
        with self.assertRaises(Rejected):sh.ramp(0.5)
