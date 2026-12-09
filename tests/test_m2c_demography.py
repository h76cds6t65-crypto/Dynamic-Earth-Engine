import unittest, tempfile, pathlib, random, subprocess, sys, copy
from src import demography as d, health as h, m0_v14 as old, m0_v15 as new
from src.m0 import Rejected
C=250_000_000
class WorldTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=pathlib.Path(self.tmp.name)/'world.db';self.w=new.World(self.path)
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def op(self,op,actor='coordinator',**a):
        s=self.w.snapshot();return self.w.execute(actor,new.command(str(s['version']),s['version'],op,**a),s['generation'])
    def v(self,k='A'):return self.w.snapshot()['civil']['villages'][k]
    def step(self,i):return self.op('step',to=i*C)
    def reject(self,f,regex):
        s=self.w.snapshot()
        with self.assertRaisesRegex(Rejected,regex):f()
        self.assertEqual(s,self.w.verify())
    def birth(self,q=1):return self.op('birth',village='A',count=q)
    def test_birth_dependent(self):
        self.birth(2);v=self.v();self.assertEqual(v['population'],5);self.assertEqual(v['dependents'],[0,0,2,0,0]);self.assertEqual(h.capacity(v['health']),6)
    def test_dependent_food(self):
        self.birth(2);self.step(1);v=self.v();self.assertEqual(v['demography']['person_cycles'],5);self.assertEqual(v['demography']['adult_cycles'],3);self.assertEqual(v['consumed_g']+v['shortage_g'],5);self.assertEqual(sum(v['dependents']),2)
    def test_mature(self):
        self.birth();self.op('mature',village='A',count=1,cohort='dependent',level=2);v=self.v();self.assertEqual(v['population'],4);self.assertEqual(d.adults(v),4);self.assertEqual(h.capacity(v['health']),7)
    def test_death(self):
        self.step(1);self.op('death',village='A',count=1,cohort='adult',level=4);v=self.v();self.assertEqual(v['population'],2);self.assertEqual(v['demography']['person_cycles'],3);self.step(2);self.assertEqual(self.v()['demography']['person_cycles'],5);self.w.verify()
    def test_dependent_death(self):
        self.birth();self.op('death',village='A',count=1,cohort='dependent',level=2);self.assertEqual(self.v()['population'],3)
    def test_migration(self):
        self.birth();self.op('migrate',village='A',destination='B',count=1,cohort='dependent',level=2);self.assertEqual(self.v()['population'],3);self.assertEqual(self.v('B')['dependents'][2],1);self.assertEqual(self.v('B')['population'],5);self.w.verify()
    def test_adult_migration_work(self):
        self.step(1);self.op('migrate',village='A',destination='B',count=1,cohort='adult',level=4);self.step(2);self.assertEqual(self.v()['demography']['adult_cycles'],5);self.assertEqual(self.v('B')['demography']['adult_cycles'],9);self.w.verify()
    def test_migration_flood(self):
        self.op('sea_level',level_mm=5000);self.reject(lambda:self.op('migrate',village='A',destination='B',count=1,cohort='adult',level=4),'migration flooded')
    def test_migration_preserves_health(self):
        self.birth();before=[sum(x) for x in zip(d.distribution(self.v()),d.distribution(self.v('B')))];self.op('migrate',village='A',destination='B',count=1,cohort='dependent',level=2);self.assertEqual(before,[sum(x) for x in zip(d.distribution(self.v()),d.distribution(self.v('B')))])
    def test_midcycle(self):
        self.op('step',to=C//2);self.reject(self.birth,'boundary')
    def test_authority(self):self.reject(lambda:self.op('birth',actor='alice',village='A',count=1),'coordinator')
    def test_named_protected(self):self.reject(lambda:self.op('death',village='A',count=1,cohort='named',level=4),'anonymous')
    def test_quantity(self):
        for x in [0,True,-1,10001]:self.reject(lambda:self.birth(x),'village/count')
        self.reject(lambda:self.birth(10000),'capacity')
    def test_cohort_underflow(self):self.reject(lambda:self.op('death',village='A',count=3,cohort='adult',level=4),'insufficient cohort')
    def test_idempotency(self):
        p=new.command('birth',0,'birth',village='A',count=1);r=self.w.execute('coordinator',p,1);self.assertEqual(r,self.w.execute('coordinator',p,1));self.assertEqual(self.v()['population'],4)
    def test_late_rollback(self):
        self.birth();self.reject(lambda:self.op('step',to=C,proposals=[{}]),'fields');self.assertEqual(self.v()['demography']['person_cycles'],0)
    def test_replay(self):
        self.birth();self.step(1);self.op('migrate',village='A',destination='B',count=1,cohort='dependent',level=3);s=self.w.verify();cp=self.w.checkpoint();self.w.close();self.w=new.World(self.path);self.assertEqual(self.w.verify(),s);self.assertEqual(self.w.checkpoint(),cp);self.assertEqual(new.recover_copy(self.path,self.path.with_name('recovery.db')),s)
    def test_crash(self):
        s=self.w.verify();self.w.close();script="from src.m0_v15 import World,command;import sys;w=World(sys.argv[1]);w.execute('coordinator',command('birth',0,'birth',village='A',count=1),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.w=new.World(self.path)
            if phase=='before':self.assertEqual(self.w.verify(),s);self.w.close()
        s=self.w.verify();self.w.execute('coordinator',new.command('birth',0,'birth',village='A',count=1),1);self.assertEqual(self.w.verify(),s)
    def test_schema(self):
        p=self.path.with_name('old.db');old.World(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):new.World(p)
    def test_population_tamper(self):
        s=self.w.snapshot();s['civil']['villages']['A']['demography']['births']=1
        with self.assertRaisesRegex(Rejected,'population ledger'):new.invariant(s)
    def test_no_event_equivalence(self):
        a=old.genesis();b=new.genesis()
        for i in range(1,9):
            a,_=old.apply('coordinator',old.command(str(i),a['version'],'step',to=i*C),a);b,_=new.apply('coordinator',new.command(str(i),b['version'],'step',to=i*C),b)
            bb=copy.deepcopy(b)
            for v in bb['civil']['villages'].values():v.pop('dependents');v.pop('demography')
            self.assertEqual(a,bb)
    def test_trade_after_migration(self):
        self.op('offer','alice',contract_id='x',seller='A',buyer='B',grain_g=1,price=1,expiry=C);self.op('accept','bob',contract_id='x');self.op('dispatch','alice',contract_id='x');self.step(1);self.op('migrate',village='A',destination='B',count=2,cohort='adult',level=4);self.step(2);self.assertEqual(self.w.verify()['trade']['tokens'],{'A':21,'B':19});self.assertEqual(self.v()['population'],1)
class Aggregation(unittest.TestCase):
    def test_100_equivalence(self):
        rng=random.Random(20261209)
        for i in range(100):
            a=[rng.randrange(20) for _ in range(5)];b=[rng.randrange(20) for _ in range(5)];v={'health':{'named_level':rng.randrange(5),'anonymous':a},'dependents':b,'population':sum(a)+sum(b)+1};q=rng.randrange(v['population']+1);self.assertEqual(d.feed(v,q,i),d.reference_feed(v,q,i))
if __name__=='__main__':unittest.main()
