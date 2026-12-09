import unittest
from dataclasses import FrozenInstanceError
from math import fsum
from src.swe_reference_candidate import Case,run,compare,ritter_cell_averages,physical,flux
from tools.experiment_m0r36_reference import experiment

class ReferenceTests(unittest.TestCase):
    def test_reference_integrals(self):
        c=Case(100); h,q=ritter_cell_averages(c); dx=c.length_m/c.cells
        self.assertAlmostEqual(fsum(h)*dx,c.depth_m*c.length_m/2,places=14)
        self.assertAlmostEqual(fsum(q)*dx,.5*c.g*c.depth_m**2*c.duration_s,places=14)
    def test_equal_state_flux(self):
        self.assertEqual(flux((.1,.02),(.1,.02),9.81),physical(.1,.02,9.81)[:2])
    def test_invalid_inputs(self):
        for c in (Case(3),Case(100,cfl=.9),Case(100,duration_s=100),Case(100,depth_m=float('nan'))):
            with self.assertRaises(ValueError): run(c)
        for h,q in ((0,1),(-1,0),(1,float('nan'))):
            with self.assertRaises(ValueError): physical(h,q,9.81)
    def test_immutable_bound_candidate(self):
        c=Case(100); r=run(c)
        with self.assertRaises(FrozenInstanceError): r.elapsed_s=0
        with self.assertRaises(ValueError): compare(Case(200),r)
        self.assertEqual(r,run(c))
    def test_mesh_screen(self):
        self.assertEqual(experiment()['screen'],'PASS_BOUNDED')

if __name__=='__main__': unittest.main()
