import copy,unittest
from src.m0 import digest,Rejected
from src.soil_nutrient_interface import step,SCOPE
from tools.experiment_m0r169_nutrient import C,fixture,force,science,check
from src.staged_water_candidate import step as water_step
from tools.experiment_m0r160_water import forcing as water_force
class NutrientInterface(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],205)
    def test_finite_donor(self):
        s,df,c=fixture();a=check(C,s,force(s,df,c));self.assertEqual(a['proposal']['biomass']['nutrient']['N']['surface'],[0,1000000]);self.assertEqual(a['scope'],SCOPE)
    def test_no_reentry(self):
        s,df,c=fixture();p=digest(s);a=step(C,s,force(s,df,c));self.assertEqual(digest(s),p)
        with self.assertRaisesRegex(Rejected,'unsupported nutrient transport'):water_step(C,s,water_force(s,df))
        self.assertTrue(any(a['proposal']['biomass']['nutrient']['N']['soil']))
    def test_guards(self):
        for k,v in [('pin','stale'),('basis','unknown'),('domain',['foreign']),('start',1),('version',1),('deficit',None),('end',0)]:
            s,df,c=fixture();f=force(s,df,c)
            with self.subTest(k=k),self.assertRaises(Rejected):step(C,s,dict(f,**{k:v}))
    def test_phase_and_unsupported(self):
        for kind in ('phase','placeholder','heat','tracer','darcy','duplicate'):
            s,df,c=fixture();b=s['biomass']['nutrient']['N']
            if kind=='phase':b['surface']=[0,3000000]
            elif kind=='placeholder':b['groundwater']=[0,1]
            elif kind=='heat':s['land']['heat']=1
            elif kind=='tracer':s['land']['tracer']=[1,0]
            elif kind=='darcy':s['column']['config'][7][0]=1
            else:b['plant']=1
            with self.subTest(kind=kind),self.assertRaises(Rejected):step(C,s,force(s,df,c))
    def test_no_new_receipt_reuse(self):
        s,df,c=fixture();a=step(C,s,force(s,df,c));r=a['element_receipts']['N'];self.assertTrue(all(q==0 for k,x,y,q in r['transfers'] if k!='infiltration'));self.assertEqual(a['proposal']['biomass']['cohorts'],s['biomass']['cohorts'])
        with self.assertRaises(Rejected):step(C,a['proposal'],force(s,df,c))
