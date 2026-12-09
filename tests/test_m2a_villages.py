import unittest,tempfile,pathlib,subprocess,sys,random
from copy import deepcopy
from src import villages as c, village_natural as n
from src.m0 import Rejected
from src.m0_v12 import World,command,recover_copy,movement
from src.m0_v11 import World as OldWorld

class Allocation(unittest.TestCase):
    def test_proportional(self):self.assertEqual(c.allocate({'A':6,'B':8},9),{'A':4,'B':5})
    def test_tie(self):self.assertEqual(c.allocate({'B':1,'A':1},1),{'A':1,'B':0})
    def test_zero(self):self.assertEqual(c.allocate({'A':0,'B':0},10),{'A':0,'B':0})
    def test_random(self):
        rng=random.Random(20261209)
        for _ in range(100):
            d={k:rng.randrange(30) for k in 'AB'};cap=rng.randrange(70);r=c.allocate(d,cap)
            self.assertEqual(sum(r.values()),min(cap,sum(d.values())))
            self.assertTrue(all(0<=r[k]<=d[k] for k in d))
    def test_subset(self):
        v=c.genesis();self.assertEqual(sum(x['population'] for x in v['villages'].values()),7)
        self.assertEqual(sum(len(x['named']) for x in v['villages'].values()),2)
    def test_tamper(self):
        v=c.genesis();v['villages']['A']['population']=4
        with self.assertRaisesRegex(Rejected,'population'):c.verify(v,n.genesis(),0)
    def test_ledger_tamper(self):
        v=c.genesis();v['villages']['A']['grain_g']+=1
        with self.assertRaisesRegex(Rejected,'grain ledger'):c.verify(v,n.genesis(),0)
    def test_cross_domain_tamper(self):
        v=c.genesis();s=n.genesis();s['irrigation_out_ng']=1
        with self.assertRaisesRegex(Rejected,'cross-domain'):c.verify(v,s,0)

class Integration(unittest.TestCase):
    def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.d.name)/'world.db';self.w=World(self.p)
    def tearDown(self):self.w.close();self.d.cleanup()
    def op(self,op,actor='coordinator',**kw):
        s=self.w.snapshot();return self.w.execute(actor,command(str(s['version']),s['version'],op,**kw),s['generation'])
    def test_first_harvest(self):
        r=self.op('step',to=c.CYCLE)['effects'][-1];self.assertEqual(r['water_sink_ng'],9*c.WATER);self.assertEqual(r['dry_biomass_source_g'],9);self.assertEqual(r['food_sink_g'],7)
        s=self.w.verify();self.assertEqual(s['civil']['villages']['A']['grain_g'],13);self.assertEqual(s['civil']['villages']['B']['grain_g'],5)
    def test_shortage_and_conservation(self):
        for i in range(1,9):self.op('step',to=i*c.CYCLE)
        s=self.w.verify();v=s['civil']['villages'];self.assertGreater(sum(x['shortage_g'] for x in v.values()),0)
        self.assertEqual(sum(x['irrigation_ng'] for x in v.values()),s['natural']['irrigation_out_ng']);self.assertEqual(sum(x['grain_g'] for x in v.values()),16+sum(x['harvest_g']-x['consumed_g'] for x in v.values()))
    def test_flood(self):
        self.op('sea_level',level_mm=5000);r=self.op('step',to=c.CYCLE)['effects'][-1];self.assertTrue(r['intake_flooded']);self.assertEqual(r['water_sink_ng'],0);self.assertEqual(r['dry_biomass_source_g'],0);self.w.verify()
    def test_no_skip(self):
        self.op('step',to=c.CYCLE//2);s=self.w.verify()
        with self.assertRaisesRegex(Rejected,'civil boundary'):self.op('step',to=c.CYCLE+c.CYCLE//2)
        self.assertEqual(s,self.w.verify());r=self.op('step',to=c.CYCLE);self.assertEqual(r['effects'][-1]['module'],'C01/C04/C05/C06:synthetic-cycle-v1')
    def test_multirate(self):
        for i in range(1,5):
            r=self.op('step',to=i*c.CYCLE//4);self.assertEqual(sum('villages' in x for x in r['effects']),int(i==4))
        self.assertEqual(self.w.verify()['civil']['cycles'],1)
    def test_permissions(self):
        s=self.w.verify()
        with self.assertRaisesRegex(Rejected,'coordinator'):self.op('step',actor='alice',to=c.CYCLE)
        self.assertEqual(s,self.w.verify())
    def test_replay_idempotency(self):
        p=command('first',0,'step',to=c.CYCLE);r=self.w.execute('coordinator',p,1);s=self.w.verify();h=self.w.checkpoint();self.assertEqual(r,self.w.execute('coordinator',p,1));self.assertEqual(s,self.w.verify());self.w.close();self.w=World(self.p);self.assertEqual(s,self.w.verify());self.assertEqual(h,self.w.checkpoint())
    def test_due_event_split(self):
        self.op('schedule',actor='alice',event_id='a',due=c.CYCLE//2,priority=0,move=movement());s=self.w.verify()
        with self.assertRaisesRegex(Rejected,'split at event'):self.op('step',to=c.CYCLE)
        self.assertEqual(s,self.w.verify());self.op('step',to=c.CYCLE//2);self.op('step',to=c.CYCLE);self.assertEqual(self.w.verify()['stock']['water']['A'],69999)
    def test_crash(self):
        s=self.w.verify();self.w.close();script="from src.m0_v12 import World,command; import sys; w=World(sys.argv[1]);w.execute('coordinator',command('x',0,'step',to=250000000),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.p),phase],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.w=World(self.p)
            if phase=='before':self.assertEqual(s,self.w.verify());self.w.close()
        s=self.w.verify();self.assertEqual(s['civil']['cycles'],1);self.assertEqual(s['natural']['irrigation_out_ng'],9*c.WATER);self.w.execute('coordinator',command('x',0,'step',to=c.CYCLE),1);self.assertEqual(s,self.w.verify())
    def test_recover(self):
        self.op('step',to=c.CYCLE);s=self.w.verify();h=self.w.checkpoint();self.w.db.execute("UPDATE state12 SET state='{}'");p=pathlib.Path(self.d.name)/'recovered.db';self.assertEqual(recover_copy(self.p,p),s);w=World(p)
        try:self.assertEqual(w.checkpoint(),h)
        finally:w.close()
    def test_no_migration(self):
        p=pathlib.Path(self.d.name)/'old.db';OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
    def test_late_invalid_proposal_rolls_back_civil(self):
        before=self.w.verify()
        with self.assertRaises(Rejected):self.op('step',to=c.CYCLE,proposals=[{}])
        self.assertEqual(self.w.verify(),before)
        self.assertEqual(self.w.db.execute('SELECT COUNT(*) FROM journal12').fetchone()[0],0)
    def test_deterministic_independent_world(self):
        r=self.op('step',to=c.CYCLE);s=self.w.verify();h=self.w.checkpoint()
        other=World(pathlib.Path(self.d.name)/'other.db')
        try:
            rr=other.execute('coordinator',command('0',0,'step',to=c.CYCLE),1)
            self.assertEqual(r,rr);self.assertEqual(s,other.verify());self.assertEqual(h,other.checkpoint())
        finally:other.close()
