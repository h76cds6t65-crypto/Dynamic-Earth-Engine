import unittest
from src.geoid96_candidate import Geoid96,PIN,EGM,ELL
from tools.experiment_m0r244_geoid import GRID,science

class GeoidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=GRID.read_bytes(); cls.g=Geoid96(cls.raw,PIN)
    def test_pinned_bytes(self):
        for b,p in [(self.raw[:-1],PIN),(self.raw[:-1]+bytes([self.raw[-1]^1]),PIN),(self.raw,'0'*64)]:
            with self.assertRaises(ValueError): Geoid96(b,p)
    def test_datum_and_missing(self):
        for s,t in [('EGM2008',ELL),('MSL',ELL),(EGM,EGM),(ELL,'EGM2008'),(None,ELL)]:
            for h in (0,None):
                with self.assertRaises(ValueError): self.g.convert(0,0,h,s,t)
        self.assertIsNone(self.g.convert(0,0,None,EGM,ELL))
        self.assertAlmostEqual(self.g.convert(0,0,0,EGM,ELL),17.161579132080078)
    def test_bounds(self):
        for lat,lon,h in [(91,0,0),(0,181,0),(float('nan'),0,0),(0,float('inf'),None),(0,0,float('nan')),(True,0,0),(0,0,True),(0,0,-12001)]:
            with self.assertRaises(ValueError): self.g.convert(lat,lon,h,EGM,ELL)
    def test_reuse(self):
        obs=[(0,-180,1),(0,180,None),(90,80,-4),(0,-180,1)]+[(0,i/4,0) for i in range(-600,600)]
        for s,t in [(EGM,ELL),(ELL,EGM)]: self.assertEqual(self.g.batch(obs,s,t),self.g.batch(obs,s,t,reuse=True))
    def test_reference(self):
        self.assertEqual(science(self.g)['points'],817)
