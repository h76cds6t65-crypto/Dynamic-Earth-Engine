import copy
import unittest
from fractions import Fraction as F
from src.m0 import Rejected
from src.mixed_grain_volume_candidate import mixed
from tools.experiment_m0r196_grain import cases, tagged, control, check


class MixedGrain(unittest.TestCase):
    def test_independent_si(self):
        for i,a in enumerate(cases()):
            d = (1200+i,4200-i,800,1300,2200)
            old = copy.deepcopy(a)
            r = mixed(*a,densities=d)
            self.assertEqual(r,mixed(*a,densities=d,indexed=True))
            self.assertEqual(a,old)
            check(a,r['native'])
            for phase,tags in (('before',a[5]),('after',r['native']['tags'])):
                for role,row in r[phase].items():
                    stock = {m:n for rr,m,n in r['native']['native'][phase+'_packets'] if rr==role}
                    mass = [60*tags[role][0],60*tags[role][1],stock['carbon'],stock['nitrogen'],stock['phosphorus']]
                    solid = sum(F(m,10**12)/rho for m,rho in zip(mass,d))
                    self.assertEqual(F(*row['solid_mm3']),solid*10**9)
                    self.assertEqual(row['dry_ng'],sum(mass))
                    if role in a[1]:
                        area,_,p=a[1][role]; bulk=solid/(1-F(p,10**6))
                        self.assertEqual(F(*row['bulk_mm3']),bulk*10**9)
                        self.assertEqual(F(*row['pore_mm3']),(bulk-solid)*10**9)
                        self.assertEqual(F(*row['height_nm']),bulk/F(area,10**6)*10**9)
                    else:
                        self.assertIsNone(row['pore_mm3'])
                        self.assertIsNone(row['bulk_mm3'])
                        self.assertIsNone(row['height_nm'])

    def test_equal_density_limit(self):
        a=tagged(control()); a=list(a)
        a[1]={k:(v[0],2500,v[2]) for k,v in a[1].items()}
        r=mixed(*a,densities=(2500,)*5)
        for phase in ('before','after'):
            for role in a[1]:
                for key in ('solid_mm3','bulk_mm3','pore_mm3','height_nm'):
                    self.assertEqual(r[phase][role][key],r['native']['volume_'+phase][role][key])

    def test_known_mixture(self):
        a=list(tagged(control())); a[2]=[]; a[6]={}
        for k in a[0]: a[0][k]=0
        a[0]['soil','mineral']=2; a[0]['soil','carbon']=1
        a[5]={k:(0,0) for k in a[5]}; a[5]['soil']=(1,1)
        a[1]['soil']=(1,999,500000)
        r=mixed(*a,densities=(1000,3000,1000,2000,3000))['after']['soil']
        self.assertEqual(r['solid_mm3'],(81,1000000))
        self.assertEqual(r['bulk_mm3'],(81,500000))
        self.assertEqual(r['height_nm'],(162,1))

    def test_reject(self):
        a=tagged(control())
        for d in ((1,2),(0,)*5,(True,)*5,(1000001,)*5,[1000]*5):
            with self.assertRaises(Rejected): mixed(*a,densities=d)
        a[6]['a']=(0,1)
        with self.assertRaises(Rejected): mixed(*a,densities=(2500,)*5)
