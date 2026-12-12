import unittest,copy
from src.m0 import Rejected,digest
from src.local_domain_candidate import Domain,Contract,packet,query,validate,project
from src.semantic_registry_candidate import compile_plan
from tools.experiment_m0r159_domain import C,D,PATHS,fixture,science

class LocalDomain(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()),201)
    def test_unique_stock_and_alias(self):
        s=fixture();p=packet(C,s);q=query(C,s,p,PATHS);self.assertEqual(q['water_total_ng'],sum(s['water'].values()));self.assertEqual(len([r for r in q['rows'] if r[2]=='stock']),7);self.assertEqual(len([r for r in q['rows'] if r[2]=='view']),12)
        for k in ('M156/water/groundwater','M156/water/lake','M151/tracer','M153/cumulative'):
            with self.assertRaises(Rejected):query(C,s,p,(k,))
    def test_stale_foreign_and_tampered(self):
        s=fixture();p=packet(C,s)
        for k,v in [('version',1),('tick',1),('domain',['foreign']),('state_pin','bad')]:
            with self.assertRaises(Rejected):validate(C,s,dict(p,**{k:v}))
        for path in ('M151','M153','M156'):
            bad=copy.deepcopy(p);bad['views'][path]['tick']=1;bad['pins'][path]=digest(bad['views'][path])
            with self.assertRaises(Rejected):validate(C,s,bad)
        for d in (Domain('m159','local','column','other',100),Domain('m159','local','column','genesis',101),Domain('m159','local','other','genesis',100)):
            with self.assertRaises(Rejected):validate(Contract(d),s,p)
    def test_no_duplicate_and_area(self):
        s=fixture();bad=copy.deepcopy(s);bad['water']['surface_duplicate']=0
        with self.assertRaises(Rejected):packet(C,bad)
        bad=copy.deepcopy(s);bad['biomass']['water']={}
        with self.assertRaises(Rejected):packet(C,bad)
        bad=copy.deepcopy(s);bad['column']['config'][0]=101
        with self.assertRaises(Rejected):packet(C,bad)
        bad=copy.deepcopy(s);bad['water']['surface']=True
        with self.assertRaises(Rejected):packet(C,bad)
    def test_compiler_alias_writer_and_units(self):
        f=C.field('M151/surface/0');stock=C.field('water/surface');job=dict(id='job',owner='CORE',version=0,mode='interval',time=(0,1),reads=(),writes=((stock.path,stock.signature),),after=())
        self.assertEqual(compile_plan(C.rows,(job,),0,0,1),('job',))
        for bad in (dict(job,writes=((f.path,f.signature),)),dict(job,owner='HYD'),dict(job,writes=((stock.path,('water','kg',*stock.signature[2:])),)),dict(job,reads=((f.path,f.signature),(stock.path,stock.signature)))):
            with self.assertRaises(Rejected):compile_plan(C.rows,(bad,),0,0,1)
    def test_projection_isolation(self):
        s=fixture();old=copy.deepcopy(s);v=project(C,s);v['M151']['surface'][0]=0;v['M153']['config'][0]=0;v['M156']['nutrient']['N']['soil'][0]=0;self.assertEqual(s,old)
        with self.assertRaises(AttributeError):C.rows=()
