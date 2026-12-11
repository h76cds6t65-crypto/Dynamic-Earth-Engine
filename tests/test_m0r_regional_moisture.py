import unittest,random,copy
from src.m0 import Rejected
from src.regional_moisture_candidate import step
from tools.experiment_m0r113_regional_moisture import fixture,science
from src.moisture_condensation_candidate import NG
class RegionalMoisture(unittest.TestCase):
    def test_science(self):
        r=science(); self.assertEqual(len(r['seeded']),200); self.assertEqual(len(r['settling']),16); self.assertLessEqual(r['max_energy_residual_j'],1e-5)
    def test_order_and_immutability(self):
        a=fixture(random.Random(12)); b=copy.deepcopy(a); r=step(*a); self.assertEqual(a,b); self.assertEqual(r,step(dict(reversed(list(a[0].items()))),a[1],list(reversed(a[2])),a[3],a[4],cached=True))
    def test_budget(self):
        p,l,_,s,e=fixture(random.Random(12)); m=p['0'][0]
        for links in [[('x','0','1',m+1)],[('x','0','1',m),('y','0','2',1)],[('x','0','1',1),('x','0','2',1)],[('x','unknown','0',1)]]:
            with self.assertRaises(Rejected):step(p,l,links,s,e)
    def test_no_same_window_spending(self):
        p,l,_,s,e=fixture(random.Random(12)); p['0']=(0,*p['0'][1:]); m=p['1'][0]//2
        with self.assertRaises(Rejected):step(p,l,[('in','1','0',m),('out','0','2',1)],s,e)
    def test_invalid(self):
        p,l,links,s,e=fixture(random.Random(12));
        for args in [(p,l,links,e,s),(p,l,links,s,5*e),({},l,[],s,e),(p,{},links,s,e),({'x':(0,)},l,[],s,e)]:
            with self.assertRaises(Rejected):step(*args)
    def test_zero_and_latent(self):
        p={'a':(NG//50,0,NG,280,100000,2000,'soil',10**9)}; land={'soil':(0,0.)}
        r=step(p,land,[],0,10**9); self.assertEqual(r['land']['soil'],(0,0.)); self.assertGreater(r['adjustment']['a']['latent_release_j'],0)
        r2=step(r['parcels'],r['land'],[],10**9,2*10**9); self.assertEqual(r2['land']['soil'][0],r['parcels']['a'][1]); self.assertEqual(r2['energy_transfers'][0][2],0); self.assertLessEqual(abs(r2['energy_residual_j']),1e-5)
