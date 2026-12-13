import unittest
from dataclasses import replace
from src.m0 import Rejected
from src.ocean_reverse_candidate import State,step,from_rows
from tools.experiment_m0r213_reverse import check,exhaustive
from tools.experiment_m0r203_remainder import seeds,BASIS,PASSIVE

class Reverse(unittest.TestCase):
    def test_exhaustion_and_ties(self):
        self.assertEqual(exhaustive(),45228)
    def test_small_oscillation(self):
        x=check(State('x',100,100,1,0),[1]*512,'control')
        self.assertEqual((x['base_moves'],x['trial_moves']),(463,0))
    def test_variable_and_full_reverse(self):
        x=check(State('x',8,8,8,0),[0,8,4,1,8,0,7]*4,'control')
        self.assertGreater(x['overshoot_steps'],0)
        s=State('x',8,8,8,0); n,up,down,c=step(s,'x',0,8,integer=True)
        self.assertEqual((n.u,n.l,up,down,c),(0,8,8,0,0))
    def test_identity_and_basis(self):
        st,rows,_=next(seeds()); s=from_rows('x',rows,BASIS,PASSIVE)
        for args in [('y',0,0),('x',1,0),('x',0,min(s.a,s.b)+1)]:
            with self.assertRaises(Rejected):step(s,*args)
        with self.assertRaises(Rejected):from_rows('x',rows,dict(BASIS,salt_ng='mol'),PASSIVE)
        with self.assertRaises(Rejected):replace(s,r=1)
