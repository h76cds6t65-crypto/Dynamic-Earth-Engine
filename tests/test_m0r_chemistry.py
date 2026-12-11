import unittest,random,copy
from src.chemistry_candidate import step
from src.m0 import Rejected,MAX
from tools.experiment_m0r122_chemistry import fixture,science,reaction,transfer,RECIPES
class Chemistry(unittest.TestCase):
    def setUp(self):self.a=fixture(random.Random(122));self.o,self.s,self.e,self.r,self.p,*self.t=self.a
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_unbalanced_even_unused(self):
        with self.assertRaises(Rejected):step(self.o,self.s,self.e,dict(self.r,bad={'CO2':-1,'O2':1}),[],*self.t)
    def test_duplicate_and_owner(self):
        for ps in ([self.p[0]]*2,[dict(reaction('x','0','ECO','photo',1,0))]):
            with self.assertRaises(Rejected):step(self.o,self.s,self.e,self.r,ps,*self.t)
    def test_same_window_and_competition(self):
        s=self.s.copy();s['0','CH2O']=0
        with self.assertRaises(Rejected):step(self.o,s,self.e,self.r,[reaction('p','0','CLM','photo',1,0),reaction('r','0','CLM','respire',1,0)],*self.t)
        with self.assertRaises(Rejected):step(self.o,self.s,self.e,self.r,[transfer('a','0','1',self.o,'Fe',self.s['0','Fe']),transfer('b','0','2',self.o,'Fe',1)],*self.t)
    def test_energy_and_overflow(self):
        for x,q in ((1,10001),(0,1),(MAX,0),(True,0)):
            with self.assertRaises(Rejected):step(self.o,self.s,self.e,self.r,[reaction('x','0','CLM','combust',x,q)],*self.t)
    def test_immutable_and_sparse(self):
        before=copy.deepcopy(self.a);self.assertEqual(step(*self.a),step(*self.a,sparse=True));self.assertEqual(self.a,before)
