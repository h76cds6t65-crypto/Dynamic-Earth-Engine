import copy, random, unittest
from src.m0 import Rejected,MAX
from src.ozone_candidate import step
from tools.experiment_m0r129_ozone import fixture,science

class Ozone(unittest.TestCase):
    def setUp(self): self.s,self.es=fixture(random.Random(129),3)
    def test_science(self): self.assertEqual(len(science()),200)
    def test_stoichiometry(self):
        s=dict(O2_pmol=0,O3_pmol=2,radiation_nj=5,chemical_nj=7,heat_nj=0)
        e=dict(id='e',owner='CLM',extent_pmol=1,radiation_to_chemical_nj=5,chemical_to_heat_nj=7)
        self.assertEqual(step(s,[e],0,1)['stock_after'],dict(O2_pmol=3,O3_pmol=0,radiation_nj=0,chemical_nj=5,heat_nj=7))
    def test_no_same_window_reuse(self):
        s=dict(self.s,chemical_nj=0); e=dict(self.es[0],chemical_to_heat_nj=1,radiation_to_chemical_nj=1)
        with self.assertRaises(Rejected):step(s,[e],0,1)
    def test_invalid(self):
        for e in (dict(self.es[0],owner='HYD'),dict(self.es[0],extent_pmol=0,radiation_to_chemical_nj=1),dict(self.es[0],extent_pmol=True),dict(self.es[0],extent_pmol=MAX),dict(self.es[0],chemical_to_heat_nj=-1)):
            with self.assertRaises(Rejected):step(self.s,[e],0,1)
        with self.assertRaises(Rejected):step(self.s,[self.es[0]]*2,0,1)
    def test_competing_and_overflow(self):
        e=dict(self.es[0],extent_pmol=2,radiation_to_chemical_nj=0,chemical_to_heat_nj=0)
        for s,es in ((dict(self.s,O3_pmol=4),[e,dict(e,id='other')]),(dict(self.s,O2_pmol=MAX),[e])):
            with self.assertRaises(Rejected):step(s,es,0,1)
    def test_immutable_and_order(self):
        b=copy.deepcopy((self.s,self.es)); self.assertEqual(step(self.s,self.es,0,1),step(self.s,list(reversed(self.es)),0,1,ordered_fast=True));self.assertEqual((self.s,self.es),b)
