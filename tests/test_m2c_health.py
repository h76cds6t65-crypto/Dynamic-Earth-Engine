import unittest,tempfile,pathlib,random,subprocess,sys
from src import health as h,logistics as l
from src.m0 import Rejected
from src.m0_v14 import World,command,recover_copy,invariant
from src.m0_v13 import World as OldWorld

class Cohorts(unittest.TestCase):
    def test_initial_named_subset(self):
        self.assertEqual(h.distribution(h.initial(7)),[0,0,0,0,7]);self.assertEqual(h.capacity(h.initial(7)),14)
    def test_starvation_floor(self):
        a=h.initial(4)
        for i in range(8):a,_=h.feed(a,0,i)
        self.assertEqual(h.distribution(a),[4,0,0,0,0]);self.assertEqual(h.capacity(a),0)
    def test_recovery_cap(self):
        a={'named_level':0,'anonymous':[3,0,0,0,0]}
        for i in range(8):a,_=h.feed(a,4,i)
        self.assertEqual(a,h.initial(4))
    def test_need_priority(self):
        a={'named_level':4,'anonymous':[1,0,0,0,1]};b,f=h.feed(a,1,0)
        self.assertFalse(f);self.assertEqual(b,{'named_level':3,'anonymous':[0,1,0,1,0]})
    def test_tie_rotation(self):
        self.assertTrue(h.feed(h.initial(4),1,0)[1]);self.assertFalse(h.feed(h.initial(4),1,1)[1])
    def test_invalid_counts(self):
        for a in ([1,0,0,0,True],[-1,0,0,0,4],[0,0,0,0,4]):
            with self.assertRaises(Rejected):h.verify({'named_level':4,'anonymous':a},4)
    def test_invalid_feeding(self):
        for n in (-1,5,True):
            with self.assertRaises(Rejected):h.feed(h.initial(4),n,0)
    def test_100_equivalence(self):
        rng=random.Random(20261209)
        for i in range(100):
            a={'named_level':rng.randrange(5),'anonymous':[rng.randrange(30) for _ in range(5)]};n=rng.randrange(sum(a['anonymous'])+2)
            self.assertEqual(h.feed(a,n,i),h.expanded_reference(a,n,i))
    def test_large_cohort(self):
        a={'named_level':2,'anonymous':[2000,2000,2000,2000,1999]}
        self.assertEqual(h.feed(a,5271,1),h.expanded_reference(a,5271,1));self.assertEqual(sum(h.distribution(a)),10000)

class HealthWorld(unittest.TestCase):
    def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.d.name)/'world.db';self.w=World(self.p)
    def tearDown(self):self.w.close();self.d.cleanup()
    def op(self,op,actor='coordinator',**a):
        s=self.w.snapshot();return self.w.execute(actor,command(str(s['version']),s['version'],op,**a),s['generation'])
    def step(self,i):return self.op('step',to=i*l.CYCLE)
    def state(self):return self.w.verify()
    def village(self,k):return self.state()['civil']['villages'][k]
    def rejected(self,regex,f):
        s=self.state()
        with self.assertRaisesRegex(Rejected,regex):f()
        self.assertEqual(self.state(),s)
    def offer(self,k='x',q=1,seller='A',buyer='B'):
        self.op('offer',l.ACTORS[seller],contract_id=k,seller=seller,buyer=buyer,grain_g=q,price=1,expiry=self.w.snapshot()['tick']+l.CYCLE)
        self.op('accept',l.ACTORS[buyer],contract_id=k)
    def test_initial_population(self):
        v=self.state()['civil']['villages'];self.assertEqual(sum(x['population'] for x in v.values()),7);self.assertEqual(sum(sum(h.distribution(x['health'])) for x in v.values()),7)
    def test_baseline_feedback(self):
        for i in range(1,9):self.step(i)
        a,b=(self.village(k) for k in 'AB');self.assertEqual((a['shortage_g'],b['shortage_g']),(5,18));self.assertEqual(h.capacity(b['health']),1)
    def test_flood_floor(self):
        self.op('sea_level',level_mm=5000)
        for i in range(1,9):self.step(i)
        self.assertEqual(h.capacity(self.village('A')['health']),0);self.assertEqual(h.capacity(self.village('B')['health']),0);self.assertEqual(self.village('B')['population'],4)
    def test_recession_recovery(self):
        self.op('sea_level',level_mm=5000)
        for i in range(1,4):self.step(i)
        self.assertEqual(h.capacity(self.village('B')['health']),4);self.op('sea_level',level_mm=0);r=self.step(4);row=r['effects'][-1]['villages']['B'];self.assertEqual((row['capacity_slots'],row['harvest_g']),(4,4));self.assertEqual(h.capacity(self.village('B')['health']),8)
        r=self.step(5);self.assertEqual(r['effects'][-1]['villages']['B']['harvest_g'],8)
    def test_health_loading_budget(self):
        self.op('sea_level',level_mm=5000)
        for i in range(1,4):self.step(i)
        # B is weakened and has no stock; use direct invariant to verify health guard after legal receipt of cargo below.
        self.assertEqual(h.named_capacity(self.village('B')['health']),1)
        self.op('sea_level',level_mm=0)
        # A has 3g and can ship while B is weak; actual loading-limit test in next test.
        self.offer();self.op('dispatch','alice',contract_id='x');self.step(4);self.step(5);self.assertEqual(self.state()['trade']['contracts']['x']['status'],'DELIVERED')
    def test_health_guard_on_reserved_food(self):
        # Reserve B's entire food without dispatch; hunger reduces its named labor while stock remains.
        for k in ('x','y'):
            self.op('offer','bob',contract_id=k,seller='B',buyer='A',grain_g=2,price=1,expiry=4*l.CYCLE);self.op('accept','alice',contract_id=k)
        self.op('sea_level',level_mm=5000);self.step(1);self.step(2);self.step(3);self.op('sea_level',level_mm=0)
        self.assertEqual(h.named_capacity(self.village('B')['health']),1)
        self.op('dispatch','bob',contract_id='x')
        # A distinct accepted contract has reserved food and tokens, but no remaining loading slots.
        self.rejected('health named labor',lambda:self.op('dispatch','bob',contract_id='y'));self.step(4)
        self.assertEqual(self.village('B')['loading_slots'],1)
    def test_joint_labor(self):
        self.offer();self.op('dispatch','alice',contract_id='x');self.step(1);v=self.village('A');self.assertLessEqual(v['work_ns']//l.WORK+v['loading_slots'],v['capacity_slots'])
    def test_trade_payment_conserved(self):
        self.offer(q=4);self.op('dispatch','alice',contract_id='x');self.step(1);self.step(2);s=self.state();self.assertEqual(s['trade']['tokens'],{'A':21,'B':19});self.assertEqual(l.cargo(s['trade']),0)
    def test_no_midcycle_health(self):
        self.op('step',to=l.CYCLE//2);self.assertEqual(self.village('A')['health'],h.initial(3));self.assertEqual(self.village('A')['capacity_slots'],0)
    def test_late_failure_rollback(self):
        self.rejected('fields',lambda:self.op('step',to=l.CYCLE,proposals=[{}]));self.assertEqual(self.village('A')['health'],h.initial(3))
    def test_replay_recovery(self):
        self.step(1);s=self.state();check=self.w.checkpoint();self.w.close();self.w=World(self.p);self.assertEqual(self.state(),s);self.assertEqual(self.w.checkpoint(),check);self.assertEqual(recover_copy(self.p,pathlib.Path(self.d.name)/'recover.db'),s)
    def test_crash(self):
        s=self.state();self.w.close();script="from src.m0_v14 import World,command;import sys;w=World(sys.argv[1]);w.execute('coordinator',command('x',0,'step',to=250000000),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.p),phase],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.w=World(self.p)
            if phase=='before':self.assertEqual(self.state(),s);self.w.close()
        s=self.state();self.w.execute('coordinator',command('x',0,'step',to=l.CYCLE),1);self.assertEqual(self.state(),s)
    def test_old_schema_refused(self):
        p=pathlib.Path(self.d.name)/'old.db';OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
    def test_population_tamper(self):
        s=self.state();s['civil']['villages']['A']['health']['anonymous'][4]+=1
        with self.assertRaisesRegex(Rejected,'anonymous population'):invariant(s)
    def test_capacity_tamper(self):
        self.step(1);s=self.state();s['civil']['villages']['A']['capacity_slots']=0
        with self.assertRaisesRegex(Rejected,'health labor ledger'):invariant(s)
