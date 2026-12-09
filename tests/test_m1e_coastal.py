import unittest,random
from src import coastal_reference as c,spatial as s
from src.m0 import Rejected
from tools.experiment_coastal import sine,linear,passive,abrupt

class Coastal(unittest.TestCase):
    def test_smooth_boundary_reference(self):
        a=[sine(f) for f in (1,2,4)]
        self.assertTrue(all(x['residual_ng']==0 for x in a))
        for key in ('rmse_mm','export_error_kg'):
            self.assertGreater(a[0][key],a[1][key]);self.assertGreater(a[1][key],a[2][key])
        self.assertLess(a[-1]['rmse_mm'],sine(4,candidate=False)['rmse_mm'])
    def test_time_error_at_fixed_space(self):
        a=[sine(2,divisor=d)['semidiscrete_rmse_mm'] for d in (4,8,16)]
        self.assertGreater(a[0],a[1]);self.assertGreater(a[1],a[2])
    def test_steady_linear_reference(self):
        for f in (1,2,4):
            a=linear(f);self.assertTrue(a['state_equal']);self.assertEqual(a['water_in_ng'],a['expected_ng']);self.assertEqual(a['water_out_ng'],a['expected_ng']);self.assertEqual(a['residual_ng'],0)
    def test_passive_reference(self):
        a=[passive(f) for f in (1,2,4)]
        self.assertTrue(all(x['residual_ng']==x['water_residual_ng']==0 for x in a))
        self.assertGreater(a[0]['l1_kg'],a[1]['l1_kg']);self.assertGreater(a[1]['l1_kg'],a[2]['l1_kg'])
    def test_face_weight_and_reservoir(self):
        g=s.geometry(1,2,1000);a,b=g[0];e={a:0,b:0};w={a:800,b:0}
        for sea,mode in (({a},'sea-in'),({b},'sea-out')):
            z,i,o,m,_=c.relax(e,w,sea,s.NS,1,2,1000);self.assertEqual(m[0]['amount_ng'],200);self.assertEqual(m[0]['mode'],mode);self.assertEqual(z[next(iter(sea))],w[next(iter(sea))]);self.assertEqual(sum(z.values()),sum(w.values())+i-o)
    def test_sill(self):
        g=s.geometry(1,2,1000);a,b=g[0];w={a:g[-2],b:0};e={a:0,b:1};self.assertEqual(c.relax(e,w,{b},s.NS,1,2,1000)[0],w)
    def test_donor_bound_random_and_cache(self):
        rng=random.Random(20261209)
        for _ in range(100):
            g=s.geometry(3,3,500);e={k:rng.randrange(-3,3) for k in g[0]};w={k:rng.randrange(10)*g[-2] for k in g[0]};sea=set(rng.sample(list(g[0]),3));a=c.relax(e,w,sea,g[-1],3,3,500);b=c.relax(e,w,sea,g[-1],3,3,500,cached=False);self.assertEqual(a,b);self.assertEqual(sum(a[0].values()),sum(w.values())+a[1]-a[2]);self.assertTrue(all(v>=0 for v in a[0].values()))
    def test_invalid_geometry_and_step(self):
        g=s.geometry(1,2,1000);w=dict.fromkeys(g[0],0)
        for args in [(w,w,{'wrong'},s.NS,1,2,1000),(w,w,{},s.NS+1,1,2,1000),(w,w,{},s.NS,2,2,1000)]:
            with self.assertRaises(Rejected):c.relax(*args)
    def test_negative_water(self):
        g=s.geometry(1,2,1000);a,b=g[0]
        with self.assertRaises(Rejected):c.relax({a:0,b:0},{a:-1,b:0},{b},s.NS,1,2,1000)
    def test_abrupt_legacy_preserved(self):
        a=abrupt(1,False);self.assertAlmostEqual(a['sediment_out_kg'],18.371141569777,places=8);self.assertEqual(a['solid_residual_ng'],0)

class Tracer(unittest.TestCase):
    def setUp(self):
        self.g=s.geometry(1,3,1000);self.a,self.b,self.c=self.g[0];self.w=dict.fromkeys(self.g[0],100);self.u={self.a:20,self.b:5,self.c:0};self.move=dict(source=self.a,destination=self.b,amount_ng=50,mode='internal');self.after={self.a:50,self.b:150,self.c:100}
    def test_internal_and_order(self):
        moves=[self.move,dict(source=self.b,destination=self.c,amount_ng=10,mode='internal')];after={self.a:50,self.b:140,self.c:110};a=c.tracer(self.w,after,self.u,moves,(),self.g[2]);b=c.tracer(self.w,after,self.u,moves[::-1],(),self.g[2]);self.assertEqual(a,b);self.assertEqual(sum(a[0].values()),25)
    def test_export(self):
        a,b=self.a,self.b;u={a:20,b:0,self.c:0};after={a:50,b:100,self.c:100};z,q=c.tracer(self.w,after,u,[dict(self.move,mode='sea-out')],{b},self.g[2]);self.assertEqual(q['tracer_out_ng'],10);self.assertEqual(sum(z.values()),10)
    def test_clean_inlet(self):
        a,b=self.a,self.b;u={a:0,b:5,self.c:0};z,q=c.tracer(self.w,{a:100,b:150,self.c:100},u,[dict(self.move,mode='sea-in')],{a},self.g[2]);self.assertEqual(z,u);self.assertEqual(q['tracer_out_ng'],0)
    def test_bad_water_receipt(self):
        with self.assertRaisesRegex(Rejected,'receipt'):c.tracer(self.w,self.w,self.u,[self.move],(),self.g[2])
    def test_duplicate(self):
        with self.assertRaisesRegex(Rejected,'duplicate'):c.tracer(self.w,self.after,self.u,[self.move,self.move],(),self.g[2])
    def test_mode(self):
        with self.assertRaisesRegex(Rejected,'mode'):c.tracer(self.w,self.after,self.u,[dict(self.move,mode='sea-out')],(),self.g[2])
    def test_invalid_edge(self):
        with self.assertRaisesRegex(Rejected,'face'):c.tracer(self.w,self.after,self.u,[dict(self.move,destination=self.c)],(),self.g[2])
    def test_dry(self):
        with self.assertRaisesRegex(Rejected,'dry'):c.tracer(dict(self.w,**{self.a:0}),self.after,self.u,[self.move],(),self.g[2])
    def test_negative(self):
        with self.assertRaises(Rejected):c.tracer(self.w,self.after,dict(self.u,**{self.a:-1}),[self.move],(),self.g[2])
    def test_overdraw(self):
        with self.assertRaises(Rejected):c.tracer(self.w,self.after,self.u,[dict(self.move,amount_ng=101)],(),self.g[2])
