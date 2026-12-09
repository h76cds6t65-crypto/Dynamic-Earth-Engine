import copy, tempfile, unittest
from pathlib import Path
from src import m0_v18 as runtime, player_roles as roles
from src.m0 import Rejected,digest

class RoleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.w=runtime.World(Path(self.tmp.name)/'world.db');self.addCleanup(self.w.close)
        self.a=roles.Session('alice','person');self.b=roles.Session('bob','person')
    def test_named_not_extra_population(self):
        s=self.w.snapshot(); a=roles.observe(self.w,self.a);b=roles.observe(self.w,self.b)
        self.assertEqual((a['person']['id'],b['person']['id']),('alice','bob'))
        self.assertEqual(sum(v['population'] for v in s['civil']['villages'].values()),7)
        for v in s['civil']['villages'].values():
            self.assertEqual(v['population'],len(v['named'])+sum(v['health']['anonymous'])+sum(v['dependents']))
    def test_switch_read_only(self):
        before=self.w.snapshot(); h=self.w.checkpoint()
        for scope in roles.SCOPES:
            x=self.a.select(scope=scope); y=x.select(mode='observer'); z=y.select(mode='person')
            self.assertEqual(x,z);self.assertIsNone(roles.observe(self.w,y)['person']);self.assertEqual(roles.observe(self.w,x),roles.observe(self.w,z))
        self.assertEqual(before,self.w.verify());self.assertEqual(h,self.w.checkpoint());self.assertEqual(self.w.db.execute('select count(*) from journal18').fetchone()[0],0)
    def test_role_denial(self):
        for args in [('observer','person'),('admin','person'),('coordinator','observer'),('alice','god'),('bob','person','planet'),([],),('alice',True)]:
            with self.assertRaises(Rejected):roles.Session(*args)
        with self.assertRaises(Rejected):roles.Session('observer').select(mode='person')
        with self.assertRaises(TypeError):self.a.select(principal='bob')
        with self.assertRaises(Rejected):roles.view(self.w.snapshot(),{'principal':'alice'})
    def test_own_scope(self):
        x=roles.observe(self.w,self.a.select(scope='overview'))
        self.assertEqual(len(x['cells']),4);self.assertTrue(all(r['owner']=='A' for r in x['cells']))
        self.assertEqual(set(x['person']),{'id','membership','nutrition_level','labor_slots'})
        self.assertEqual(x['cells'],roles.observe(self.w,self.a.select(scope='village'))['cells'])
        self.assertEqual(roles.observe(self.w,self.a)['cells'],[]);self.assertFalse(x['can_submit_intents'])
        self.assertNotIn('version',x);self.assertNotIn('state_hash',x)
    def test_observer_public_only(self):
        x=roles.observe(self.w,roles.Session('observer',scope='overview'))
        self.assertEqual(x,dict(profile='civil',tick_ns=0,mode='observer',scope='overview',person=None,cells=[],knowledge='public-clock-only',can_submit_intents=False))
    def test_natural(self):
        w=runtime.World(Path(self.tmp.name)/'natural.db',profile='natural');self.addCleanup(w.close)
        self.assertIsNone(roles.observe(w,roles.Session('observer'))['person'])
        with self.assertRaises(Rejected):roles.observe(w,self.a)
        self.assertEqual(w.verify(),w.snapshot())
    def test_hidden_noninterference(self):
        # Synthetic counterfactual snapshots: change invisible fields only. Not a world transaction.
        s=self.w.snapshot();t=copy.deepcopy(s);t['version']+=1;t['generation']+=1
        t['civil']['villages']['B']['health']['named_level']=0;t['civil']['villages']['B']['grain_g']=999
        t['natural']['water_ng']['r2c3']+=42;t['stock']['water']['B']+=1;t['trade']['tokens']['B']+=1
        for scope in roles.SCOPES:
            self.assertEqual(roles.view(s,self.a.select(scope=scope)),roles.view(t,self.a.select(scope=scope)))
            self.assertEqual(roles.view(s,roles.Session('observer',scope=scope)),roles.view(t,roles.Session('observer',scope=scope)))
    def test_fresh_after_step(self):
        x=roles.observe(self.w,self.a.select(scope='village'))
        self.w.execute('coordinator',runtime.command('step',0,'step',to=250_000_000),1)
        y=roles.observe(self.w,self.a.select(scope='village'));self.assertEqual(y['tick_ns'],250_000_000);self.assertNotEqual(x,y)
        self.assertEqual(self.w.verify()['version'],1)
    def test_output_isolation(self):
        s=self.w.snapshot();h=digest(s);x=roles.view(s,self.a.select(scope='village'));x['person']['id']='bob';x['cells'][0]['water_ng']=0
        self.assertEqual(digest(s),h);self.assertEqual(roles.view(s,self.a)['person']['id'],'alice')
    def test_reference_equivalence(self):
        for tick in range(5):
            s=self.w.snapshot()
            for p in (self.a,self.b,roles.Session('observer')):
                for sc in roles.SCOPES:
                    x=p.select(scope=sc);self.assertEqual(roles.view(s,x),roles.view(s,x,reference=True))
            if tick<4:self.w.execute('coordinator',runtime.command('s'+str(tick),s['version'],'step',to=(tick+1)*250_000_000),s['generation'])
    def test_unknown_not_zero(self):
        x=roles.observe(self.w,self.b.select(scope='overview'))
        self.assertEqual({r['id'] for r in x['cells']},{'r2c3','r2c5','r3c3','r3c5'});self.assertNotIn('area_mm2',x)
    def test_identity_missing(self):
        s=self.w.snapshot();s['civil']['villages']['A']['named']=[]
        with self.assertRaises(Rejected):roles.view(s,self.a)
        s['civil']['villages']['A']['named']=['alice'];s['civil']['villages']['B']['named']=['alice']
        with self.assertRaises(Rejected):roles.view(s,self.a)
