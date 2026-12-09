import unittest,tempfile,pathlib,subprocess,sys,copy,random
from src import land, m0_v16 as w, m0_v15 as old
from src.m0 import Rejected
C=land.CYCLE
class Construction(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=pathlib.Path(self.tmp.name)/'w.db';self.w=w.World(self.path)
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def op(self,op,actor='coordinator',**a):
        s=self.w.snapshot();return self.w.execute(actor,w.command(str(s['version']),s['version'],op,**a),s['generation'])
    def build(self,id='h',kind='house',plot='r3c4',actor='alice',village='A'):
        return self.op('build',actor,project_id=id,kind=kind,plot=plot,village=village)
    def step(self,i):return self.op('step',to=i*C)
    def s(self):return self.w.snapshot()
    def v(self,k='A'):return self.s()['civil']['villages'][k]
    def summary(self,k='A'):s=self.s();return land.summary(s['land'],s['natural']['sea'])[k]
    def reject(self,f,regex):
        s=self.s()
        with self.assertRaisesRegex(Rejected,regex):f()
        self.assertEqual(s,self.w.verify())
    def test_reserve_not_consumed(self):
        self.build();q=self.summary();self.assertEqual((q['material_stock_g'],q['reserved_g'],q['built_g'],q['housing']),(12,4,0,3))
    def test_completion(self):
        self.build();self.step(1);q=self.summary();self.assertEqual((q['material_stock_g'],q['reserved_g'],q['built_g'],q['housing'],q['work_slots']),(8,0,4,5,4));self.assertEqual(self.s()['land']['projects']['h']['finished'],C)
    def test_wrong_actor(self):self.reject(lambda:self.build(actor='bob'),'authority')
    def test_wrong_plot(self):self.reject(lambda:self.build(plot='r3c5'),'land rights')
    def test_initial_plot(self):self.reject(lambda:self.build(plot='r2c2'),'land rights')
    def test_duplicate_plot(self):self.build();self.reject(lambda:self.build(id='h2'),'occupied')
    def test_duplicate_id(self):self.build();self.reject(lambda:self.build(plot='r3c2'),'id/budget')
    def test_invalid_recipe(self):self.reject(lambda:self.build(kind='road'),'recipe')
    def test_midcycle(self):self.op('step',to=C//2);self.reject(self.build,'boundary')
    def test_flood_start(self):self.op('sea_level',level_mm=5000);self.reject(self.build,'flooded')
    def test_flood_pause_recover(self):
        self.build();self.op('sea_level',level_mm=5000);self.step(1);self.assertEqual(self.summary()['work_slots'],0);self.assertEqual(self.summary()['reserved_g'],4);self.op('sea_level',level_mm=0);self.step(2);self.assertEqual(self.summary()['housing'],5)
    def test_flood_completed(self):
        self.build();self.step(1);self.op('sea_level',level_mm=5000);self.assertEqual(self.summary()['housing'],0);self.assertEqual(self.summary()['built_g'],4);self.op('sea_level',level_mm=0);self.assertEqual(self.summary()['housing'],5)
    def test_cancel_release(self):
        self.build();self.op('cancel_build','alice',project_id='h');self.assertEqual(self.summary()['reserved_g'],0);self.build(id='h2');self.assertEqual(self.summary()['reserved_g'],4)
    def test_expiry_releases(self):
        self.build();self.op('sea_level',level_mm=5000)
        for i in range(1,5):self.step(i)
        self.assertEqual(self.s()['land']['projects']['h']['status'],'EXPIRED');self.assertEqual(self.summary()['reserved_g'],0);self.op('sea_level',level_mm=0);self.build(id='h2');self.assertEqual(self.summary()['reserved_g'],4)
    def test_cancel_authority(self):self.build();self.reject(lambda:self.op('cancel_build','bob',project_id='h'),'authority')
    def test_cancel_complete(self):self.build();self.step(1);self.reject(lambda:self.op('cancel_build','alice',project_id='h'),'state')
    def test_migration_capacity(self):
        def move():return self.op('migrate',village='B',destination='A',count=1,cohort='adult',level=4)
        self.reject(move,'housing');self.build();self.step(1);move();self.assertEqual(self.v()['population'],4)
    def test_birth_overcrowding(self):self.op('birth',village='A',count=2);self.assertEqual(self.v()['population'],5);self.assertEqual(self.summary()['housing'],3)
    def test_trade_and_construction(self):
        self.build('a','farm','r3c2');self.build('b','house','r3c4')
        for k in ('x','y'):
            self.op('offer','alice',contract_id=k,seller='A',buyer='B',grain_g=1,price=1,expiry=C);self.op('accept','bob',contract_id=k);self.op('dispatch','alice',contract_id=k)
        self.step(1);self.assertEqual(self.summary()['work_slots'],4);self.assertEqual(self.v()['loading_slots'],2);self.assertEqual(self.v()['harvest_g'],0);self.assertEqual(self.s()['land']['projects']['b']['work'],2)
        self.op('cancel_build','alice',project_id='b');self.assertEqual(self.summary()['work_slots'],4);self.assertEqual(self.summary()['reserved_g'],0);self.assertEqual(self.summary()['built_g'],2);self.w.verify()
    def test_idempotent(self):
        p=w.command('x',0,'build',project_id='h',village='A',kind='house',plot='r3c4');r=self.w.execute('alice',p,1);self.assertEqual(r,self.w.execute('alice',p,1));self.assertEqual(len(self.s()['land']['projects']),1)
    def test_rollback(self):self.build();self.reject(lambda:self.op('step',to=C,proposals=[{}]),'fields');self.assertEqual(self.summary()['work_slots'],0)
    def test_replay_recovery(self):
        self.build();self.step(1);s=self.w.verify();cp=self.w.checkpoint();self.w.close();self.w=w.World(self.path);self.assertEqual(self.w.verify(),s);self.assertEqual(self.w.checkpoint(),cp);self.assertEqual(w.recover_copy(self.path,self.path.with_name('recovered.db')),s)
    def test_crash_step(self):
        self.build();s=self.w.verify();self.w.close();script="from src.m0_v16 import World,command;import sys;w=World(sys.argv[1]);w.execute('coordinator',command('step',1,'step',to=250000000),1,_crash=sys.argv[2])"
        for phase,code in [('before',81),('after',82)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.path),phase],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.w=w.World(self.path)
            if phase=='before':self.assertEqual(self.w.verify(),s);self.w.close()
        s=self.w.verify();self.w.execute('coordinator',w.command('step',1,'step',to=C),1);self.assertEqual(s,self.w.verify());self.assertEqual(self.summary()['built_g'],4)
    def test_schema(self):
        p=self.path.with_name('old.db');old.World(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):w.World(p)
    def test_registry_tamper(self):
        s=self.s();s['land']['parcels']['r3c4'][0]='B'
        with self.assertRaisesRegex(Rejected,'parcel registry'):w.invariant(s)
    def test_work_tamper(self):
        self.build();self.step(1);s=self.s();s['land']['projects']['h']['work']=3
        with self.assertRaisesRegex(Rejected,'project work'):w.invariant(s)
    def test_no_event_equivalence(self):
        a=old.genesis();b=w.genesis()
        for i in range(1,9):
            a,_=old.apply('coordinator',old.command(str(i),a['version'],'step',to=i*C),a);b,_=w.apply('coordinator',w.command(str(i),b['version'],'step',to=i*C),b);bb=copy.deepcopy(b);bb.pop('land');self.assertEqual(a,bb)
    def test_farm_feedback(self):
        vals=[]
        for build in (False,True):
            s=w.genesis()
            def op(op,actor='coordinator',**a):
                nonlocal s
                s,_=w.apply(actor,w.command(str(s['version']),s['version'],op,**a),s)
            op('birth',village='A',count=4);op('mature',village='A',count=4,cohort='dependent',level=2);op('sea_level',level_mm=5000);op('sea_level',level_mm=0)
            if build:op('build','alice',project_id='f',village='A',plot='r3c2',kind='farm')
            op('step',to=C);self.assertEqual(s['civil']['villages']['A']['harvest_g'],8);op('step',to=2*C);vals.append((s['civil']['villages']['A']['harvest_g'],s['natural']['irrigation_out_ng']))
        self.assertEqual(vals[0][0],16);self.assertEqual(vals[1][0],22);self.assertEqual(vals[1][1]-vals[0][1],12_000_000_000)
class Summary(unittest.TestCase):
    def test_100_seeded(self):
        rng=random.Random(20261209)
        for i in range(100):
            l=land.genesis()
            for j in range(rng.randrange(60)):
                k=rng.choice(['A','B']);kind=rng.choice(list(land.RECIPES));l['projects'][str(j)]={'village':k,'kind':kind,'status':'CANCELLED','work':rng.randrange(land.RECIPES[kind][1]),'plot':'r3c2' if k=='A' else 'r3c3','created':0,'finished':C,'expiry':4*C}
            for k,p in [('A','r3c2'),('B','r3c3')]:
                kind=rng.choice(list(land.RECIPES));st=rng.choice(['ACTIVE','COMPLETE']);l['projects'][k]=dict(village=k,kind=kind,plot=p,status=st,work=land.RECIPES[kind][1] if st=='COMPLETE' else 0,created=0,finished=C if st=='COMPLETE' else None,expiry=4*C)
            sea=rng.sample(list(land.PARCELS),rng.randrange(9));self.assertEqual(land.summary(l,sea),land.reference_summary(l,sea))
if __name__=='__main__':unittest.main()
