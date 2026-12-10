import unittest
from math import hypot
from src.swe_film_candidate import advance,regime
from tools.experiment_m0r60_film import experiment


class Film(unittest.TestCase):
    def test_modes(self):
        args=((0.,0.),1e-6,1.)
        self.assertEqual(regime((.0005,0.,0.),*args,smooth=True,front=False),'near_rest')
        self.assertEqual(regime((.0005,0.,0.),(.0001,.0002),1e-6,1.,smooth=True,front=False),'laminar')
        for u,kw in (((.0005,0.,0.),dict(smooth=True)),((.0005,0.,0.),dict(front=False)),((.0005,.00005,0.),dict(smooth=True,front=False))):
            self.assertEqual(regime(u,*args,**kw),'swe')
        self.assertEqual(regime((0.,0.,0.),*args),'dry')
    def test_decay_and_reversal(self):
        h=.0005; nu=1e-6; state=(h,-1e-7,0.)
        u,r=advance(state,(.0001,0.),nu,1.,1.,smooth=True,front=False)
        self.assertGreater(u[1],0.); self.assertEqual(u[0],h)
        self.assertGreater(r['loss'],0.); self.assertLess(abs(r['energy_residual']),1e-12)
        u,r=advance((h,1e-9,0.),(0.,0.),nu,1.,.1,smooth=True,front=False)
        self.assertGreater(u[1],0.); self.assertLess(u[1],1e-9); self.assertEqual(r['work'],0.)
    def test_semigroup_rotation(self):
        u=(.001,1e-7,-1e-7); s=(.0001,.0002); kw=dict(smooth=True,front=False)
        f=lambda u,s,t:advance(u,s,1e-6,1.,t,**kw)
        a,r=f(u,s,.4); b,p=f(u,s,.2); c,q=f(b,s,.2)
        self.assertLessEqual(max(abs(x-y) for x,y in zip(a,c)),1e-12)
        for k in ('loss','work'): self.assertAlmostEqual(r[k],p[k]+q[k],places=15)
        rotate=lambda u:(u[0],-u[2],u[1])
        d,_=f(rotate(u),(-s[1],s[0]),.4)
        self.assertEqual(rotate(a),d)
    def test_guards(self):
        for u in ((0.,1.,0.),(-1.,0.,0.),(.001,float('nan'),0.)):
            with self.assertRaises(ValueError): regime(u,(0.,0.),1e-6,1.)
        with self.assertRaises(ValueError): advance((.001,0.,0.),(0.,0.),1e-6,1.,1.)
        self.assertEqual(advance((0.,0.,0.),(0.,0.),1e-6,1.,1.)[0],(0.,0.,0.))
    def test_screen(self):
        j=experiment(); self.assertEqual(j['screen'],'PASS_BOUNDED')
        self.assertEqual(j['search']['accepted']+j['search']['failed'],200)
        self.assertLessEqual(j['search']['max_c'],.5)
        self.assertLessEqual(j['search']['max_residual'],1e-10)
