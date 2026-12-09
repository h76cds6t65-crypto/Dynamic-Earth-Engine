import copy,tempfile,unittest
from xml.etree import ElementTree as ET
from src import interval_flux_map as f,m0_v19 as runtime
from src.m0 import digest,Rejected

class IntervalFlux(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g=runtime.genesis('natural');cls.i=runtime.identity('natural');cls.a,_=runtime.apply('coordinator',runtime.command('sea',0,'sea_level',profile='natural',level_mm=2500),g);cls.b,cls.r=runtime.apply('coordinator',runtime.command('step',1,'step',profile='natural',to=250000000),cls.a)
    def project(self,r=None,**kw):
        r=self.r if r is None else r
        return f.project(self.a,self.b,r,self.i,before_hash=digest(self.a),after_hash=digest(self.b),receipt_hash=kw.get('receipt_hash',digest(r)))
    def test_exact_gross_and_units(self):
        v=self.project();total=sum(t['amount_ng'] for b in self.r['effects'][0]['accepted'] for s in b['substeps'] for t in s['transfers'])
        self.assertEqual(sum(int(x['ab_ng'])+int(x['ba_ng']) for x in v['faces']),total)
        for x in v['faces']:self.assertEqual(x['mean_net_kg_s'],[str(int(x['ab_ng'])-int(x['ba_ng'])),str(250000000000)])
        self.assertEqual(v['ledger']['face_out'],'1263427724')
    def test_bad_hash_and_version(self):
        with self.assertRaises(Rejected):self.project(receipt_hash='0'*64)
        r=copy.deepcopy(self.r);r['version']+=1
        with self.assertRaises(Rejected):self.project(r)
    def test_bad_coverage(self):
        for mode in ('missing','duplicate'):
            r=copy.deepcopy(self.r);a=r['effects'][0]['accepted'];a.pop() if mode=='missing' else a.append(copy.deepcopy(a[0]))
            with self.assertRaises(Rejected):self.project(r)
    def test_bad_transfer(self):
        for key,value in [('source','r9c9'),('mode','sea-in'),('amount_ng',-1),('amount_ng',True)]:
            r=copy.deepcopy(self.r);r['effects'][0]['accepted'][0]['substeps'][0]['transfers'][0][key]=value
            with self.assertRaises(Rejected):self.project(r)
    def test_bad_ledger(self):
        r=copy.deepcopy(self.r);r['effects'][0]['accepted'][0]['substeps'][0]['rain_ng']+=1
        with self.assertRaises(Rejected):self.project(r)
    def test_svg_and_immutability(self):
        h=digest([self.a,self.b,self.r]);v=self.project();svg=f.render(v);ET.fromstring(svg);self.assertEqual(svg,f.render(v));self.assertIn('No instantaneous velocity',svg);self.assertEqual(h,digest([self.a,self.b,self.r]))
    def test_extended_reopen_evidence(self):
        from tools.experiment_m0r30 import run
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            e=run(a,False);other=run(b,True)
        self.assertEqual(e,other); self.assertEqual(len(e['observations']),14);self.assertEqual(e['observations'][-1]['tick_ns'],3000000000);self.assertEqual(sum('flux_hash' in x for x in e['observations']),12);self.assertTrue(all(x['water_residual_ng']==x['solid_residual_ng']==0 for x in e['observations']))
