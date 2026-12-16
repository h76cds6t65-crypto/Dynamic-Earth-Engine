import unittest,random,math,itertools
from fractions import Fraction as F
from src.m1_capped_donor import capped_donor,KG
from fast_cap import fast_cap

def worker(packets,demands):
    stock=0.;total=0.
    for m in packets:stock+=m/KG
    for v in demands:total+=float(v)
    scale=stock/total if total>stock else 1.;rem=stock;out=[]
    for i,v in enumerate(demands):
        p=min(rem,v*scale);rem-=p;out.append((str(i),v,p))
    return out

class Cap(unittest.TestCase):
    def test_capture(self):
        rows=[('E',0.00020153186329379403,0.00015927555857009397),('B0',0.00548833689907578,0.004337566829056709),('B1',0.006591483276177744,0.0052094103803731985)]
        stock=9706252768;out,err,cap=capped_donor([stock],rows)
        self.assertEqual(sum(p for _,p in out),stock);self.assertTrue(cap);self.assertLess(err,F(1,4));self.assertEqual(fast_cap([stock],rows),(out,err,cap))
    def test_reject(self):
        for fn in (capped_donor,fast_cap):
            for packets,rows in [([2],[('a',1e-12,2e-12)]),([1],[('a',1e-12,1e-12),('a',0.,0.)]),([-1],[]),([1],[('a',float('nan'),0.)]),([1],[('a',-1e-12,0.)]),([10**18],worker([10**18],[1e6,2e6]))]:
                with self.assertRaises(ValueError):fn(packets,rows)
    def test_controls(self):
        for packets,demands in [([],[]),([0],[0.,1e-10]),([3],[1.5e-12,1.5e-12]),([8],[5e-324,1e-12]),([1,3,6],[8e-12,3e-12,2e-12]),([10],[1e-12,2e-12])]:
            rows=worker(packets,demands);self.assertEqual(fast_cap(packets,rows),capped_donor(packets,rows))
    def test_random_oracle(self):
        rng=random.Random(300564)
        for _ in range(3000):
            packets=[rng.randrange(5000) for _ in range(rng.randrange(1,4))];rows=worker(packets,[rng.randrange(100000)/16/KG for _ in range(rng.randrange(1,6))]);out,err,cap=capped_donor(packets,rows);self.assertEqual(fast_cap(packets,rows),(out,err,cap));total=sum(F(v)*KG for _,v,_ in rows);stock=sum(packets);scale=min(F(1),F(stock)/total) if total else F(1);ideals={k:F(v)*KG*scale for k,v,_ in rows};paid=dict(out)
            choices=[sorted({math.floor(v),math.ceil(v)}) for v in ideals.values()];score=lambda ns:sum((p-v)**2 for p,v in zip(ns,ideals.values()));best=min(score(ns) for ns in itertools.product(*choices) if sum(ns)<=stock)
            self.assertEqual(score([paid[k] for k in ideals]),best);self.assertLessEqual(sum(paid.values()),stock)
if __name__=='__main__':unittest.main()
