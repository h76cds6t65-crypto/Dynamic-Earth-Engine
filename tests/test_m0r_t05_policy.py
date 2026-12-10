import unittest
from fractions import Fraction as F
from dataclasses import replace
from src.mixed_policy_candidate import *
from src.mixed_remap_candidate import Stock,geometry

def wet(g=F(0),activity=F(0),retreat=False):return Observation(F(1),F(1,10),g,F(0),activity,retreat)
def dry():return Observation(F(0),F(0),F(0),F(0),F(0))
def grid(r,c,o):return {k:o for k in keys(r,c)}
def payload(r,c,t):return {k:(State(f'r{k[0]}c{k[1]}',geometry(500)[0],t,'synthetic',Stock(25*10**12),Stock(7),Stock(11),F(1),F(-2)),) for k in keys(r,c)}
def retick(p,t):return {k:tuple(replace(x,tick=t) for x in v) for k,v in p.items()}

class PolicyTests(unittest.TestCase):
    def test_buffer(self):
        for r,c in [(2,2),(5,7),(9,11)]:
            s={(0,0),(r-1,c-1)}
            for d in range(5):self.assertEqual(buffer(r,c,s,d)[0],{p for p in keys(r,c) if any(abs(p[0]-q[0])+abs(p[1]-q[1])<=d for q in s)})
    def test_trace(self):
        p=initial(1,9);o=grid(1,9,wet());a=[]
        for t,seed in enumerate([1,4,7,8,1]):
            p,act,_,_=decide(1,9,p,t,o,{(0,seed)});a.append(act[0][1]);self.assertEqual(p.tick,t)
        self.assertEqual(a,['split','hold','hold','merge','split'])
    def test_hysteresis(self):
        p=initial(1,1);observations=[wet(F(1,10)),wet(),wet(F(1,20)),wet(),wet(),wet(),wet(retreat=True),dry(),dry(),dry()]
        a=[]
        for t,o in enumerate(observations):p,act,_,_=decide(1,1,p,t,{(0,0):o},set());a.append(act[0][1])
        self.assertEqual(a,['split','hold','hold','hold','hold','merge','split','hold','hold','hold'])
    def test_energy_denial(self):
        p=initial(1,1);d=payload(1,1,0);o=grid(1,1,wet());p,d,*_=apply(1,1,p,0,o,{(0,0)},d,500)
        d={(0,0):tuple(replace(s,px=F((-1)**i*100)) for i,s in enumerate(d[(0,0)]))}
        for t in [1,2]:p,d,*_=apply(1,1,p,t,o,set(),retick(d,t),500)
        before=retick(d,3);p,d,a,r,*_=apply(1,1,p,3,o,set(),before,500)
        self.assertEqual(a[0][1: ],('deny','energy_budget'));self.assertEqual(d,before);self.assertFalse(r);self.assertEqual(dict(p.memory)[(0,0)],Memory(True,0))
    def test_mapping(self):
        p=initial(1,1);d=payload(1,1,0);original=d[(0,0)][0];o=grid(1,1,wet())
        p,d,a,r,*_=apply(1,1,p,0,o,{(0,0)},d,500);self.assertEqual(len(d[(0,0)]),4);self.assertEqual(r[0][1]['total_delta_J'],0)
        for t in [1,2,3]:p,d,a,r,*_=apply(1,1,p,t,o,set(),retick(d,t),500)
        self.assertEqual(d[(0,0)],(replace(original,tick=3),));self.assertEqual(a[0][1],'merge')
    def test_invalid(self):
        p=initial(1,1);o=grid(1,1,wet());d=payload(1,1,0)
        for tick,obs,seeds in [(1,o,set()),(0,{},set()),(0,o,{(1,1)})]:
            with self.assertRaises(ValueError):decide(1,1,p,tick,obs,seeds)
        with self.assertRaises(ValueError):Observation(F(1,2),F(1),F(0),F(0),F(0))
        with self.assertRaises(ValueError):apply(1,1,p,0,o,set(),retick(d,1),500)
        with self.assertRaises(ValueError):apply(1,1,p,0,o,set(),{(0,0):(replace(d[(0,0)][0],area=F(1)),)},500)
    def test_order(self):
        p=initial(2,3);o=grid(2,3,wet());self.assertEqual(decide(2,3,p,0,o,[(1,2),(0,0)]),decide(2,3,p,0,dict(reversed(list(o.items()))),[(0,0),(1,2)]))
