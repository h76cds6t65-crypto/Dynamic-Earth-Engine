import copy,tempfile,pathlib,unittest,subprocess,sys
from src import m0_v18 as w,m0_v17 as old,road_natural as hyd,road_land as land,world_projection as view
from src.m0 import Rejected,digest
C=land.CYCLE
class Profiles(unittest.TestCase):
    def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def op(self,world,op,actor='coordinator',**args):
        s=world.snapshot();p=w.command(str(s['version']),s['version'],op,profile=s['profile'],**args);return world.execute(actor,p,s['generation'])
    def test_natural_reference(self):
        a=w.genesis('natural');b=hyd.genesis()
        for i in range(1,5):
            if i==3:
                a,_=w.apply('coordinator',w.command('sea',a['version'],'sea_level',profile='natural',level_mm=1000),a);hyd.change(b,(i-1)*C,1000)
            a,_=w.apply('coordinator',w.command(str(i),a['version'],'step',profile='natural',to=i*C),a);hyd.step(b,(i-1)*C,i*C);self.assertEqual(a['natural'],b)
            self.assertEqual(a['natural']['irrigation_out_ng'],0);self.assertIsNone(a['civil']);self.assertEqual(a['stock'],{})
    def test_civil_old_equivalence(self):
        a=old.genesis();b=w.genesis()
        actions=[('alice','build',dict(project_id='roadA',village='A',plot='r3c2',kind='road')),('bob','build',dict(project_id='roadB',village='B',plot='r3c3',kind='road')),('coordinator','step',dict(to=C)),('coordinator','sea_level',dict(level_mm=5000)),('coordinator','step',dict(to=2*C)),('coordinator','sea_level',dict(level_mm=0)),('coordinator','step',dict(to=3*C))]
        for i,(actor,op,args) in enumerate(actions):
            a,r=old.apply(actor,old.command(str(i),a['version'],op,**args),a);b,q=w.apply(actor,w.command(str(i),b['version'],op,**args),b)
            self.assertEqual(a,{k:v for k,v in b.items() if k!='profile'});self.assertEqual(r['effects'],q['effects'])
    def test_disabled_actions(self):
        a=w.World(self.root/'natural.db',profile='natural');before=a.snapshot()
        try:
            for op in ('build','offer','birth','schedule','permission','migrate','cancel','dispatch','advance','couple'):
                with self.assertRaisesRegex(Rejected,'civilization disabled'):self.op(a,op,'alice')
            with self.assertRaisesRegex(Rejected,'fields'):self.op(a,'step',to=C,proposals=[])
            with self.assertRaisesRegex(Rejected,'coordinator'):self.op(a,'step','alice',to=C)
            self.assertEqual(before,a.verify())
        finally:a.close()
    def test_ghost_state(self):
        for key,val in [('civil',{}),('trade',{}),('land',{}),('stock',{'grain':1}),('pending',{'x':1}),('permissions',{'alice':[]})]:
            s=w.genesis('natural');s[key]=val
            with self.assertRaisesRegex(Rejected,'disabled civilization'):w.invariant(s)
        s=w.genesis('natural');s['natural']['irrigation_out_ng']=1
        with self.assertRaisesRegex(Rejected,'disabled civilization flux'):w.invariant(s)
    def test_profile_identity_replay(self):
        p=self.root/'a.db';a=w.World(p,profile='natural');self.op(a,'step',to=C);s=a.verify();cp=a.checkpoint();a.close()
        with self.assertRaises(Rejected):w.World(p)
        a=w.World(p,profile='natural');self.assertEqual(s,a.verify());self.assertEqual(cp,a.checkpoint())
        with self.assertRaisesRegex(Rejected,'identity'):a.execute('coordinator',w.command('wrong',s['version'],'step',to=2*C),1)
        a.close();self.assertEqual(s,w.recover_copy(p,self.root/'copy.db',profile='natural'))
        with self.assertRaises(Rejected):w.recover_copy(p,self.root/'wrong.db')
        self.assertFalse((self.root/'wrong.db').exists())
    def test_idempotency(self):
        a=w.World(self.root/'a.db',profile='natural');p=w.command('one',0,'step',profile='natural',to=C);r=a.execute('coordinator',p,1);self.assertEqual(r,a.execute('coordinator',p,1));self.assertEqual(a.verify()['version'],1);a.close()
    def test_crash(self):
        p=self.root/'a.db';a=w.World(p,profile='natural');a.close()
        code="import sys;from src.m0_v18 import World,command;w=World(sys.argv[1],profile='natural');w.execute('coordinator',command('one',0,'step',profile='natural',to=250000000),1,_crash=sys.argv[2])"
        for phase,exitcode,version in [('before',81,0),('after',82,1)]:
            r=subprocess.run([sys.executable,'-c',code,str(p),phase],capture_output=True);self.assertEqual(r.returncode,exitcode,r.stderr);a=w.World(p,profile='natural');self.assertEqual(a.verify()['version'],version);a.close()
    def test_observe_no_mutation(self):
        a=w.World(self.root/'a.db');before=a.verify();p=a.observe();p['cells'][0]['water_ng']=0
        for _ in range(10): self.assertEqual(a.observe(),view.reference(before))
        self.assertEqual(a.verify(),before);self.assertEqual(a.db.execute('SELECT COUNT(*) FROM journal18').fetchone()[0],0);a.close()
    def test_area_and_build(self):
        a=w.World(self.root/'a.db');q=a.observe();self.assertEqual(q['area_mm2'],25_000_000);self.assertEqual(sum(q['registered_use_area_mm2'].values()),q['area_mm2']);self.assertEqual(q['registered_use_area_mm2']['vacant'],1_000_000)
        self.op(a,'build','alice',project_id='road',village='A',plot='r3c2',kind='road');self.assertEqual(a.observe()['registered_use_area_mm2'],q['registered_use_area_mm2']);self.op(a,'step',to=C)
        after=a.observe();self.assertEqual(after['registered_use_area_mm2']['road'],250000);self.assertEqual(after['registered_use_area_mm2']['vacant'],750000);self.assertEqual(after,view.reference(a.verify()))
        self.op(a,'sea_level',level_mm=5000);wet=a.observe();self.assertEqual(wet['registered_use_area_mm2'],after['registered_use_area_mm2']);self.assertEqual(wet['ocean_overlay_area_mm2']['road'],250000);self.assertEqual(wet['dry_area_mm2']+sum(wet['ocean_overlay_area_mm2'].values()),wet['area_mm2']);a.close()
    def test_natural_map(self):
        s=w.genesis('natural');q=view.project(s);self.assertEqual(q['registered_use_area_mm2']['unregistered'],q['area_mm2']);self.assertTrue(all(r['owner'] is None for r in q['cells']));self.assertEqual(q,view.reference(s))
    def test_outbox_isolation(self):
        a=w.World(self.root/'a.db',profile='natural');self.op(a,'step',to=C);b=w.Inbox(self.root/'inbox.db')
        with self.assertRaisesRegex(Rejected,'receiver envelope'):a.deliver(b)
        self.assertEqual(b.count(),0);b.close();b=w.Inbox(self.root/'inbox.db',profile='natural');self.assertEqual(a.deliver(b),1);self.assertEqual(a.deliver(b),0);self.assertEqual(b.count(),1);b.close();a.close()
    def test_schema(self):
        p=self.root/'old.db';old.World(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):w.World(p)
if __name__=='__main__':unittest.main()
