import math, unittest
from src import surface as s
from src.m0 import Rejected
M=s.MASS_PER_MM
class SurfaceFaces(unittest.TestCase):
    def runface(self,e,w,sea=(),dt=s.NS):
        return s.relax(e,w,[('a','b')],sea,dt)
    def test_rest(self):
        w={'a':2000*M,'b':1000*M}; self.assertEqual(self.runface({'a':0,'b':1000},w)[0],w)
    def test_dry_sill(self):
        for amount in [0,999*M,1000*M]:
            w={'a':amount,'b':0}; self.assertEqual(self.runface({'a':0,'b':1000},w)[0],w)
    def test_overtop(self):
        result,_,_,moves,_=self.runface({'a':0,'b':1000},{'a':1100*M,'b':0}); self.assertEqual(result['b'],100*M//8); self.assertEqual(moves[0]['source'],'a')
    def test_flow_up_bed(self):
        result,*_=self.runface({'a':0,'b':1000},{'a':2000*M,'b':200*M}); self.assertEqual(result['b'],300*M)
    def test_flow_reverses(self):
        result,*_=self.runface({'a':1000,'b':0},{'a':0,'b':2000*M}); self.assertGreater(result['a'],0)
    def test_sea_in(self):
        result,i,o,_,_=self.runface({'a':0,'b':0},{'a':1000*M,'b':0},('a',)); self.assertEqual((i,o,result['a'],result['b']),(125*M,0,1000*M,125*M))
    def test_sea_out(self):
        result,i,o,_,_=self.runface({'a':0,'b':0},{'a':2000*M,'b':1000*M},('b',)); self.assertEqual((i,o,result['a'],result['b']),(0,125*M,1875*M,1000*M))
    def test_sea_sea_no_exchange(self):
        w={'a':1000*M,'b':2000*M}; self.assertEqual(self.runface({'a':0,'b':0},w,('a','b')),(w,0,0,[],0))
    def test_four_faces(self):
        e=dict.fromkeys('abcde',0); w=dict.fromkeys(e,0); w['a']=100*M; f=[('a',k) for k in 'bcde']; result=s.relax(e,w,f,(),s.NS); self.assertEqual(result[0]['a'],50*M); self.assertEqual(result,s.relax(e,w,[(b,a) for a,b in reversed(f)],(),s.NS))
    def test_duplicate_rejected(self):
        with self.assertRaises(Rejected):s.relax({'a':0,'b':0},{'a':1,'b':0},[('a','b'),('b','a')],(),s.NS)
    def test_rounding(self):
        w={'a':1,'b':0}; r=self.runface({'a':0,'b':0},w); self.assertEqual(r[0],w); self.assertEqual(r[-1],1)
    def test_step_bound(self):
        for dt in (0,s.NS+1,True):
            with self.assertRaises(Rejected):self.runface({'a':0,'b':0},{'a':1,'b':0},dt=dt)
    def test_convergence(self):
        errors=[]
        for dt in (s.NS,s.NS//2,s.NS//4):
            w={'a':100*M,'b':0}
            for _ in range(4*s.NS//dt):w=self.runface({'a':0,'b':0},w,dt=dt)[0]
            self.assertEqual(sum(w.values()),100*M); errors.append(abs((w['a']-w['b'])/(100*M)-math.exp(-1)))
        self.assertGreater(errors[0],errors[1]); self.assertGreater(errors[1],errors[2]); self.assertLess(errors[2],.02)
    def test_randomized_closed_faces(self):
        import random
        rng=random.Random(712); ekeys=list('abcdefghi'); faces=[(ekeys[i],ekeys[j]) for i in range(9) for j in range(i+1,9) if (j-i==1 and i//3==j//3) or j-i==3]
        for _ in range(100):
            e={k:rng.randrange(-3000,3001) for k in ekeys}; w={k:rng.randrange(0,6000)*M for k in ekeys}; dt=rng.randrange(1,s.NS+1)
            r=s.relax(e,w,faces,(),dt); self.assertEqual(sum(r[0].values()),sum(w.values())); self.assertTrue(all(v>=0 for v in r[0].values())); self.assertEqual(r,s.relax(e,w,list(reversed(faces)),(),dt))
