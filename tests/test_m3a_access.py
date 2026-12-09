import copy, tempfile, unittest
from pathlib import Path
from dataclasses import replace
from src import m0_v18 as rt, player_roles as roles, player_access as access
from src.m0 import Rejected

class AccessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.w=rt.World(Path(self.tmp.name)/'a.db');self.addCleanup(self.w.close)
        self.h=access.Authority(self.w);self.a=roles.Session('alice','person');self.b=roles.Session('bob','person')
    def cmd(self,actor,key,op,**args):
        s=self.w.snapshot();return self.w.execute(actor,rt.command(key,s['version'],op,**args),s['generation'])
    def build(self,actor='alice',k='A',plot='r3c2',id='p'):
        return self.cmd(actor,'build-'+id,'build',project_id=id,village=k,plot=plot,kind='farm')
    def offer(self):return self.cmd('alice','offer-c','offer',contract_id='c',seller='A',buyer='B',grain_g=1,price=1,expiry=500_000_000)
    def test_membership_no_office(self):
        self.assertEqual(self.h.capabilities(self.a),{'office':None,'authority_targets':{},'can_submit_intents':False})
        for s,office in [(self.a,'admin'),(self.a.select(mode='observer'),'local-operator'),(roles.Session('observer'),'local-operator')]:
            with self.assertRaises(Rejected):self.h.issue(s,office)
    def test_targets_and_scope(self):
        g=self.h.issue(self.a,'local-operator');x=self.h.capabilities(self.a,g)
        self.assertEqual(x,self.h.capabilities(self.a.select(scope='overview'),g));self.assertFalse(x['can_submit_intents'])
        self.assertTrue(self.h.permits(self.a,g,'build','r3c2'));self.assertFalse(self.h.permits(self.a,g,'build','r3c3'))
        self.assertTrue(self.h.permits(self.a,g,'offer','B'));self.assertFalse(self.h.permits(self.a,g,'sea_level','B'))
    def test_grant_context(self):
        g=self.h.issue(self.a,'local-operator')
        for s,grant in [(self.b,g),(self.a.select(mode='observer'),g),(self.a,replace(g))]:self.assertFalse(self.h.permits(s,grant,'build','r3c2'))
        other=rt.World(Path(self.tmp.name)/'b.db');self.addCleanup(other.close)
        self.assertFalse(access.Authority(other).permits(self.a,g,'build','r3c2'))
    def test_reissue_revoke(self):
        g=self.h.issue(self.a,'local-operator');g2=self.h.issue(self.a,'local-operator')
        self.assertFalse(self.h.permits(self.a,g,'build','r3c2'));self.assertTrue(self.h.permits(self.a,g2,'build','r3c2'))
        self.h.revoke('alice');self.assertFalse(self.h.permits(self.a,g2,'build','r3c2'))
    def test_expiry(self):
        g=self.h.issue(self.a,'local-operator');self.cmd('coordinator','s','step',to=access.WINDOW)
        self.assertFalse(self.h.permits(self.a,g,'build','r3c2'))
    def test_rotate(self):
        g=self.h.issue(self.a,'local-operator');self.cmd('admin','rotate','rotate');self.assertFalse(self.h.permits(self.a,g,'build','r3c2'))
    def test_project_knowledge(self):
        self.build();self.build('bob','B','r3c3','q')
        self.assertEqual(set(self.h.object(self.a,'project','p')),set(access.PROJECT_FIELDS))
        for k in ['q','absent']:self.assertIsNone(self.h.object(self.a,'project',k))
        self.assertIsNone(self.h.object(self.a.select(mode='observer'),'project','p'))
    def test_contract_knowledge_and_authority(self):
        self.offer();a=self.h.issue(self.a,'local-operator');b=self.h.issue(self.b,'local-operator')
        self.assertEqual(set(self.h.object(self.a,'contract','c')),set(access.CONTRACT_FIELDS));self.assertEqual(self.h.object(self.a,'contract','c'),self.h.object(self.b,'contract','c'))
        self.assertTrue(self.h.permits(self.b,b,'accept','c'));self.assertFalse(self.h.permits(self.a,a,'accept','c'));self.assertTrue(self.h.permits(self.a,a,'dispatch','c'));self.assertFalse(self.h.permits(self.b,b,'dispatch','c'))
    def test_receipt_sanitized(self):
        self.build();self.build('bob','B','r3c3','q');self.offer()
        self.assertEqual(self.h.receipt(self.a,'build-p'),dict(key='build-p',op='build',object_id='p',tick_ns=0,status='ACTIVE'))
        self.assertIsNone(self.h.receipt(self.a,'build-q'));self.assertIsNone(self.h.receipt(self.b,'offer-c'));self.assertIsNone(self.h.receipt(self.a.select(mode='observer'),'build-p'))
        self.assertEqual(self.h.receipt(self.a,'offer-c')['status'],'OFFERED')
    def test_receipt_non_game_op(self):
        self.cmd('alice','schedule','schedule',event_id='x',due=1,priority=0,move=rt.movement());self.assertIsNone(self.h.receipt(self.a,'schedule'))
    def test_hidden_counterfactual(self):
        self.build();self.build('bob','B','r3c3','q');s=self.w.snapshot();t=copy.deepcopy(s);t['land']['projects']['q']['work']=999;t['version']+=999
        self.assertEqual(access.detail(s,self.a,'project','p'),access.detail(t,self.a,'project','p'));self.assertIsNone(access.detail(t,self.a,'project','q'))
        g=self.h.issue(self.a,'local-operator');self.assertEqual(self.h._targets(s,self.a,g),self.h._targets(t,self.a,g))
    def test_no_mutation_and_reference(self):
        self.build();self.offer();s=self.w.snapshot();before=self.w.checkpoint();g=self.h.issue(self.a,'local-operator')
        for sess in [self.a,self.b,roles.Session('observer')]:
            for kind,key in [('project','p'),('contract','c'),('project','no')]:self.assertEqual(access.detail(s,sess,kind,key),access.detail(s,sess,kind,key,reference=True))
        p=self.h.object(self.a,'project','p');p['work']=100;self.assertEqual(self.h.object(self.a,'project','p')['work'],0)
        self.h.capabilities(self.a,g);self.h.receipt(self.a,'build-p');self.assertEqual(self.w.verify(),s);self.assertEqual(self.w.checkpoint(),before)
    def test_natural_and_malformed(self):
        n=rt.World(Path(self.tmp.name)/'n.db',profile='natural');self.addCleanup(n.close);h=access.Authority(n)
        with self.assertRaises(Rejected):h.issue(self.a,'local-operator')
        self.assertIsNone(h.object(self.a,'project','p'));self.assertIsNone(h.receipt(self.a,'p'))
        for x in [[],None,True,'','x'*81]:self.assertIsNone(self.h.object(self.a,'project',x));self.assertFalse(self.h.permits(self.a,None,'build',x))
        self.assertEqual(access.public_denial(),{'status':'UNAVAILABLE'})
