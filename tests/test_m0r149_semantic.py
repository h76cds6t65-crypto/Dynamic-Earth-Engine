import unittest,random,copy
from dataclasses import replace
from src.m0 import Rejected
from src.semantic_registry_candidate import Field,compile_plan
from tools.experiment_m0r149_semantic import fixture,science,S

class Semantic(unittest.TestCase):
    def setUp(self):
        self.f=(Field('soil','stock','HYD','soil',S),Field('display','view','MAP','soil',S),Field('cumulative','diagnostic','HYD','cumulative',S))
        self.j=dict(id='a',owner='HYD',version=0,mode='interval',time=(0,1),reads=(),writes=(('soil',S),),after=())
    def runplan(self,f,j):
        for mode in (True,False):compile_plan(f,j,0,0,1,indexed=mode)
    def test_science(self):self.assertEqual(science()['cases'],200)
    def test_alias(self):
        for f in (self.f+(replace(self.f[0],path='other'),), (self.f[0],replace(self.f[1],signature=S[:-1]+('other',)))):
            with self.assertRaises(Rejected):self.runplan(f,(self.j,))
        for p in ('display','cumulative'):
            with self.assertRaises(Rejected):self.runplan(self.f,(dict(self.j,writes=((p,S),)),))
        with self.assertRaises(Rejected):self.runplan(self.f,(dict(self.j,reads=(('soil',S),('display',S))),))
    def test_hazard_cycle(self):
        b=dict(self.j,id='b',owner='MAP',writes=(),reads=(('display',S),))
        with self.assertRaises(Rejected):self.runplan(self.f,(self.j,b))
        self.runplan(self.f,(self.j,dict(b,after=('a',))))
        with self.assertRaises(Rejected):self.runplan(self.f,(dict(self.j,after=('b',)),dict(b,after=('a',))))
    def test_time_owner_signature(self):
        for j in (dict(self.j,version=1),dict(self.j,mode='event'),dict(self.j,owner='GEO'),dict(self.j,writes=(('soil',S[:-1]+('wrong',)),))):
            with self.assertRaises(Rejected):self.runplan(self.f,(j,))
        self.runplan(self.f,(dict(self.j,mode='event',time=(1,)),))
    def test_event_order(self):
        b=dict(self.j,id='b',mode='event',time=(1,),writes=())
        with self.assertRaises(Rejected):self.runplan(self.f,(self.j,b))
        self.runplan(self.f,(self.j,dict(b,after=('a',))))
    def test_immutable(self):
        a=fixture(12,random.Random(149));b=copy.deepcopy(a);self.assertEqual(compile_plan(*a),compile_plan(*a,indexed=False));self.assertEqual(a,b)
