import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import ledger_envelope as e,coupling as c,m0_v18 as b,m0_v19 as r,core_recovery_audit as audit
from src.m0 import Rejected
from tools.experiment_m0r02 import C,transfer,boundary

def scheduled(*amounts):
    s=b.genesis()
    for i,n in enumerate(amounts):
        s,_=b.apply('alice',b.command(str(i),i,'schedule',event_id=str(i),due=C,priority=i,move=b.movement(amount=n),reserve=True),s)
    return s

def due(s):return sorted(s['pending'].items(),key=lambda kv:(kv[1]['due'],kv[1]['priority'],kv[1]['seq']))

class LedgerEnvelope(unittest.TestCase):
    def test_parity_legacy(self):
        s=scheduled(2,3);q=copy.deepcopy(s);ps=[transfer('w'),transfer('g','grain',8,after=['w'])]
        a=c.apply_flux(s,ps,C,b.REGISTRY,b.ACCOUNTS,b.FRAME,b.MAX)+e.settle_kernel(s,due(s),b)
        self.assertEqual(a,e.publish(q,ps,due(q),C,b,has_proposals=True));self.assertEqual(s,q)
    def test_boundary(self):
        s=b.genesis();rec=e.publish(s,[boundary('in','input','A',70000,20),boundary('out','output','B',30000,8)],[],C,b,has_proposals=True)
        self.assertEqual(s['boundary']['water'],{'in':5,'out':2});self.assertEqual(len(rec),2)
    def test_revoked_due(self):
        s=scheduled(2);s['permissions']['alice']=[];rec=e.publish(s,None,due(s),C,b,has_proposals=False)
        self.assertEqual(rec[0]['status'],'FAILED');self.assertEqual(rec[0]['reason'],'authorization');self.assertEqual(s['stock']['water']['A'],70000);self.assertFalse(s['pending'])
    def test_reservation_rollback(self):
        s=scheduled(69999);before=copy.deepcopy(s)
        with self.assertRaises(Rejected):e.publish(s,[transfer('x')],due(s),C,b,has_proposals=True)
        self.assertEqual(s,before)
    def test_proposal_faults(self):
        real=c.apply_flux
        for mode in ('raise','stock','receipt','pending','permission'):
            s=scheduled(2);before=copy.deepcopy(s)
            def fault(st,*args,**kw):
                rec=real(st,*args,**kw)
                if mode=='raise':raise Rejected('injected')
                if mode=='stock':st['stock']['water']['A']+=1;st['stock']['water']['B']-=1
                if mode=='receipt':rec[0]['delta']['A']=-9
                if mode=='pending':st['pending'][next(iter(st['pending']))]['priority']=99
                if mode=='permission':st['permissions']['bob']=[]
                return rec
            with self.subTest(mode=mode),patch.object(c,'apply_flux',side_effect=fault),self.assertRaises(Rejected):e.publish(s,[transfer('w')],due(s),C,b,has_proposals=True)
            self.assertEqual(s,before)
    def test_second_due_fault(self):
        s=scheduled(2,3);before=copy.deepcopy(s);real=e.settle_kernel
        def fault(st,rows,base):
            real(st,rows[:1],base);raise Rejected('second transfer fault')
        with patch.object(e,'settle_kernel',side_effect=fault),self.assertRaises(Rejected):e.publish(s,[transfer('x')],due(s),C,b,has_proposals=True)
        self.assertEqual(s,before)
    def test_bad_due_receipt(self):
        s=scheduled(2,3);before=copy.deepcopy(s);real=e.settle_kernel
        def fault(*a):return list(reversed(real(*a)))
        with patch.object(e,'settle_kernel',side_effect=fault),self.assertRaises(Rejected):e.publish(s,None,due(s),C,b,has_proposals=False)
        self.assertEqual(s,before)
    def test_empty_fast_and_invalid(self):
        s=b.genesis();before=copy.deepcopy(s)
        with patch.object(e,'stage',side_effect=AssertionError):self.assertEqual(e.publish(s,None,[],C,b,has_proposals=False),[])
        self.assertEqual(e.publish(s,None,[],C,b,has_proposals=False,fast=False),[])
        for bad in (None,[],{}):
            with self.assertRaises(Rejected):e.publish(s,bad,[],C,b,has_proposals=True)
        self.assertEqual(s,before)
    def test_world_fault_retry_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'world.db';w=r.World(path)
            try:
                cmd=r.command('s',0,'schedule',event_id='x',due=C,priority=0,move=b.movement(amount=2),reserve=True);w.execute('alice',cmd,1)
                p=r.command('step',1,'step',to=C,proposals=[transfer('w')]);before=audit.snapshot(w)
                with patch.object(e,'settle_kernel',side_effect=Rejected('injected')),self.assertRaises(Rejected):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before)
                receipt=w.execute('coordinator',p,1);self.assertEqual(w.execute('coordinator',p,1),receipt);w.checkpoint();s=w.verify();self.assertEqual(s['stock']['water']['A'],69988);fp=audit.fingerprints(w)
            finally:w.close()
            w=r.World(path)
            try:self.assertEqual(audit.fingerprints(w),fp)
            finally:w.close()
