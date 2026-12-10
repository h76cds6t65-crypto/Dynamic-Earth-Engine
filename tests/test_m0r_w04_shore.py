import unittest
from fractions import Fraction as F
from math import fsum
from src.shore_geometry import analytical
from src.shore_subgrid_candidate import square
from tools.experiment_m0r59_shore import reference,experiment,PERIOD

class Shore(unittest.TestCase):
    def test_ramp(self):
        for h in (F(-1),F(0),F(1,4),F(1,2),F(3,4),F(1),F(2)):
            rows,a,v=square(h,(0,1,1,0),F(1,2))
            self.assertEqual((a,v),analytical(h,length=1,width=1,slope=1))
    def test_center_peak_and_full(self):
        _,a,v=square(F(1,2),(0,0,0,0),1)
        self.assertEqual((a,v),(F(3,4),F(5,24)))
        self.assertEqual(square(2,(0,0,0,0),1)[1:],(F(1),F(5,3)))
        self.assertEqual(square(0,(0,0,0,0),0)[1:],(0,0))
        vals=[square(F(k,16),(0,1,0,1),F(3,4))[2] for k in range(33)]
        self.assertTrue(all(a<=b for a,b in zip(vals,vals[1:])))
    def test_geometry_guards(self):
        for z,s in (((0,0,0),1),((0,0,0,0),0)):
            with self.assertRaises(ValueError): square(1,z,0,s)
    def test_reference(self):
        for n in (32,64,128):
            for k in range(5):
                _,u,f=reference(n,k*PERIOD/4)
                self.assertAlmostEqual(fsum(v[0] for v in u)*2/n,2/15,places=13)
                self.assertAlmostEqual(fsum(f)*2/n,2.,places=13)
    def test_screen(self): self.assertEqual(experiment()['screen'],'PASS_BOUNDED')
