import unittest,copy,threading
from concurrent.futures import ThreadPoolExecutor
from src import m0_v19 as rt
from src.m0 import digest,Rejected
from src.terrain_bundle_candidate import Builder,Publisher,validate
from tools.experiment_m0r74_bundle import check

class BundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=rt.genesis('natural');cls.i=rt.identity('natural');cls.h=digest(cls.s);cls.builder=Builder(cls.s,cls.i,cls.h);cls.a,_=cls.builder.build(cls.s,cls.h)
        cls.n,_=rt.apply('coordinator',rt.command('test-sea',0,'sea_level',profile='natural',level_mm=2500),cls.s);cls.nh=digest(cls.n);cls.b,_=cls.builder.build(cls.n,cls.nh)
    def test_full_reference(self):
        check(self.a,self.s,self.i,self.h);check(self.b,self.n,self.i,self.nh)
    def test_repeat(self):
        b=Builder(self.s,self.i,self.h);a,_=b.build(self.s,self.h);c,t=b.build(self.s,self.h);self.assertEqual(a,c)
        for k in ('normal_faces_rebuilt','normal_vertices_rebuilt','material_records_rebuilt','stock_records_rebuilt','fixed_ocean_records_rebuilt','bodies_rebuilt','recomputed_blocks'):self.assertEqual(t[k],0,k)
    def test_atomic_failure_and_detach(self):
        p=Publisher();h=p.publish(self.a,None);old=p.read();mixed=copy.deepcopy(self.b);mixed['layers']['water']=copy.deepcopy(self.a['layers']['water'])
        for obj,parent in [(mixed,h),(self.b,'wrong')]:
            with self.assertRaises(Rejected):p.publish(obj,parent)
            self.assertEqual(p.read(),old)
        corrupt=copy.deepcopy(self.b);corrupt['layers']['normals']['content'][0][0]=999
        with self.assertRaises(Rejected):p.publish(corrupt,h)
        self.assertEqual(p.read(),old);new=p.publish(self.b,h);r=p.read();r[1]['layers'].clear();self.assertEqual(p.read()[0],new);self.assertEqual(len(p.read()[1]['layers']),6)
        with self.assertRaises(Rejected):p.publish(self.a,new)
        self.assertEqual(p.read()[0],new)
    def test_stale_snapshot(self):
        c=Builder(self.s,self.i,self.h);c.build(self.n,self.nh)
        for s,h in [(self.s,self.h),(self.n,self.h)]:
            with self.assertRaises(Rejected):c.build(s,h)
    def test_concurrent_cas(self):
        p=Publisher();h=p.publish(self.a,None);gate=threading.Barrier(2)
        def writer():
            gate.wait()
            try:return p.publish(self.b,h)
            except Rejected:return 'REJECT'
        with ThreadPoolExecutor(2) as ex:out=list(ex.map(lambda _:writer(),range(2)))
        self.assertEqual(out.count('REJECT'),1);self.assertEqual(validate(p.read()[1]),p.read()[0])
    def test_camera_revisit(self):
        p=Publisher();h=p.publish(self.a,None);old=p.view('far');new=p.publish(self.b,h);v=p.view('near');self.assertEqual(v['bundle_hash'],new);self.assertNotEqual(old['binding'],v['binding']);self.assertEqual(v['binding']['source_hash'],self.nh);self.assertEqual(digest(self.s),self.h);self.assertEqual(digest(self.n),self.nh)
    def test_civil_unknown(self):
        s=rt.genesis('civil');h=digest(s);i=rt.identity('civil');b,_=Builder(s,i,h).build(s,h);check(b,s,i,h);self.assertTrue(all(r['cover_fraction']['unknown']==['1','1'] for r in b['layers']['material']['content']['cells'].values()))
