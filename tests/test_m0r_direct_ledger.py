import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import direct_ledger as e,m0_v18 as b,m0_v19 as r,core_recovery_audit as audit
from src.m0 import Rejected
from tools.experiment_m0r02 import C

def args(n=2,reserve=True):return dict(event_id='x',due=C,priority=2,move=b.movement(amount=n),reserve=reserve)
def seeded():
    s=b.genesis();e.kernel(s,'alice','schedule',args(),b);s['version']=1;return s

class DirectLedger(unittest.TestCase):
    def test_parity(self):
        s=seeded();q=copy.deepcopy(s)
        for actor,op,a in [('alice','schedule',args(3,False)),('admin','permission',dict(subject='alice',kind='water',allow=False)),('alice','cancel',dict(event_id='1:x')),('admin','permission',dict(subject='alice',kind='water',allow=True))]:
            self.assertEqual(e.kernel(s,actor,op,a,b),e.publish(q,actor,op,a,b));self.assertEqual(s,q);s['version']+=1;q['version']+=1
    def test_input_and_reserve(self):
        s=seeded();before=copy.deepcopy(s)
        for actor,a in [('bob',args()),('alice',args(70000)),('alice',dict(args(),due=0)),('alice',dict(args(),priority=True)),('alice',dict(args(),reserve=1)),('alice',dict(args(),move=dict(b.movement(),unit='kg')))]:
            with self.subTest(actor=actor,a=a),self.assertRaises(Rejected):e.publish(s,actor,'schedule',a,b)
            self.assertEqual(s,before)
    def test_cancel_permission(self):
        s=seeded();before=copy.deepcopy(s)
        for actor,op,a in [('bob','cancel',dict(event_id='1:x')),('alice','cancel',dict(event_id='missing')),('alice','permission',dict(subject='bob',kind='water',allow=False)),('admin','permission',dict(subject='bob',kind='water',allow=0)),('admin','permission',dict(subject='unknown',kind='water',allow=True))]:
            with self.subTest(op=op,a=a),self.assertRaises(Rejected):e.publish(s,actor,op,a,b)
            self.assertEqual(s,before)
        e.publish(s,'admin','cancel',dict(event_id='1:x'),b);self.assertFalse(s['pending'])
    def test_pending_budget(self):
        s=b.genesis()
        for i in range(b.MAX_PENDING):
            s['version']=i;e.kernel(s,'alice','schedule',args(1,False),b)
        s['version']=b.MAX_PENDING;before=copy.deepcopy(s)
        with self.assertRaises(Rejected):e.publish(s,'alice','schedule',args(),b)
        self.assertEqual(s,before)
    def test_faults(self):
        real=e.kernel
        for mode in ('raise','stock','boundary','pending','permission','clock','version','receipt','args'):
            s=seeded();before=copy.deepcopy(s);a=args(3);a0=copy.deepcopy(a)
            def fault(st,actor,op,aa,base):
                rec=real(st,actor,op,aa,base)
                if mode=='raise':raise Rejected('injected')
                if mode=='stock':st['stock']['water']['A']+=1
                if mode=='boundary':st['boundary']['water']['in']+=1
                if mode=='pending':st['pending']['1:x']['priority']=99
                if mode=='permission':st['permissions']['bob']=[]
                if mode=='clock':st['tick']+=1
                if mode=='version':st['version']+=1
                if mode=='receipt':rec[0]['status']='BAD'
                if mode=='args':aa['move']['amount']=4
                return rec
            with self.subTest(mode=mode),patch.object(e,'kernel',side_effect=fault),self.assertRaises(Rejected):e.publish(s,'alice','schedule',a,b)
            self.assertEqual(s,before);self.assertEqual(a,a0)
    def test_fault_cancel_and_permission(self):
        real=e.kernel
        for actor,op,a in [('alice','cancel',dict(event_id='1:x')),('admin','permission',dict(subject='alice',kind='water',allow=False))]:
            s=seeded();before=copy.deepcopy(s)
            def fault(st,*aa):
                rec=real(st,*aa);st['permissions']['bob']=[];return rec
            with patch.object(e,'kernel',side_effect=fault),self.assertRaises(Rejected):e.publish(s,actor,op,a,b)
            self.assertEqual(s,before)
    def test_reference_copy_equivalence(self):
        s=seeded();q=copy.deepcopy(s);a=args(3)
        self.assertEqual(e.publish(s,'alice','schedule',a,b),e.publish(q,'alice','schedule',a,b,copy_all=True));self.assertEqual(s,q)
        a['move']['amount']=8;self.assertEqual(s['pending']['2:x']['move']['amount'],3)
    def test_natural_disabled(self):
        s=r.genesis('natural');p=r.command('x',0,'schedule',profile='natural',**args())
        with self.assertRaisesRegex(Rejected,'civilization disabled'):r.apply('alice',p,s)
    def test_world_rollback_retry_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'world.db';w=r.World(path)
            try:
                p=r.command('s',0,'schedule',**args());before=audit.snapshot(w)
                with patch.object(e,'kernel',side_effect=Rejected('injected')),self.assertRaises(Rejected):w.execute('alice',p,1)
                self.assertEqual(audit.snapshot(w),before);rec=w.execute('alice',p,1);self.assertEqual(w.execute('alice',p,1),rec)
                w.execute('admin',r.command('p',1,'permission',subject='alice',kind='water',allow=False),1)
                rec=w.execute('coordinator',r.command('step',2,'step',to=C),1);self.assertEqual(rec['effects'][-1]['status'],'FAILED');w.checkpoint();fp=audit.fingerprints(w)
            finally:w.close()
            w=r.World(path)
            try:self.assertEqual(audit.fingerprints(w),fp)
            finally:w.close()
