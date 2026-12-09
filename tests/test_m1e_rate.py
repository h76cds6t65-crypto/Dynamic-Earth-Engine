import unittest,tempfile,pathlib,subprocess,sys,random
from copy import deepcopy
from src import morphology_rate as m,rate_sediment as r,spatial as s
from src.m0 import Rejected
from src.m0_v11 import World,command,recover_copy,movement
from src.m0_v10 import World as OldWorld
from tools.experiment_rate import uniform,settling

class Rate(unittest.TestCase):
    def test_manufactured_rate(self):
        for f in (1,2,4):
            a=uniform(f);self.assertEqual(a['eroded_ng'],a['expected_ng']);self.assertEqual(a['rate_kg_s'],2.5);self.assertEqual(a['residual_ng'],0)
    def test_settling_analytic(self):
        a=[settling(f) for f in (1,2,4)];self.assertGreater(a[0]['error_kg'],a[1]['error_kg']);self.assertGreater(a[1]['error_kg'],a[2]['error_kg']);self.assertTrue(all(x['residual_ng']==0 for x in a))
    def test_invalid_face(self):
        g=s.geometry(1,3,1000);a,b,c=g[0];stock=dict.fromkeys(g[0],1000);after={a:900,b:1000,c:1100}
        with self.assertRaisesRegex(Rejected,'face'):r.transport(stock,dict.fromkeys(stock,0),stock,after,[dict(source=a,destination=c,amount_ng=100,mode='internal')],(),side_mm=1000,dt_ns=s.NS,faces=g[2])
    def test_bad_balance(self):
        g=s.geometry(1,2,1000);w=dict.fromkeys(g[0],1000);a,b=g[0]
        with self.assertRaisesRegex(Rejected,'water flux'):r.transport(w,dict.fromkeys(w,0),w,w,[dict(source=a,destination=b,amount_ng=100,mode='internal')],(),side_mm=1000,dt_ns=s.NS,faces=g[2])
    def test_dry_deposit(self):
        g=s.geometry(1,2,1000);a,b=g[0];bed={a:100,b:100};before={a:100,b:1};after={a:0,b:101};sus={a:20,b:0};move=dict(source=a,destination=b,amount_ng=100,mode='internal')
        x,y,q=r.transport(bed,sus,before,after,[move],(),side_mm=1000,dt_ns=s.NS,faces=g[2]);self.assertEqual(y[a],0);self.assertEqual(sum(x.values())+sum(y.values()),220)
    def test_bed_limited(self):
        g=s.geometry(1,2,1000);a,b=g[0];bed={a:1,b:0};w={a:100,b:100};after={a:0,b:200};move=dict(source=a,destination=b,amount_ng=100,mode='internal');x,y,q=r.transport(bed,dict.fromkeys(bed,0),w,after,[move],(),side_mm=1000,dt_ns=s.NS,faces=g[2]);self.assertEqual(q['eroded_ng'][a],1);self.assertEqual(sum(x.values())+sum(y.values()),1)
    def test_random(self):
        rng=random.Random(20261209)
        for _ in range(100):
            side=rng.choice((250,500,1000));g=s.geometry(3,3,side);dt=g[-1];e={k:rng.randrange(1000) for k in g[0]};w={k:rng.randrange(1,100)*g[-2] for k in e};bed={k:rng.randrange(100)*g[-2] for k in e};sus={k:rng.randrange(100)*g[-2] for k in e};after,_,_,moves,_=s.relax(e,w,(),dt,3,3,side);a,b,q=r.transport(bed,sus,w,after,moves,(),side_mm=side,dt_ns=dt,faces=g[2]);self.assertEqual(sum(a.values())+sum(b.values()),sum(bed.values())+sum(sus.values()));self.assertTrue(all(v>=0 for v in list(a.values())+list(b.values())))
    def test_tamper(self):
        x=m.genesis();x['config']['settling_mm_s']=20
        with self.assertRaisesRegex(Rejected,'config'):m.verify(x,0)
        m.verify(m.genesis(),0)
    def test_cache_equal(self):
        x=m.genesis();m.change(x,0,5000);m.change(x,0,0);y=deepcopy(x);dt=s.NS//16;a=m.fixed_step(x,0,dt,cached=True);b=m.fixed_step(y,0,dt,cached=False);self.assertEqual(x,y);self.assertEqual(a,b)
    def test_step_cap_atomic(self):
        x=m.genesis();y=deepcopy(x)
        with self.assertRaises(Rejected):m.step(x,0,s.NS)
        self.assertEqual(x,y)
    def test_adaptive(self):
        x=m.genesis();m.change(x,0,5000);m.change(x,0,0);q=m.step(x,0,s.NS//4);m.verify(x,s.NS//4);self.assertEqual(q['accepted'][-1]['end'],s.NS//4)

class Integration(unittest.TestCase):
    def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.d.name)/'world.db';self.w=World(self.p)
    def tearDown(self):self.w.close();self.d.cleanup()
    def op(self,op,actor='coordinator',**kw):
        x=self.w.snapshot();return self.w.execute(actor,command(str(x['version']),x['version'],op,**kw),x['generation'])
    def test_replay(self):
        self.op('sea_level',level_mm=5000);self.op('sea_level',level_mm=0);self.op('step',to=s.NS//4);x=self.w.verify();h=self.w.checkpoint();self.w.close();self.w=World(self.p);self.assertEqual(x,self.w.verify());self.assertEqual(h,self.w.checkpoint())
    def test_event_boundary(self):
        self.op('schedule',actor='alice',event_id='a',due=s.NS//8,priority=0,move=movement());x=self.w.verify()
        with self.assertRaisesRegex(Rejected,'split at event'):self.op('step',to=s.NS//4)
        self.assertEqual(self.w.verify(),x);self.op('step',to=s.NS//8);self.assertEqual(self.w.verify()['stock']['water']['A'],69999)
    def test_crash(self):
        x=self.w.verify();self.w.close();script="from src.m0_v11 import World,command; import sys; w=World(sys.argv[1]);w.execute('coordinator',command('x',0,'step',to=250000000),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            p=subprocess.run([sys.executable,'-c',script,str(self.p),phase],capture_output=True);self.assertEqual(p.returncode,code,p.stderr);self.w=World(self.p)
            if phase=='before':self.assertEqual(self.w.verify(),x);self.w.close()
        y=self.w.verify();self.assertEqual(y['tick'],s.NS//4);self.w.execute('coordinator',command('x',0,'step',to=s.NS//4),1);self.assertEqual(self.w.verify(),y)
    def test_recover(self):
        self.op('step',to=s.NS//4);x=self.w.verify();h=self.w.checkpoint();self.w.db.execute("UPDATE state11 SET state='{}'");p=pathlib.Path(self.d.name)/'recovered.db';self.assertEqual(recover_copy(self.p,p),x);w=World(p)
        try:self.assertEqual(w.checkpoint(),h)
        finally:w.close()
    def test_no_migration(self):
        p=pathlib.Path(self.d.name)/'old.db';OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
