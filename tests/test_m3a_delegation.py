import tempfile,unittest,sys,subprocess,copy,random
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as r, m0_v18 as b, delegation as d, road_land as land
from src.m0 import Rejected
C=d.CYCLE

def action(op,due,**args):return dict(op=op,due=due,args=args)
def build(pid='p',plot='r3c2',due=C,kind='farm'):return action('build',due,project_id=pid,plot=plot,kind=kind)
class DelegationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'world.db';self.w=r.World(self.path);self.addCleanup(self.w.close)
    def send(self,actor,key,op,**args):
        s=self.w.snapshot();return self.w.execute(actor,r.command(key,s['version'],op,**args),s['generation'])
    def plan(self,key='plan',p='alice',actions=None,budget=None,expiry=4*C,actor='admin'):
        return self.send(actor,'create-'+key,'delegate',plan_id=key,principal=p,expires=expiry,budget=dict(d.zero(),material_g=4,work_slots=4) if budget is None else budget,actions=[build()] if actions is None else actions)
    def step(self,to):return self.send('coordinator','step-'+str(to),'step',to=to)
    def status(self,key='plan',i=0):return self.w.snapshot()['delegations'][key]['actions'][i]['status']
    def test_build_and_budget(self):
        self.plan();self.assertEqual(self.w.snapshot()['land']['projects'],{});self.step(C);s=self.w.verify();self.assertEqual(s['land']['projects']['p']['status'],'ACTIVE');self.assertEqual(s['delegations']['plan']['spent'],dict(d.zero(),material_g=2,work_slots=2));self.step(2*C);s=self.w.verify();self.assertEqual(s['land']['projects']['p']['status'],'COMPLETE');self.assertEqual(land.summary(s['land'],s['natural']['sea'])['A']['built_g'],2)
    def test_gross_budget_and_no_retry(self):
        self.plan(actions=[build(),build('q','r3c4',2*C)],budget=dict(d.zero(),material_g=2,work_slots=2));self.step(C);self.step(2*C);self.assertEqual(self.status(i=1),'FAILED');self.assertEqual(self.w.snapshot()['delegations']['plan']['actions'][1]['result'],'BUDGET');self.step(3*C);self.assertNotIn('q',self.w.verify()['land']['projects'])
    def test_order_and_owner_conflict(self):
        self.plan('z',actions=[build('z')]);self.plan('a',actions=[build('a')]);e=self.step(C)['effects'];self.assertEqual([x['plan_id'] for x in e if 'plan_id' in x],['a','z']);self.assertEqual(self.status('a'),'APPLIED');self.assertEqual(self.status('z'),'FAILED');self.assertEqual(self.w.verify()['delegations']['z']['spent'],d.zero())
    def test_revoke_before_due(self):
        self.plan();self.send('alice','revoke','revoke_delegate',plan_id='plan');self.step(C);self.assertEqual(self.status(),'REVOKED');self.assertEqual(self.w.verify()['land']['projects'],{})
    def test_revoke_preserves_committed_build(self):
        self.plan(actions=[build(),build('q','r3c4',2*C)]);self.step(C);self.send('alice','rv','revoke_delegate',plan_id='plan');self.step(2*C);s=self.w.verify();self.assertEqual(self.status(i=1),'REVOKED');self.assertEqual(s['land']['projects']['p']['status'],'COMPLETE')
    def test_trade_and_inflight_revocation(self):
        self.plan('seller',actions=[action('offer',C,contract_id='c',buyer='B',grain_g=2,price=3,expiry=4*C)],budget=dict(d.zero(),grain_offer_g=2));self.step(C)
        self.plan('buyer','bob',[action('accept',2*C,contract_id='c')],dict(d.zero(),tokens=3));self.plan('ship',actions=[action('dispatch',2*C,contract_id='c'),build('q','r3c4',3*C)],budget=dict(d.zero(),cargo_g=2,work_slots=3,material_g=2),expiry=5*C);self.step(2*C);self.assertEqual(self.w.snapshot()['trade']['contracts']['c']['status'],'IN_TRANSIT');self.send('alice','rv','revoke_delegate',plan_id='ship');self.step(3*C);self.step(4*C);s=self.w.verify();self.assertEqual(s['trade']['contracts']['c']['status'],'DELIVERED');self.assertEqual(s['trade']['tokens'],{'A':23,'B':17});self.assertEqual(self.status('ship',1),'REVOKED')
    def test_reject_unauthorized_and_malformed(self):
        cases=[dict(actor='alice'),dict(p='observer'),dict(actions=[build(plot='r3c3')]),dict(actions=[action('sea_level',C,level_mm=2)]),dict(actions=[build(due=0)]),dict(expiry=C),dict(actions=[build(due=C+1)]),dict(budget=dict(d.zero(),material_g=True)),dict(actions=[build()]*5),dict(actions=[action('build',C,project_id='p',plot='r3c2',kind='farm',village='A')])]
        for i,a in enumerate(cases):
            with self.subTest(i=i),self.assertRaises(Rejected):self.plan(**a)
        self.assertEqual(self.w.verify()['version'],0)
    def test_foreign_revoke_and_rotation(self):
        self.plan();before=self.w.snapshot()
        with self.assertRaises(Rejected):self.send('bob','bad','revoke_delegate',plan_id='plan')
        self.assertEqual(self.w.verify(),before);self.send('admin','rotate','rotate');self.step(C);self.assertEqual(self.status(),'REVOKED')
    def test_split_and_repeat(self):
        self.plan();before=self.w.snapshot()
        with self.assertRaises(Rejected):self.step(2*C)
        self.assertEqual(self.w.verify(),before);p=r.command('s',before['version'],'step',to=C);x=self.w.execute('coordinator',p,1);self.assertEqual(self.w.execute('coordinator',p,1),x);self.assertEqual(self.w.verify()['version'],2)
    def test_no_event_equivalence(self):
        s=b.genesis();self.assertEqual({k:v for k,v in self.w.snapshot().items() if k!='delegations'},s)
        for i in range(1,9):
            s,_=b.apply('coordinator',b.command('s',s['version'],'step',to=i*C),s);self.step(i*C);self.assertEqual({k:v for k,v in self.w.snapshot().items() if k!='delegations'},s)
    def test_reopen_checkpoint_recover(self):
        self.plan();self.w.checkpoint();w=r.World(self.path);self.addCleanup(w.close);s=w.snapshot();w.execute('coordinator',r.command('s',s['version'],'step',to=C),1);w.checkpoint();expected=w.verify();dst=Path(self.tmp.name)/'copy.db';self.assertEqual(r.recover_copy(self.path,dst),expected);c=r.World(dst);self.addCleanup(c.close);self.assertEqual(c.verify(),expected)
    def test_rollback(self):
        self.plan();before=self.w.snapshot()
        with patch.object(d,'verify',side_effect=Rejected('injected')):
            with self.assertRaises(Rejected):self.step(C)
        self.assertEqual(self.w.verify(),before);self.step(C);self.assertEqual(self.status(),'APPLIED')
    def test_crash_before_after(self):
        self.plan();script="""from src import m0_v19 as r
import sys
w=r.World(sys.argv[1]);s=w.snapshot();w.execute('coordinator',r.command('s',s['version'],'step',to=250000000),s['generation'],_crash=sys.argv[2])"""
        for stage,code,version in [('before',81,1),('after',82,2)]:
            out=subprocess.run([sys.executable,'-c',script,str(self.path),stage]);self.assertEqual(out.returncode,code);self.assertEqual(self.w.verify()['version'],version)
        self.assertEqual(self.status(),'APPLIED')
    def test_schema_and_natural(self):
        old=Path(self.tmp.name)/'old.db';w=b.World(old);w.close()
        with self.assertRaises(Rejected):r.World(old)
        n=r.World(Path(self.tmp.name)/'n.db',profile='natural');self.addCleanup(n.close)
        with self.assertRaises(Rejected):n.execute('admin',r.command('d',0,'delegate',profile='natural',plan_id='p',principal='alice',expires=4*C,budget=d.zero(),actions=[build()]),1)
        n.execute('coordinator',r.command('s',0,'step',profile='natural',to=C),1);self.assertEqual(n.verify()['delegations'],{})
    def test_tamper(self):
        self.plan();self.w.db.execute("UPDATE state19 SET state=replace(state, 'PENDING', 'REVOKED')")
        with self.assertRaises(Rejected):self.w.verify()
    def test_due_order_equivalence(self):
        rng=random.Random(20261209)
        for _ in range(100):
            plans={str(k):{'actions':[{'status':rng.choice(['PENDING','APPLIED','REVOKED']),'due':rng.randrange(1,5)*C} for i in range(4)]} for k in range(32)}
            for end in range(1,5):self.assertEqual(d.due_rows(plans,end*C),d.due_rows(plans,end*C,True))
    def test_owner_equivalent(self):
        self.plan();prior=self.w.snapshot();s={k:v for k,v in prior.items() if k!='delegations'};s,_=b.apply('coordinator',b.command('s',s['version'],'step',to=C),s);s,_=b.apply('alice',b.command('p',s['version'],'build',project_id='p',plot='r3c2',kind='farm',village='A'),s);s['version']-=1;self.step(C);self.assertEqual({k:v for k,v in self.w.verify().items() if k!='delegations'},s)
    def test_outbox(self):
        self.plan();self.step(C);n=r.Inbox(Path(self.tmp.name)/'inbox.db');self.addCleanup(n.close);self.assertEqual(self.w.deliver(n),2);self.assertEqual(n.count(),2);self.assertEqual(self.w.deliver(n),0)
