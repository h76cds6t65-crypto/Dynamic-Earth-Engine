import unittest
import json
from pathlib import Path
from src.swe_2d_candidate import run, mc, step
from tools.experiment_m0r54_w03 import experiment

class HigherOrder(unittest.TestCase):
    def test_limiter(self):
        self.assertEqual([mc(1,1),mc(-1,-1),mc(1,-1),mc(0,1),mc(1,8)],[1.,-1.,0.,0.,2.])
    def test_uniform(self):
        u=((1.,.4,.3),)*9
        for s in ('first','rk2','muscl','muscl_rk2'):
            r=run(3,3,(0.,)*9,u,1.,1.,.1,scheme=s)
            self.assertEqual(r.states,u)
            self.assertEqual(r.residual,(0.,)*3)
    def test_scope(self):
        for z,u in (((0.,0.,0.,1.),((1.,0.,0.),)*4),((0.,)*4,((0.,0.,0.),)*4)):
            with self.assertRaises(ValueError): run(2,2,z,u,1.,1.,.1,scheme='muscl_rk2')
        with self.assertRaises(ValueError): run(2,2,(0.,)*4,((1.,0.,0.),)*4,1.,1.,.1,scheme='bad')
        with self.assertRaises(ArithmeticError): step(2,2,(0.,)*4,((1.,0.,0.),)*4,1.,1.,1.,9.81,muscl=True,strict=True)
    def test_rotation(self):
        n=5; u=tuple((1.+.01*(i%4),.2+.01*i,.1-.005*i) for i in range(n*n))
        rotate=lambda a:tuple(a[(n-1-i)*n+j] for j in range(n) for i in range(n))
        vec=lambda a:tuple((h,-y,x) for h,x,y in rotate(a))
        a=run(n,n,(0.,)*25,u,1.,1.,.2,scheme='muscl_rk2')
        b=run(n,n,(0.,)*25,vec(u),1.,1.,.2,scheme='muscl_rk2')
        self.assertLessEqual(max(abs(x-y) for v,w in zip(vec(a.states),b.states) for x,y in zip(v,w)),1e-12)
        self.assertLessEqual(max(map(abs,a.residual+b.residual)),1e-10)
    def test_original_gate(self):
        a=experiment(); self.assertEqual(a['screen'],'PASS_BOUNDED')
        old=json.loads(Path('evidence/M0R53-w03.json').read_text())
        self.assertEqual(a['pass_by_scheme']['first'],False)
        for v,w in zip(a['cases']['first'],old['rows']):
            self.assertEqual(json.loads(json.dumps({k:v[k] for k in v if k!='face_evals'})),{k:w[k] for k in v if k!='face_evals'})
        self.assertEqual(a['pass_by_scheme'],{'first':False,'rk2':False,'muscl':True,'muscl_rk2':True})
