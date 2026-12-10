import unittest,copy,threading
from concurrent.futures import ThreadPoolExecutor
from src import m0_v19 as w
from src.m0 import digest,Rejected
from src.civil_geography_candidate import project as civil_project
from src.terrain_bundle_candidate import Builder
from src.political_geography_candidate import project,assemble,Publisher,validate
from tools.experiment_m0r76_political import fixture,reference,T

class Political(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=w.genesis();cls.i=w.identity('civil');cls.h=digest(cls.s);cls.n,_=w.apply('coordinator',w.command('step76',0,'step',to=T),cls.s);cls.nh=digest(cls.n)
        cls.c=civil_project(cls.s,cls.i,cls.h);cls.d=civil_project(cls.n,cls.i,cls.nh);cls.e=fixture(cls.c);cls.f=fixture(cls.d)
        builder=Builder(cls.s,cls.i,cls.h);cls.t,_=builder.build(cls.s,cls.h);cls.u,_=builder.build(cls.n,cls.nh);cls.a=assemble(cls.t,cls.s,cls.i,cls.h,cls.e,digest(cls.e));cls.b=assemble(cls.u,cls.n,cls.i,cls.nh,cls.f,digest(cls.f))
    def test_overlaps(self):
        p=project(self.c,self.e,digest(self.e));reference(self.c,self.e,p);q=p['cells']['r2c3'];self.assertEqual(q['competing'],['admin:local','claim','control']);self.assertEqual(q['labels']['admin:regional'],['Region-R']);self.assertEqual(p['cells']['r2c2']['labels']['claim'],['Polity-X']);self.assertEqual(p['union_area_mm2']['claim'],1500000);self.assertEqual(sum(p['actor_area_mm2']['claim'].values()),1750000)
    def test_half_open_time(self):
        p=project(self.d,self.f,digest(self.f));reference(self.d,self.f,p);self.assertEqual(p['cells']['r2c3']['labels']['control'],['Polity-Y']);self.assertEqual(p['cells']['r2c2']['labels']['control'],['Polity-Y']);self.assertTrue(p['cells']['r2c2']['claim_control_differ']);self.assertIn('claim',p['cells']['r9c9']['unknown_layers']);self.assertEqual({r['id'] for r in p['inactive']},{'control-a','expired'})
    def test_unknown_empty_and_registry(self):
        e=copy.deepcopy(self.e);e['records']=[];p=project(self.c,e,digest(e));self.assertTrue(all(x['unknown_layers']==['claim','control','admin'] for x in p['cells'].values()));self.assertEqual(p['label_edges'],[]);self.assertEqual(self.c['cells']['r2c2']['registered_owner'],'A')
    def test_bad_evidence(self):
        for e,h in [(None,'0'*64),(self.e,'0'*64),(self.f,digest(self.f))]:
            with self.assertRaises(Rejected):project(self.c,e,h)
        for change in [lambda x:x['records'][0].update(known_at=1),lambda x:x['records'][0].update(cells=['r99c99']),lambda x:x['records'].append(x['records'][0]),lambda x:x['records'][0].update(source='missing'),lambda x:x['sources']['s1'].update(description='tampered'),lambda x:x['records'][0].update(end=0)]:
            e=copy.deepcopy(self.e);change(e)
            with self.assertRaises(Rejected):project(self.c,e,digest(e))
    def test_geometry(self):
        p=self.a['political']['content'];m=self.t['layers']['mesh']['content'];seen=set()
        for e in p['label_edges']:
            key=(tuple(e['cells']),e['layer']);self.assertNotIn(key,seen);seen.add(key);a,b=e['edge_vertices'];self.assertTrue(all(any(a in m['faces'][j] or b in m['faces'][j] for j in p['cells'][k]['mesh_face_ids']) for k in e['cells']));self.assertNotEqual(*e['labels'])
        self.assertEqual(sorted(j for q in p['cells'].values() for j in q['mesh_face_ids']),list(range(400)))
    def test_atomic_reject(self):
        p=Publisher();h=p.publish(self.a,None);old=p.read();bad=copy.deepcopy(self.b);bad['political']=self.a['political'];bad2=copy.deepcopy(self.b);bad2['civil']['content']['cells'].clear();e=copy.deepcopy(self.e);e['records']=[];other=assemble(self.t,self.s,self.i,self.h,e,digest(e))
        for obj,parent in [(bad,h),(bad2,h),(other,h),(self.b,'bad')]:
            with self.assertRaises(Rejected):p.publish(obj,parent)
            self.assertEqual(p.read(),old)
        n=p.publish(self.b,h);self.assertEqual(validate(p.read()[1]),n)
        with self.assertRaises(Rejected):p.publish(self.a,n)
    def test_cas_and_detach(self):
        p=Publisher();h=p.publish(self.a,None);bar=threading.Barrier(2)
        def writer(_):
            bar.wait()
            try:return p.publish(self.b,h)
            except Rejected:return 'reject'
        with ThreadPoolExecutor(2) as ex:r=list(ex.map(writer,range(2)))
        self.assertEqual(r.count('reject'),1);a=p.read();a[1]['political']['content'].clear();self.assertEqual(validate(p.read()[1]),p.read()[0]);self.assertEqual(digest(self.s),self.h);self.assertEqual(digest(self.n),self.nh)
    def test_mixed_input(self):
        with self.assertRaises(Rejected):assemble(self.t,self.n,self.i,self.nh,self.f,digest(self.f))
