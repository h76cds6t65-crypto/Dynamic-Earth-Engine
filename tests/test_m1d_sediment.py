import unittest, random
from src import sediment as s, surface as h
from src.m0 import Rejected
M=s.SOLID_PER_MM
class SedimentOperator(unittest.TestCase):
    def transport(self,bed,susp,before,after,moves,sea=()):
        b,p,r=s.transport(bed,susp,before,after,moves,sea)
        self.assertEqual(sum(b.values())+sum(p.values())+r['sediment_out_ng'],sum(bed.values())+sum(susp.values()))
        self.assertTrue(all(v>=0 for v in list(b.values())+list(p.values())))
        return b,p,r
    def test_no_flow_no_erosion(self):
        b={'a':M,'b':M}; p={'a':0,'b':0}; w={'a':0,'b':100*M}
        self.assertEqual(self.transport(b,p,w,w,[])[0],b)
    def test_dry_deposit(self):
        b={'a':M}; w={'a':0}; b,p,r=self.transport(b,{'a':2*M},w,w,[])
        self.assertEqual((b['a'],p['a'],r['deposited_ng']['a']),(3*M,0,2*M))
    def test_deposition_raises_bed(self):
        b,p,r=self.transport({'a':500*M},{'a':3*M},{'a':0},{'a':0},[])
        self.assertEqual(s.elevations({'a':100},b)['a'],103)
    def test_substrate_bound(self):
        b,p,r=self.transport({'a':1,'b':0},{'a':0,'b':0},{'a':100*M,'b':0},{'a':0,'b':100*M},[dict(source='a',destination='b',amount_ng=100*M,mode='internal')])
        self.assertEqual((b['a'],r['eroded_ng']['a'],p['b']),(0,1,1))
        self.assertEqual(s.elevations({'a':100,'b':100},b)['a'],-400)
    def test_advection(self):
        b,p,r=self.transport({'a':1000,'b':0},{'a':20,'b':0},{'a':1000,'b':0},{'a':500,'b':500},[dict(source='a',destination='b',amount_ng=500,mode='internal')])
        self.assertEqual(r['eroded_ng']['a'],50); self.assertEqual(r['sediment_transfers'][0]['amount_ng'],35)
        self.assertEqual(p,{'a':25,'b':25}); self.assertEqual(b,{'a':960,'b':10})
    def test_sea_export(self):
        b,p,r=self.transport({'a':1000,'b':1000},{'a':20,'b':0},{'a':1000,'b':1000},{'a':500,'b':1000},[dict(source='a',destination='b',amount_ng=500,mode='sea-out')],('b',))
        self.assertEqual(r['sediment_out_ng'],35); self.assertEqual(p['b'],0); self.assertEqual(b['b'],1000)
    def test_clean_sea_import(self):
        b,p,r=self.transport({'a':1000,'b':1000},{'a':0,'b':0},{'a':1000,'b':0},{'a':1000,'b':500},[dict(source='a',destination='b',amount_ng=500,mode='sea-in')],('a',))
        self.assertEqual((b,p,r['sediment_out_ng']),({'a':1000,'b':1000},{'a':0,'b':0},0))
    def test_quantization_keeps_mass(self):
        b={'a':500*M-1}; self.assertEqual(s.elevations({'a':0},b)['a'],-1); self.assertEqual(b['a'],500*M-1)
    def test_invalid_flux(self):
        b={'a':1000,'b':1000}; w={'a':100,'b':0}; p=dict.fromkeys(b,0)
        m=dict(source='a',destination='b',amount_ng=50,mode='internal')
        for moves in ([m,m],[dict(m,mode='sea-out')],[dict(m,amount_ng=101)],[dict(m,amount_ng=True)]):
            with self.assertRaises(Rejected):s.transport(b,p,w,{'a':50,'b':50},moves,())
        with self.assertRaises(Rejected):s.transport(b,p,w,w,[m],())
    def test_randomized_closed_faces(self):
        rng=random.Random(713); keys=list('abcdefghi'); faces=[(keys[i],keys[j]) for i in range(9) for j in range(i+1,9) if (j-i==1 and i//3==j//3) or j-i==3]
        for _ in range(100):
            e={k:rng.randrange(-3000,3001) for k in keys}; w={k:rng.randrange(0,6000)*h.MASS_PER_MM for k in keys}; bed={k:rng.randrange(0,501)*M for k in keys}; p={k:rng.randrange(0,100)*M if w[k] else 0 for k in keys}
            a,_,_,moves,_=h.relax(e,w,faces,(),rng.randrange(1,s.NS+1)); r=self.transport(bed,p,w,a,moves); self.assertEqual(r,s.transport(bed,p,w,a,list(reversed(moves)),()))
            self.assertTrue(all(r[1][k]<=a[k]//20 for k in keys))
