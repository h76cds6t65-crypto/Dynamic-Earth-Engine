import unittest
from fractions import Fraction as F
from dataclasses import replace
from src.mixed_bed_candidate import Column,exchange
from src.mixed_exchange_candidate import geometry,rates,advance
from src.mixed_morph_candidate import local_source,step
from tools.experiment_m0r96_morph import experiment

class Morph(unittest.TestCase):
    def col(self,**kw):
        p=dict(area=F(1,4),depth=F(1,10),bed=F(1),suspended=F(1,2),datum=F(-2),density=F(1600),erosion=F(1,5));p.update(kw);return Column(**p)
    def test_complete_trace(self):
        j=experiment();self.assertEqual(len(j['cases']),16);self.assertEqual(sum(c['steps'] for c in j['cases']),59);self.assertEqual(len(j['convergence']),4);self.assertEqual(j['unsafe_explicit_witness']['explicit'],'REJECTED')
    def test_thin_and_explicit_rejection(self):
        c=self.col(depth=F(1,10**20));dt=F(1,10);r,_,u=local_source({'a':c},dt);q=r['a'];self.assertEqual(u,('a',));self.assertEqual(q.deposited,c.suspended*c.settling*dt/(c.depth+c.settling*dt));self.assertLess(q.deposited,c.suspended)
        with self.assertRaisesRegex(ValueError,'unsafe settling step'):exchange({'a':c},dt)
    def test_exhaustion_old_stock(self):
        c=self.col(bed=F(1,1000),suspended=0,erosion=100);r=local_source({'a':c},1)[0]['a'];self.assertEqual((r.eroded,r.deposited,r.after.bed,r.after.suspended),(c.bed,0,0,c.bed))
    def test_dry(self):
        c=self.col(depth=0);r=local_source({'a':c},1)[0]['a'];self.assertEqual((r.eroded,r.deposited,r.after.bed,r.after.suspended),(0,c.suspended,c.bed+c.suspended,0))
    def test_no_same_step_erosion_export(self):
        m=geometry(1,2,500,set());u=((.1,.01,0.),(.1,0.,0.));rate,f=rates(m,u,9.81);v,t=advance(m,u,.01,rate,f);cs={k:self.col(depth=F(u[i][0]),suspended=0) for i,k in enumerate(m.keys)};a,face,rec,*_=step(m,u,v,t,cs,F(.01));self.assertTrue(any(x[2][0] for x in t));self.assertFalse(any(face));self.assertTrue(all(c.suspended>0 for c in a.values()));self.assertTrue(all(r.deposited==0 for r in rec.values()))
    def test_rejected_input_unchanged(self):
        m=geometry(1,2,500,set());u=((.1,0.,0.),)*2;rate,f=rates(m,u,9.81);v,t=advance(m,u,.01,rate,f);cs={k:self.col(depth=F(u[i][0])) for i,k in enumerate(m.keys)};snapshot=cs.copy()
        for bad in (t[:-1],tuple(reversed(t))):
            with self.assertRaises(ValueError):step(m,u,v,bad,cs,F(.01))
        with self.assertRaises(ValueError):step(m,u,v,t,cs,0)
        self.assertEqual(cs,snapshot)
        wrong=cs.copy();wrong[m.keys[0]]=replace(wrong[m.keys[0]],depth=F(0))
        with self.assertRaisesRegex(ValueError,'old depth'):step(m,u,v,t,wrong,F(.01))
    def test_cache_and_physical_settling(self):
        cs={'a':self.col(),'b':self.col(bed=2),'c':self.col(depth=0)};a,n,u=local_source(cs,F(1,10),cached=False);b,m,v=local_source(cs,F(1,10));self.assertEqual((a,u),(b,v));self.assertEqual(n,(2,3));self.assertEqual(m,(1,2));self.assertTrue(all(r.after.settling==cs[k].settling for k,r in a.items()))
