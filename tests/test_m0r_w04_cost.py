import unittest
from src.swe_2d_candidate import step
from tools.experiment_m0r63_cost import execute

class DrySkip(unittest.TestCase):
    def test_workloads(self):
        for name in ('slab','wet'):
            a,b=execute(name),execute(name,True)
            self.assertEqual(a['digest'],b['digest'])
            self.assertEqual(a['dry_stencils'],b['dry_stencils'])
    def test_jagged_and_dry(self):
        z=tuple((i%7)*.01 for i in range(16))
        for u in (tuple((max(0.,.03-v),0.,0.) for v in z),((0.,0.,0.),)*16):
            out=[]
            for opt in (False,True):
                a=[]; c=[]; f=[]
                r=step(4,4,z,u,.5,.5,.001,9.81,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=c,face_log=f,skip_dry=opt)
                out.append((r,a,c,f))
            self.assertEqual(*out)
    def test_guard(self):
        with self.assertRaisesRegex(ValueError,'requires adaptive'):
            step(2,2,(0.,)*4,((1.,0.,0.),)*4,1.,1.,.01,9.81,skip_dry=True)
