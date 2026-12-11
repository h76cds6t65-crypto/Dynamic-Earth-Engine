import copy,hashlib,random,unittest
from fractions import Fraction
from src.peak_retention import *
from tools.experiment_m0r106_peak import load,oracle

def synthetic(v,t,amount,reverse=0,dt=1000):
    w=dict(start_ns=t,end_ns=t+dt,water_ng=[amount,reverse],sediment_ng=[amount*2,reverse*2]);return dict(before_version=v,after_version=v+1,start_ns=t,end_ns=t+dt,command='step',external_reconciliation=None,interval=w,native=[w])
class PeakRetention(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ts=load()['transitions'];cls.ls=[leaf(t) for t in cls.ts]
    def test_all_ranges_and_composition(self):
        ix=Index(self.ls)
        for a in range(14):
            for b in range(a+1,15):
                x=fold(self.ls[a:b]);self.assertEqual(record(x),oracle(self.ts[a:b]));self.assertEqual(x,ix.query(a,b))
                for k in range(a+1,b):self.assertEqual(merge(fold(self.ls[a:k]),fold(self.ls[k:b])),x)
    def test_ties_and_reverse_only(self):
        ls=[leaf(synthetic(i,i*1000,0,10)) for i in range(3)];x=fold(ls);self.assertEqual(x.water.rate,Fraction(-1,100000));self.assertEqual(len(x.water.ties),3);self.assertEqual(x,Index(ls).query(0,3));self.assertEqual(len(x.sediment.ties),3)
    def test_random(self):
        rng=random.Random(106)
        for _ in range(100):
            ts=[];t=0
            for i in range(rng.randrange(2,16)):
                dt=rng.randrange(1,8)*1000;ts.append(synthetic(i,t,rng.randrange(5),rng.randrange(5),dt));t+=dt
            ls=[leaf(x) for x in ts];n=len(ls);k=rng.randrange(1,n);self.assertEqual(record(merge(fold(ls[:k]),fold(ls[k:]))),oracle(ts));self.assertEqual(Index(ls).query(0,n),fold(ls))
    def test_event_only_and_order(self):
        for i in (0,5):
            x=self.ls[i];self.assertIsNone(x.water);self.assertIsNone(record(x)['mean_water']);self.assertEqual(x.masses,(0,0,0,0));self.assertEqual(len(x.events),1)
        self.assertEqual([e[:3] for e in fold(self.ls).events],[(0,1,0),(5,6,1000000000)])
    def test_missing_overlap_split_and_foreign(self):
        for a,b in [(0,2),(2,1),(1,1)]:
            with self.assertRaises(ValueError):merge(self.ls[a],self.ls[b])
        with self.assertRaises(ValueError):merge(self.ls[0],leaf(self.ts[1],source='foreign'))
        ix=Index(self.ls)
        for a,b in [(-1,1),(1,1),(1,15),(1.5,2),(True,2)]:
            with self.assertRaises(ValueError):ix.query(a,b)
        for change in [lambda t:t['native'].pop(),lambda t:t['native'][0].update(start_ns=1),lambda t:t.update(after_version=3),lambda t:t['interval']['water_ng'].__setitem__(0,0)]:
            t=copy.deepcopy(self.ts[1]);change(t)
            with self.assertRaises(ValueError):leaf(t)
    def test_restart(self):
        for k in range(1,14):
            x=fold(self.ls[:k]);raw=encode(x);h=hashlib.sha256(raw).hexdigest();self.assertEqual(merge(restore(raw,h,PIN,k,x.end),fold(self.ls[k:])),fold(self.ls))
            for r,d,s,v,t in [(raw+b' ',h,PIN,k,x.end),(raw,h,'foreign',k,x.end),(raw,h,PIN,k+1,x.end),(raw,h,PIN,k,x.end+1)]:
                with self.assertRaises(ValueError):restore(r,d,s,v,t)
