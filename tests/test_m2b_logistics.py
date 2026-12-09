import unittest,tempfile,pathlib,subprocess,sys
from src.m0 import Rejected
from src.m0_v13 import World,command,recover_copy
from src.m0_v12 import World as OldWorld
from src import logistics as l

class Trade(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.d.name)/'world.db';self.w=World(self.p)
    def tearDown(self):self.w.close();self.d.cleanup()
    def op(self,op,actor='coordinator',**a):
        s=self.w.snapshot();return self.w.execute(actor,command(str(s['version']),s['version'],op,**a),s['generation'])
    def offer(self,k='x',q=4,p=3,expiry=l.CYCLE,seller='A',buyer='B',actor='alice'):
        return self.op('offer',actor,contract_id=k,seller=seller,buyer=buyer,grain_g=q,price=p,expiry=expiry)
    def accept(self,k='x'):return self.op('accept','bob',contract_id=k)
    def dispatch(self,k='x'):return self.op('dispatch','alice',contract_id=k)
    def prepare(self,k='x',q=4,p=3):self.offer(k,q,p);self.accept(k);self.dispatch(k)
    def step(self,end):return self.op('step',to=end)
    def state(self):return self.w.verify()
    def rejected(self,regex,f):
        s=self.state()
        with self.assertRaisesRegex(Rejected,regex):f()
        self.assertEqual(s,self.state())
    def test_bilateral_and_delay(self):
        self.offer();self.assertEqual(l.reserved_grain(self.state()['trade'],'A'),4);self.accept();self.assertEqual(l.reserved_tokens(self.state()['trade'],'B'),3);self.dispatch();s=self.state()
        self.assertEqual((s['civil']['villages']['A']['grain_g'],s['civil']['villages']['B']['grain_g'],l.cargo(s['trade'])),(8,4,4));self.assertEqual(s['trade']['tokens'],{'A':20,'B':20});self.step(l.CYCLE);self.assertEqual(l.cargo(self.state()['trade']),4)
        r=self.step(l.TRAVEL);self.assertEqual(r['effects'][1]['status'],'DELIVERED');s=self.state();self.assertEqual(l.cargo(s['trade']),0);self.assertEqual(s['trade']['tokens'],{'A':23,'B':17})
    def test_unauthorized_offer(self):self.rejected('seller authority',lambda:self.offer(actor='bob'))
    def test_unauthorized_accept(self):self.offer();self.rejected('buyer consent',lambda:self.op('accept','alice',contract_id='x'))
    def test_no_dispatch_before_acceptance(self):self.offer();self.rejected('dispatch authority',self.dispatch)
    def test_unauthorized_dispatch(self):self.offer();self.accept();self.rejected('dispatch authority',lambda:self.op('dispatch','bob',contract_id='x'))
    def test_grain_double_reservation(self):self.offer(q=8);self.rejected('unreserved grain',lambda:self.offer('y',q=5))
    def test_token_double_reservation(self):self.offer(p=15);self.accept();self.offer('y',p=6);self.rejected('unreserved tokens',lambda:self.accept('y'))
    def test_expiry_and_skip(self):
        self.offer(expiry=l.CYCLE//2);self.accept();self.rejected('logistics boundary',lambda:self.step(l.CYCLE));self.step(l.CYCLE//2);s=self.state();self.assertEqual(s['trade']['contracts']['x']['status'],'EXPIRED');self.assertEqual(l.reserved_grain(s['trade'],'A'),0);self.assertEqual(l.reserved_tokens(s['trade'],'B'),0);self.rejected('dispatch authority',self.dispatch)
    def test_withdraw(self):self.offer();self.accept();self.op('withdraw','bob',contract_id='x');s=self.state();self.assertEqual(l.reserved_grain(s['trade'],'A'),0);self.assertEqual(l.reserved_tokens(s['trade'],'B'),0)
    def test_cannot_withdraw_in_transit(self):self.prepare();self.rejected('withdraw authority',lambda:self.op('withdraw','bob',contract_id='x'))
    def test_route_capacity(self):self.prepare(q=8);self.offer('y',q=1);self.accept('y');self.rejected('route capacity',lambda:self.dispatch('y'))
    def test_loading_budget(self):
        for k in 'xy':self.prepare(k,q=1,p=1)
        self.offer('z',q=1,p=1);self.accept('z');self.rejected('named labor',lambda:self.dispatch('z'));self.step(l.CYCLE);self.assertLessEqual(self.state()['civil']['villages']['A']['work_ns'],4*l.WORK)
    def test_food_reservation_protected(self):
        self.offer(q=8,expiry=4*l.CYCLE);self.op('sea_level',level_mm=5000)
        for i in range(1,4):self.step(i*l.CYCLE)
        s=self.state();self.assertEqual(s['civil']['villages']['A']['grain_g'],8);self.assertEqual(s['civil']['villages']['A']['shortage_g'],5);self.assertEqual(l.reserved_grain(s['trade'],'A'),8)
    def test_flooded_departure(self):self.offer();self.accept();self.op('sea_level',level_mm=5000);self.rejected('route flooded',self.dispatch)
    def test_flood_hold(self):
        self.prepare();self.op('sea_level',level_mm=5000);self.step(l.CYCLE);self.step(l.TRAVEL);s=self.state();r=s['trade']['contracts']['x'];self.assertEqual((r['status'],r['due'],r['holds']),('HELD',3*l.CYCLE,1));self.assertEqual(l.cargo(s['trade']),4);self.assertEqual(s['trade']['tokens'],{'A':20,'B':20});self.step(3*l.CYCLE);self.assertEqual(self.state()['trade']['contracts']['x']['holds'],2)
    def test_retry_after_recession(self):
        self.prepare();self.op('sea_level',level_mm=5000);self.step(l.CYCLE);self.step(l.TRAVEL);self.op('sea_level',level_mm=0);self.step(3*l.CYCLE);s=self.state();self.assertEqual(s['trade']['contracts']['x']['status'],'DELIVERED');self.assertEqual(s['trade']['tokens'],{'A':23,'B':17})
    def test_arrival_off_civil_boundary(self):
        self.step(l.CYCLE//2);self.offer(expiry=l.CYCLE);self.accept();self.dispatch();self.step(l.CYCLE);self.step(2*l.CYCLE);self.rejected('logistics boundary',lambda:self.step(3*l.CYCLE));self.step(2*l.CYCLE+l.CYCLE//2);self.assertEqual(self.state()['trade']['contracts']['x']['status'],'DELIVERED')
    def test_idempotent_dispatch(self):
        self.offer();self.accept();s=self.state();p=command('dispatch1',s['version'],'dispatch',contract_id='x');r=self.w.execute('alice',p,1);state=self.state();self.assertEqual(r,self.w.execute('alice',p,1));self.assertEqual(state,self.state());self.rejected('idempotency conflict',lambda:self.w.execute('alice',dict(p,args={'contract_id':'y'}),1))
    def test_late_failure_rollback(self):
        self.prepare();self.step(l.CYCLE);self.rejected('fields',lambda:self.op('step',to=l.TRAVEL,proposals=[{}]));self.assertEqual(self.state()['trade']['contracts']['x']['status'],'IN_TRANSIT')
    def test_replay_recovery(self):
        self.prepare();self.step(l.CYCLE);s=self.state();h=self.w.checkpoint();self.w.close();self.w=World(self.p);self.assertEqual(s,self.state());self.assertEqual(h,self.w.checkpoint());dst=pathlib.Path(self.d.name)/'recovered.db';self.assertEqual(s,recover_copy(self.p,dst));self.step(l.TRAVEL)
    def test_crash_delivery(self):
        self.prepare();self.step(l.CYCLE);s=self.state();v=s['version'];self.w.close()
        script="from src.m0_v13 import World,command;import sys; w=World(sys.argv[1]);w.execute('coordinator',command('arrive',int(sys.argv[2]),'step',to=500000000),1,_crash=sys.argv[3])"
        for phase,code in [('before',81),('after',82)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.p),str(v),phase],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.w=World(self.p)
            if phase=='before':self.assertEqual(s,self.state());self.w.close()
        state=self.state();self.assertEqual(state['trade']['contracts']['x']['status'],'DELIVERED');self.w.execute('coordinator',command('arrive',v,'step',to=l.TRAVEL),1);self.assertEqual(state,self.state())
    def test_no_trade_baseline(self):
        old=OldWorld(pathlib.Path(self.d.name)/'old.db')
        from src.m0_v12 import command as oldcmd
        try:
            for i in range(1,9):
                self.step(i*l.CYCLE);old.execute('coordinator',oldcmd(str(i),i-1,'step',to=i*l.CYCLE),1)
            self.assertEqual(self.state()['civil'],old.verify()['civil']);self.assertEqual(self.state()['natural'],old.verify()['natural'])
        finally:old.close()
    def test_old_schema_refused(self):
        p=pathlib.Path(self.d.name)/'old.db';OldWorld(p).close()
        with self.assertRaisesRegex(Rejected,'foreign'):World(p)
    def test_bad_offer_amount(self):self.rejected('offer terms',lambda:self.offer(q=True));self.rejected('offer terms',lambda:self.offer(p=-1))
    def test_malformed_seller(self):self.rejected('seller authority',lambda:self.offer(seller=[]))
    def test_reverse_delivery(self):
        self.offer(seller='B',buyer='A',actor='bob',q=2,p=4);self.op('accept','alice',contract_id='x');self.op('dispatch','bob',contract_id='x');self.step(l.CYCLE);self.step(l.TRAVEL);self.assertEqual(self.state()['trade']['tokens'],{'A':16,'B':24})
    def test_derived_summary_equivalent(self):
        self.offer();self.accept();self.dispatch();self.offer('y',q=1,p=1)
        for end in (0,l.CYCLE,l.TRAVEL):
            if end:self.step(end)
            t=self.state()['trade'];self.assertEqual(l.totals(t),l.reference_totals(t))
    def test_random_summary_equivalent(self):
        import random
        rng=random.Random(20261209)
        for _ in range(100):
            t=l.genesis()
            for i in range(rng.randrange(65)):
                a,b=rng.choice([('A','B'),('B','A')]);t['contracts'][str(i)]=dict(seller=a,buyer=b,grain_g=rng.randrange(1,9),price=rng.randrange(1,21),status=rng.choice(l.LIVE+l.TRANSIT+('DELIVERED','EXPIRED','WITHDRAWN')))
            self.assertEqual(l.totals(t),l.reference_totals(t))
