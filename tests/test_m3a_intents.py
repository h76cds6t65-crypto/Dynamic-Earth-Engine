import copy, tempfile, unittest, subprocess, sys
from pathlib import Path
from unittest.mock import patch
from src import player_intents as pi, player_roles as roles, m0_v18 as rt
from src.m0 import Rejected

class IntentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'world.db';self.w=pi.World(self.path);self.addCleanup(self.w.close)
        self.h=pi.Gateway(self.w);self.a=roles.Session('alice','person');self.b=roles.Session('bob','person');self.ga=self.h.issue(self.a);self.gb=self.h.issue(self.b)
    def owner(self,actor,key,op,**a):
        s=self.w.snapshot();return self.w.execute(actor,rt.command(key,s['version'],op,**a),s['generation'])
    def preview(self,key='p',op='build',session=None,g=None,**a):
        if not a and op=='build':a=dict(project_id='p',plot='r3c2',kind='farm')
        return self.h.preview(session or self.a,g or self.ga,key,op,a)
    def send(self,key,op,session=None,g=None,**a):
        r,t=self.preview(key,op,session,g,**a);self.assertEqual(r,{'status':'READY'});return self.h.submit(session or self.a,g or self.ga,t)
    def test_preview_readonly(self):
        before=self.w.checkpoint();r,t=self.preview();self.assertEqual(r,{'status':'READY'});self.assertEqual(self.w.checkpoint(),before);self.assertEqual(self.w.snapshot()['land']['projects'],{})
        self.assertEqual(self.h.submit(self.a,self.ga,t),dict(key='p',op='build',object_id='p',tick_ns=0,status='ACTIVE'))
        self.assertEqual(self.w.verify()['version'],1)
    def test_build_cancel(self):
        self.send('p','build');self.assertEqual(self.send('cancel','cancel_build',project_id='p')['status'],'CANCELLED');self.assertEqual(self.w.verify()['land']['projects']['p']['status'],'CANCELLED')
    def test_trade_delivery(self):
        self.send('offer','offer',contract_id='c',buyer='B',grain_g=2,price=3,expiry=750_000_000)
        self.assertEqual(self.send('accept','accept',self.b,self.gb,contract_id='c')['status'],'ACCEPTED')
        self.assertEqual(self.send('dispatch','dispatch',contract_id='c')['status'],'IN_TRANSIT')
        self.owner('coordinator','s1','step',to=250_000_000);self.owner('coordinator','s2','step',to=500_000_000)
        self.assertEqual(self.w.verify()['trade']['contracts']['c']['status'],'DELIVERED');self.assertEqual(self.w.snapshot()['trade']['tokens'],{'A':23,'B':17})
    def test_withdraw(self):
        self.send('o','offer',contract_id='c',buyer='B',grain_g=1,price=1,expiry=500_000_000)
        self.assertEqual(self.send('w','withdraw',self.b,self.gb,contract_id='c')['status'],'WITHDRAWN')
    def test_permission_and_fields(self):
        for sess,g,op,args in [(self.a,self.ga,'build',dict(project_id='p',plot='r3c3',kind='farm')),(self.a,self.ga,'build',dict(project_id='p',plot='r3c2',kind='farm',village='A')),(self.a,self.ga,'sea_level',dict(level_mm=10)),(self.b,self.ga,'build',dict(project_id='p',plot='r3c2',kind='farm')),(self.a.select(mode='observer'),self.ga,'build',dict(project_id='p',plot='r3c2',kind='farm')),(self.a,self.ga,'offer',dict(contract_id='c',buyer='B',grain_g=True,price=1,expiry=1))]:
            self.assertEqual(self.h.preview(sess,g,'p',op,args),(pi.deny(),None))
        self.assertEqual(self.w.verify()['version'],0)
    def test_owner_feasibility(self):
        self.send('p','build');self.assertEqual(self.preview('q',project_id='q',plot='r3c2',kind='farm'),(pi.deny(),None))
        self.assertEqual(self.preview('o','offer',contract_id='c',buyer='B',grain_g=99,price=1,expiry=1),(pi.deny(),None))
    def test_repeat_conflict(self):
        _,t=self.preview();r=self.h.submit(self.a,self.ga,t);self.assertEqual(r,self.h.submit(self.a,self.ga,t));self.assertEqual(self.w.verify()['version'],1)
        self.assertEqual(self.preview('p',project_id='other',plot='r3c4',kind='farm'),(pi.deny(),None))
        _,u=self.preview();self.assertEqual(self.h.submit(self.a,self.ga,u),r);self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny())
    def test_stale(self):
        _,t=self.preview();self.owner('bob','b','build',project_id='b',plot='r3c3',village='B',kind='farm');before=self.w.snapshot()
        self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny());self.assertEqual(self.w.verify(),before)
    def test_revoke_expiry_rotate(self):
        _,t=self.preview();self.h.revoke('alice');self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny());self.ga=self.h.issue(self.a)
        _,t=self.preview();self.owner('admin','r','rotate');self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny());self.ga=self.h.issue(self.a)
        _,t=self.preview();self.owner('coordinator','s','step',to=250_000_000);self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny())
    def test_foreign_eviction(self):
        _,t=self.preview();other=pi.Gateway(self.w);g=other.issue(self.a);self.assertEqual(other.submit(self.a,g,t),pi.deny());self.assertEqual(self.h.submit(self.b,self.gb,t),pi.deny())
        for i in range(pi.LIMIT):self.preview(str(i),project_id=str(i),plot='r3c2',kind='farm')
        self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny())
    def test_reopen_duplicate(self):
        r=self.send('p','build');w=pi.World(self.path);self.addCleanup(w.close);h=pi.Gateway(w);g=h.issue(self.a);_,t=h.preview(self.a,g,'p','build',dict(project_id='p',plot='r3c2',kind='farm'))
        self.assertEqual(h.submit(self.a,g,t),r);self.assertEqual(w.verify()['version'],1)
    def test_owner_equivalence_and_namespace(self):
        with self.assertRaises(Rejected):self.owner('alice','player:p','build',project_id='p',plot='r3c2',village='A',kind='farm')
        p=rt.command('player:p',0,'build',project_id='p',plot='r3c2',village='A',kind='farm');expected,_=rt.apply('alice',p,self.w.snapshot());self.send('p','build');self.assertEqual(self.w.verify(),expected)
    def test_rollback_after_write(self):
        _,t=self.preview();before=self.w.snapshot()
        with patch.object(pi,'_public',side_effect=Rejected('injected')):self.assertEqual(self.h.submit(self.a,self.ga,t),pi.deny())
        self.assertEqual(self.w.verify(),before);self.assertEqual(self.w.db.execute('SELECT count(*) FROM outbox18').fetchone()[0],0);self.assertEqual(self.h.submit(self.a,self.ga,t)['status'],'ACTIVE')
    def test_crash_before_after(self):
        script="""from src import player_intents as p, player_roles as r
import sys
w=p.World(sys.argv[1]);h=p.Gateway(w);s=r.Session('alice','person');g=h.issue(s);_,t=h.preview(s,g,'p','build',dict(project_id='p',plot='r3c2',kind='farm'));h.submit(s,g,t,_crash=sys.argv[2])"""
        for stage,code,n in [('before',81,0),('after',82,1)]:
            r=subprocess.run([sys.executable,'-c',script,str(self.path),stage]);self.assertEqual(r.returncode,code);self.assertEqual(self.w.verify()['version'],n)
        self.assertEqual(self.send('p','build')['status'],'ACTIVE');self.assertEqual(self.w.verify()['version'],1)
    def test_target_equivalence(self):
        self.send('p','build');self.send('o','offer',contract_id='c',buyer='B',grain_g=1,price=1,expiry=500_000_000);s=self.w.snapshot()
        for sess,g in [(self.a,self.ga),(self.b,self.gb),(self.a.select(mode='observer'),self.ga)]:
            ref=self.h._authority._targets(s,sess,g)
            for op in pi.FIELDS:
                for target in ('r3c2','r3c3','A','B','p','c','missing'):
                    self.assertEqual(pi.target_allowed(s,sess,g,self.h._authority,op,target),target in ref.get(op,()))
