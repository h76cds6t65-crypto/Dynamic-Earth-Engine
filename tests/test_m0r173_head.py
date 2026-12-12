import unittest,json,copy
from fractions import Fraction as F
from src.m0 import Rejected
from src.hydraulic_contact_candidate import step,proposal,declare_head
from tools.experiment_m0r173_head import fixture,check
class HeadTest(unittest.TestCase):
    def test_forward_reverse_equal_closed(self):
        for a,r,closed,expected in [(200000000,60000000,False,-100000),(300000000,20000000,False,200000),(200000000,40000000,False,0),(200000000,60000000,True,0)]:
            self.assertEqual(check(fixture(0,a,r,closed=closed))['proposal']['request_ng'],expected)
    def test_native_and_clock(self):
        out=check(fixture(1));st=out['native']['stages'];self.assertEqual(len(st),6);self.assertTrue(all(a[1]==b[0] and a[3]==b[2] for a,b in zip(st,st[1:])));self.assertFalse(any(out['native']['residual'].values()))
    def test_declaration_mismatch_and_geometry(self):
        c,s,g,p,d,pin,f=fixture();other=fixture(1)
        for fn in (lambda:step(c,s,g,p,d,'bad',f),lambda:step(c,s,g,p,d,pin,dict(f,pin='bad')),lambda:step(c,s,g,p,other[4],other[5],f),lambda:declare_head(c,s,g,dict(p,interface_bottom_mm=1)),lambda:declare_head(c,s,g,dict(p,length_mm=0)),lambda:declare_head(c,s,g,dict(p,owner='B'))):
            with self.assertRaises(Rejected):fn()
    def test_alpha_bound_exact_and_reject(self):
        a=fixture();p=json.loads(a[4].payload);p['parameters']['K_nm_s']=50000000;p['parameters']['length_mm']=6 # G=8.333e6, 1s*(1/50e6+1/10e6)=1
        q=proposal(p,[200000000,60000000],0,10**9);self.assertEqual(F(*q['alpha']),1)
        p['parameters']['K_nm_s']+=1
        with self.assertRaises(Rejected):proposal(p,[200000000,60000000],0,10**9)
    def test_dry_and_capacity(self):
        a=fixture();p=json.loads(a[4].payload)
        for stocks in ([200000000,0],[200000000,9999999],[200000000,2000000001]):
            with self.assertRaises(Rejected):proposal(p,stocks,0,10**9)
        p['capacity_ng'][0]=200000000
        with self.assertRaises(Rejected):proposal(p,[200000000,60000000],0,10**9)
    def test_source_immutable(self):
        a=fixture();s=copy.deepcopy(a[1]);r=check(a);self.assertEqual(a[1],s);self.assertEqual(r['native']['state']['state']['land']['water']['B'],s['state']['land']['water']['B'])
if __name__=='__main__':unittest.main()
