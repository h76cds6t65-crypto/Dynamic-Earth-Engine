import io,json,tempfile,unittest,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as rt, local_play as lp, delegation as d, m0_v18 as base
from src.m0 import Rejected
from tools.play_local import Console,run
C=d.CYCLE
BUILD=dict(project_id='p',plot='r3c2',kind='farm')
def plan(pid='d',plot='r3c4',due=C):
    return dict(plan_id=pid,expires=due+2*C,budget=dict(d.zero(),material_g=2,work_slots=2),actions=[dict(due=due,op='build',args=dict(project_id='q',plot=plot,kind='farm'))])
class LocalPlayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'world.db';self.w=rt.World(self.path);self.addCleanup(self.w.close);self.h=lp.LocalHost(self.w);self.c=Console(self.h)
    def login(self,p='alice'):self.h.select(p);self.h.grant()
    def act(self,key,op,args):
        p,t=self.h.preview(key,op,args);self.assertEqual(p,{'status':'READY'});return self.h.confirm(t)
    def send(self,actor,key,op,**args):
        s=self.w.snapshot();return self.w.execute(actor,rt.command(key,s['version'],op,**args),s['generation'])
    def test_manual_and_replay(self):
        self.login();s=self.w.snapshot();p,t=self.h.preview('p','build',BUILD);self.assertEqual(p['status'],'READY');self.assertEqual(self.w.snapshot(),s);r=self.h.confirm(t);self.assertEqual(r['status'],'ACTIVE');self.assertEqual(self.h.confirm(t),r);self.assertEqual(self.w.verify()['version'],1);self.assertEqual(self.h.receipt('p'),r);self.h.advance(C);self.assertEqual(self.h.look()['projects']['p']['status'],'COMPLETE')
    def test_delegation_explicit_host_confirmation(self):
        self.login();cmd='preview d delegate '+json.dumps(plan());self.assertEqual(self.c.command(cmd)['confirmation'],'host confirm');self.assertEqual(self.c.command('confirm d'),lp.deny());self.assertEqual(self.w.snapshot()['delegations'],{});self.assertEqual(self.c.command('host confirm d')['status'],'SCHEDULED');self.assertEqual(self.c.command('host confirm d')['status'],'SCHEDULED');self.assertEqual(self.w.snapshot()['version'],1);self.assertEqual(self.h.advance(2*C)['status'],'REACHED');s=self.w.verify();self.assertEqual(s['land']['projects']['q']['status'],'COMPLETE');self.assertEqual(self.h.look()['plans']['d']['spent']['material_g'],2)
    def test_delegate_revoke(self):
        self.login();self.act('d','delegate',plan());self.assertEqual(self.act('r','revoke_delegate',{'plan_id':'d'})['status'],'REVOKED');self.h.advance(C);self.assertEqual(self.w.verify()['land']['projects'],{})
    def test_cross_principal_denial(self):
        self.login();self.act('p','build',BUILD);self.act('d','delegate',plan());self.login('bob');v=self.h.look();self.assertEqual(v['projects'],{});self.assertEqual(v['plans'],{});self.assertIsNone(self.h.receipt('p'));self.assertIsNone(self.h.receipt('d'));self.assertEqual(self.h.preview('x','revoke_delegate',{'plan_id':'d'}),(lp.deny(),None));self.assertEqual(self.h.preview('x','build',BUILD),(lp.deny(),None))
    def test_grant_expiry_and_rotation(self):
        self.login();_,t=self.h.preview('p','build',BUILD);self.h.advance(C);self.assertEqual(self.h.confirm(t),lp.deny());self.h.grant();_,t=self.h.preview('p','build',BUILD);self.send('admin','rotate','rotate');self.assertEqual(self.h.confirm(t),lp.deny());self.assertEqual(self.w.verify()['land']['projects'],{})
    def test_stale_and_forged_preview(self):
        self.login();_,t=self.h.preview('p','build',BUILD);forged=lp.Ticket(t.payload,t.actor,t.principal,t.grant);self.assertEqual(self.h.confirm(forged),lp.deny());self.send('bob','q','build',village='B',project_id='b',plot='r3c3',kind='farm');self.assertEqual(self.h.confirm(t),lp.deny());self.assertNotIn('p',self.w.verify()['land']['projects'])
    def test_duplicate_key_across_admin_and_person(self):
        self.login();self.act('same','build',BUILD);self.assertEqual(self.h.preview('same','delegate',plan()),(lp.deny(),None));self.act('d','delegate',plan());self.assertEqual(self.h.preview('d','cancel_build',{'project_id':'p'}),(lp.deny(),None));self.assertEqual(self.w.verify()['version'],2)
    def test_duplicate_conflicting_payload(self):
        self.login();self.act('p','build',BUILD);self.assertEqual(self.h.preview('p','build',dict(BUILD,kind='house')),(lp.deny(),None));self.assertEqual(self.w.verify()['version'],1)
    def test_scope_and_observer(self):
        self.login();s=self.w.snapshot();a=self.h.look();self.assertEqual(len(a['cells']),4);self.assertEqual(a['map'].count('?'),97);self.assertEqual(self.h.scope('overview')['cells'],a['cells']);self.assertEqual(self.h.scope('personal')['cells'],[]);_,t=self.h.preview('p','build',BUILD);self.h.mode('observer');self.assertFalse(self.h.look()['can_submit_intents']);self.assertIsNone(self.h.look()['village_resources']);self.assertEqual(self.h.confirm(t),lp.deny());self.h.mode('person');self.assertFalse(self.h.look()['can_submit_intents']);self.assertEqual(self.w.verify(),s)
    def test_observation_noninterference(self):
        self.login();v=self.h.look();self.send('bob','b','build',project_id='hidden',village='B',plot='r3c3',kind='farm');self.assertEqual(self.h.look(),v);self.assertNotIn('version',v);self.assertNotIn('state_hash',v)
    def test_trade_across_roles(self):
        self.login();self.act('o','offer',dict(contract_id='c',buyer='B',grain_g=2,price=3,expiry=4*C));self.login('bob');self.act('a','accept',dict(contract_id='c'));self.login();self.act('d','dispatch',dict(contract_id='c'));self.h.advance(2*C);self.assertEqual(self.h.look()['contracts']['c']['status'],'DELIVERED');self.assertEqual(self.w.verify()['trade']['tokens'],{'A':23,'B':17})
    def test_boundary_and_no_skip(self):
        self.send('alice','e','schedule',event_id='mid',due=C//2,priority=1,move=base.movement());self.login();self.act('d','delegate',plan());self.assertEqual(self.h.advance(C)['status'],'REACHED');s=self.w.verify();self.assertEqual(s['stock']['water'],{'A':69999,'B':30001});self.assertEqual(s['delegations']['d']['actions'][0]['status'],'APPLIED');ticks=[json.loads(r[0])['args']['to'] for r in self.w.db.execute("SELECT payload FROM journal19 WHERE actor='coordinator'")];self.assertEqual(ticks,[C//2,C])
    def test_step_blocked_partial_commit(self):
        self.login();self.act('d','delegate',plan());orig=self.w.execute
        def reject(actor,p,generation):
            if actor=='coordinator' and p['args']['to']==2*C:raise Rejected('injected')
            return orig(actor,p,generation)
        with patch.object(self.w,'execute',side_effect=reject):self.assertEqual(self.h.advance(2*C),{'status':'BLOCKED','tick_ns':C})
        self.assertEqual(self.w.verify()['tick'],C)
    def test_bounded_advance(self):
        with patch.object(lp,'MAX_STEPS',2):self.assertEqual(self.h.advance(3*C),{'status':'PARTIAL','tick_ns':2*C})
        self.assertEqual(self.w.verify()['tick'],2*C)
    def test_reopen_and_idempotency(self):
        self.login();r=self.act('p','build',BUILD);self.w.checkpoint();w=rt.World(self.path);self.addCleanup(w.close);h=lp.LocalHost(w);self.assertIsNone(h.receipt('p'));h.select('alice');self.assertEqual(h.receipt('p'),r);self.assertEqual(h.preview('p','build',BUILD),(lp.deny(),None));h.grant();_,t=h.preview('p','build',BUILD);self.assertEqual(h.confirm(t),r);self.assertEqual(w.verify()['version'],1)
    def test_natural_observer(self):
        w=rt.World(Path(self.tmp.name)/'n.db',profile='natural');self.addCleanup(w.close);h=lp.LocalHost(w)
        with self.assertRaises(Rejected):h.select('alice')
        self.assertEqual(h.advance(C)['status'],'REACHED');self.assertEqual(w.verify()['delegations'],{});self.assertEqual(h.look()['cells'],[])
    def test_console_malformed_and_limits(self):
        self.login();s=self.w.snapshot()
        for q in ['preview x build {','preview x build {"plot":"x","plot":"y"}','preview x step {"to":1}','host advance nope','host advance -1','host select admin','preview x build []','preview x delegate {"principal":"bob"}','x'*9000,'confirm absent']:
            with self.subTest(q=q[:50]):self.assertEqual(self.c.command(q),lp.deny())
        self.assertEqual(self.w.verify(),s)
    def test_script_actual_console(self):
        inp=io.StringIO('host select alice\nhost grant\npreview p build '+json.dumps(BUILD)+'\nconfirm p\nhost advance 250000000\nlook\nhost checkpoint\nquit\n');out=io.StringIO();run(self.w,inp,out);lines=out.getvalue().splitlines();self.assertTrue(any('"status": "ACTIVE"' in x for x in lines));self.assertTrue(any('"status": "COMPLETE"' in x for x in lines));self.assertTrue(any('"status": "SAVED"' in x for x in lines));self.assertEqual(self.w.verify()['land']['projects']['p']['status'],'COMPLETE')
    def test_map_optimization(self):
        for principal in ('alice','bob','observer'):
            self.h.select(principal)
            for scope in ('personal','village','overview'):
                v=self.h.scope(scope);self.assertEqual(lp.map_text(v),lp.map_text(v,reference=True))
