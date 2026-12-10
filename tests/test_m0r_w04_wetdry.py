import unittest
from math import fsum
from src.swe_2d_candidate import run
from src.swe_wetdry_limits import drain, pressure_pair, diagnostics
from tools.experiment_m0r56_wetdry import experiment


class WetDryAdaptive(unittest.TestCase):
    def test_screen(self):
        a=experiment(); self.assertEqual(a['screen'],'PASS_BOUNDED')
        self.assertEqual(a,experiment())
    def test_wet_reuse(self):
        z=tuple(.02*((i*7)%9) for i in range(25))
        u=tuple((1.-v,.2+.01*i,.1-.005*i) for i,v in enumerate(z))
        a=[]; args=(5,5,z,u,1.,1.,.2)
        self.assertEqual(run(*args,scheme='adaptive_rk2',audit=a),run(*args,scheme='terrain_rk2'))
        self.assertTrue(all(x[0]==x[1]==0 for x in a))
    def test_draining_shared_pressure(self):
        u=((.1,0.,0.),)+((0.,0.,0.),)*3
        east=(1,0,3,2); north=(2,3,0,1)
        # Opposite signs on the two periodic faces of each direction: all four outward from cell 0.
        fx=(((1.,5.,2.),(1.,7.,2.)),((-1.,5.,-2.),(-1.,7.,-2.)),((0.,3.,.4),(0.,3.,.4)),((0.,0.,0.),(0.,0.,0.)))
        fy=(((1.,2.,5.),(1.,2.,7.)),((0.,0.,0.),(0.,0.,0.)),((-1.,-2.,5.),(-1.,-2.,7.)),((0.,0.,0.),(0.,0.,0.)))
        ps=(((2.,4.),(2.,4.),(3.,3.),(0.,0.)),((2.,4.),(0.,0.),(2.,4.),(0.,0.)))
        out,count=drain(u,(fx,fy),(east,north),(.5,.25),ps)
        self.assertEqual(count,4)
        self.assertAlmostEqual(.5*(out[0][0][0][0]-out[0][1][0][0])+.25*(out[1][0][0][0]-out[1][2][0][0]),.099,places=14)
        for axis,block in enumerate(out):
            for i,(a,b) in enumerate(block):
                self.assertEqual(a[0],b[0]); self.assertEqual(a[2-axis],b[2-axis])
                self.assertAlmostEqual(b[axis+1]-a[axis+1],ps[axis][i][1]-ps[axis][i][0],places=14)
        self.assertEqual(out[0][2],fx[2])
        # Direct volume update in depth units: no creation or loss.
        depths=[v[0] for v in u]
        for block,plus,r in zip(out,(east,north),(.5,.25)):
            for i,(a,b) in enumerate(block): depths[i]-=r*a[0]; depths[plus[i]]+=r*a[0]
        self.assertAlmostEqual(depths[0],.001,places=14)
        self.assertGreaterEqual(min(depths),0.)
        self.assertAlmostEqual(fsum(depths),.1,places=14)
    def test_pressure_at_dry_barrier(self):
        self.assertEqual(pressure_pair((.25,0.,0.),(0.,0.,0.),0.,.5,9.81),(.5*9.81*.25**2,0.))
    def test_guards(self):
        with self.assertRaises(ValueError): run(2,2,(0.,)*4,((0.,0.,.1),)*4,1.,1.,.1,scheme='adaptive_rk2')
        with self.assertRaises(ArithmeticError): diagnostics(((1e-300,1e100,0.),))
        self.assertEqual(diagnostics(((0.,0.,0.),)),(0.,0.))
