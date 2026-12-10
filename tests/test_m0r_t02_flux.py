import unittest, math
from src.mixed_flux_candidate import Frame,rotated,shared
from tools.experiment_m0r88_flux import experiment,oracle,close

class T02(unittest.TestCase):
    def test_complete(self): self.assertEqual(experiment()['screen'],'PASS_BOUNDED_FLAT_FLUX')
    def test_dry(self): self.assertEqual(rotated((0,0,0),(0,0,0),Frame.from_normal(1,1)),(0,0,0))
    def test_tangent(self):
        f=Frame.from_normal(3,4); l=(.5,-.4,.3); close(rotated(l,l,f),oracle(l,l,(f.nx,f.ny)))
    def test_shared(self):
        a,b=shared((.2,.1,.2),(0,0,0),Frame.from_edge((0,0),(2,3)))
        self.assertEqual(tuple(x+y for x,y in zip(a,b)),(0,0,0))
    def test_invalid(self):
        for n in ((0,0),(float('nan'),1),(float('inf'),1)):
            with self.assertRaises(ValueError): Frame.from_normal(*n)
        with self.assertRaises(ValueError): Frame(1,1)
        f=Frame.from_normal(1,0)
        for u in ((0,0,1),(-1,0,0),(1,float('nan'),0)):
            with self.assertRaises(ValueError): rotated(u,(0,0,0),f)
        for g in (0,-1,float('inf')):
            with self.assertRaises(ValueError): rotated((0,0,0),(0,0,0),f,g)
