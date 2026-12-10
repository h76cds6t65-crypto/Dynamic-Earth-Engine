import unittest
from fractions import Fraction as Q
from src.mixed_exchange_candidate import geometry, rates, advance
from src.mixed_sediment_candidate import transport,volumes
from tools.experiment_m0r94_sediment import experiment,oracle

class T06Sediment(unittest.TestCase):
    def fixture(self):
        m=geometry(1,2,500,set()); u=((.5,0.,0.),(.5,0.,0.)); rate,f=rates(m,u,9.81); v,t=advance(m,u,.01,rate,f)
        return m,u,v,t
    def synthetic(self,amount):
        m,u,_,t=self.fixture(); r=list(t); k=next(k for k,(_,j,_) in enumerate(r) if j is not None); i,j,_=r[k];r[k]=(i,j,(amount,0.,0.));v=list(u);v[i]=(.5-amount/.25,0.,0.);v[j]=(.5+amount/.25,0.,0.);return m,u,tuple(v),tuple(r),k,i,j
    def test_full_trace(self):
        e=experiment();self.assertEqual(len(e['cases']),20);self.assertEqual(sum(c['steps'] for c in e['cases']),108);self.assertEqual(sum(c['mixed_solid_faces'] for c in e['cases']),1454)
    def test_signed_flow_and_exact_exhaustion(self):
        for q in (.0625,-.0625,.125,-.125):
            m,u,v,t,k,i,j=self.synthetic(q);s=(Q(1),Q(3));a,f,_,_=transport(m,u,v,t,s);self.assertEqual(a,oracle(m,u,t,s));self.assertEqual(sum(a),4);self.assertEqual(f[k],(s[i] if q>0 else s[j])*Q(q)/Q(.125));self.assertTrue(all(x>=0 for x in a))
    def test_invalid_receipts(self):
        m,u,v,t=self.fixture();s=(Q(1),Q(2));r=list(t);r[0]=(r[0][0],r[0][1],(.01,0.,0.))
        for tr in (t[:-1],tuple(reversed(t)),tuple(r)):
            with self.assertRaises(ValueError):transport(m,u,v,tr,s)
        with self.assertRaisesRegex(ValueError,'water mismatch'):transport(m,u,((.6,0.,0.),v[1]),t,s)
    def test_donor_budget(self):
        m,u,_,t,k,i,j=self.synthetic(.0625);r=list(t);r[k]=(i,j,(.25,0.,0.))
        with self.assertRaisesRegex(ValueError,'donor budget'):transport(m,u,u,r,(Q(1),Q(2)))
    def test_dry_and_stock_validation(self):
        m,u,v,t=self.fixture()
        for s in ((Q(-1),Q(0)),(1,2),(Q(0),)):
            with self.assertRaises(ValueError):transport(m,u,v,t,s)
        with self.assertRaisesRegex(ValueError,'dry initial'):transport(m,((0.,0.,0.),u[1]),v,t,(Q(1),Q(0)))
    def test_clean_and_immutability(self):
        m,u,v,t,k,i,j=self.synthetic(.0625);s=(Q(0),Q(0));snapshot=repr((m,u,v,t,s));a,f,d,w=transport(m,u,v,t,s);b,g,r,z=transport(m,u,v,t,s,shortcut=False);self.assertEqual((a,f,w),(b,g,z));self.assertEqual(d,0);self.assertEqual(r,1);self.assertEqual(repr((m,u,v,t,s)),snapshot)
    def test_simultaneous_no_same_step_reexport(self):
        m=geometry(1,3,500,set());u=((.5,0.,0.),)*3;v=((.25,0.,0.),(.5,0.,0.),(.75,0.,0.));t=tuple((i,j,((.0625 if i<j else -.0625) if j is not None else 0.,0.,0.)) for i,j,_,_ in m.faces);s=(Q(2),Q(0),Q(0));a,f,_,_=transport(m,u,v,t,s);self.assertEqual(a,(Q(1),Q(1),Q(0)))
