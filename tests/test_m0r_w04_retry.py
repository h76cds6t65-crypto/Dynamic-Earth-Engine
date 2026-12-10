import unittest
from src.swe_stage_retry import retry_pair
from src.swe_2d_candidate import run

class StageRetry(unittest.TestCase):
    def test_second_stage_rollback(self):
        old=((1.,0.,0.),); calls=[]; log=[]
        def stage(u,dt,audit,cs):
            calls.append((u,dt)); cs.append(.8 if len(calls)==2 else .2)
            if len(calls)==2: raise ArithmeticError('stage Courant bound')
            audit.append(dt)
            return ((u[0][0]+dt,0.,0.),),(dt,0.)
        u,imp,dt,audit,low=retry_pair(old,.5,stage,log)
        self.assertEqual(calls[0][0],calls[2][0]); self.assertEqual(dt,.25)
        self.assertEqual(audit,[.25,.25]); self.assertEqual(u,((1.25,0.,0.),))
        self.assertEqual(imp,(.25,0.)); self.assertEqual([v[0] for v in log],['reject','accept'])
    def test_exhaustion(self):
        log=[]
        def stage(u,dt,audit,cs):
            cs.append(1.); raise ArithmeticError('stage Courant bound')
        with self.assertRaisesRegex(ArithmeticError,'retry budget'): retry_pair(((1.,0.,0.),),1.,stage,log)
        self.assertEqual(len(log),13); self.assertTrue(all(v[0]=='reject' for v in log))
    def test_unrelated_error(self):
        log=[]
        def stage(u,dt,audit,cs): raise ArithmeticError('other')
        with self.assertRaisesRegex(ArithmeticError,'other'): retry_pair(((1.,0.,0.),),1.,stage,log)
        self.assertEqual(log,[])
    def test_no_retry_equivalence(self):
        u=((1.,.1,.2),)*9; args=(3,3,(0.,)*9,u,1.,1.,.2)
        a=[]; b=[]; log=[]
        self.assertEqual(run(*args,scheme='adaptive_rk2',audit=a),run(*args,scheme='adaptive_rk2',audit=b,retry_log=log))
        self.assertEqual(a,b); self.assertTrue(all(v[0]=='accept' and max(v[2])<=.5 for v in log))
        with self.assertRaises(ValueError): run(*args,retry_log=[])
