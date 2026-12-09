import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import trade_envelope as e,road_logistics as t,m0_v19 as r,m0_v18 as old,core_recovery_audit as audit
from src.m0 import Rejected
from tools.experiment_m0r04 import sequence,C


def offer(k='a',q=1,p=2):return dict(contract_id=k,seller='A',buyer='B',grain_g=q,price=p,expiry=4*C)
def accepted(k='a'):
    s=r.genesis();e.action(s,'alice','offer',offer(k));e.action(s,'bob','accept',dict(contract_id=k));return s

def shipped():
    s=r.genesis()
    for k in ('b','a'):
        e.action(s,'alice','offer',offer(k));e.action(s,'bob','accept',dict(contract_id=k));e.action(s,'alice','dispatch',dict(contract_id=k))
    return s

class TradeEnvelope(unittest.TestCase):
    def test_action_and_deadline_parity(self):
        a=r.genesis();b=copy.deepcopy(a)
        for actor,op,args in [('alice','offer',offer()),('bob','accept',dict(contract_id='a')),('alice','dispatch',dict(contract_id='a'))]:
            self.assertEqual(t.action(a,actor,op,args,owned_grain=True),e.action(b,actor,op,args));self.assertEqual(a,b)
        for end in (C,2*C):
            self.assertEqual(t.settle_due(a,end,owned_grain=True),e.settle_due(b,end));self.assertEqual(a,b)
    def test_withdraw_expire(self):
        s=r.genesis();e.action(s,'alice','offer',offer('a'));e.action(s,'alice','offer',offer('b'));e.action(s,'bob','withdraw',dict(contract_id='b'))
        self.assertEqual([x['status'] for x in e.settle_due(s,4*C)],['EXPIRED']);self.assertEqual(s['trade']['contracts']['b']['status'],'WITHDRAWN')
    def test_multi_delivery(self):
        s=shipped();rec=e.settle_due(s,2*C);self.assertEqual([x['contract_id'] for x in rec],['a','b']);self.assertEqual(s['trade']['tokens'],{'A':24,'B':16});self.assertEqual(t.cargo(s['trade']),0)
    def test_action_faults_no_partial(self):
        real=t.action
        for mode in ('exception','tokens','grain','terms','receipt','other'):
            s=accepted();before=copy.deepcopy(s)
            def fault(st,*args,**kw):
                rec=real(st,*args,**kw)
                if mode=='exception':raise Rejected('injected')
                if mode=='tokens':st['trade']['tokens']['A']+=1;st['trade']['tokens']['B']-=1
                if mode=='grain':st['civil']['villages']['B']['grain_g']+=1
                if mode=='terms':st['trade']['contracts']['a']['expiry']+=1
                if mode=='receipt':rec['price']+=1
                if mode=='other':st['trade']['contracts']['extra']=dict(st['trade']['contracts']['a'])
                return rec
            with self.subTest(mode=mode),patch.object(t,'action',side_effect=fault),self.assertRaises(Rejected):e.action(s,'alice','dispatch',dict(contract_id='a'))
            self.assertEqual(s,before)
    def test_multi_fault_no_partial(self):
        from src import civ_grain
        s=shipped();before=copy.deepcopy(s);real=civ_grain.adjust;calls=[]
        def fault(*a,**kw):
            result=real(*a,**kw);calls.append(1)
            if len(calls)==2:raise Rejected('second delivery fault')
            return result
        with patch.object(civ_grain,'adjust',side_effect=fault),self.assertRaises(Rejected):e.settle_due(s,2*C)
        self.assertEqual(s,before);self.assertEqual(len(calls),2)
    def test_settlement_receipt_and_token_fault(self):
        real=t.settle_due
        for mode in ('receipt','token'):
            s=shipped();before=copy.deepcopy(s)
            def fault(st,*a,**kw):
                rec=real(st,*a,**kw)
                if mode=='receipt':rec.reverse()
                else:st['trade']['tokens']['A']+=1;st['trade']['tokens']['B']-=1
                return rec
            with self.subTest(mode=mode),patch.object(t,'settle_due',side_effect=fault),self.assertRaises(Rejected):e.settle_due(s,2*C)
            self.assertEqual(s,before)
    def test_fast_no_due(self):
        s=shipped();b=copy.deepcopy(s)
        with patch.object(t,'settle_due',side_effect=AssertionError):self.assertEqual(e.settle_due(s,C),[])
        self.assertEqual(e.settle_due(b,C,fast=False),[]);self.assertEqual(s,b)
    def test_world_fault_retry(self):
        with tempfile.TemporaryDirectory() as d:
            w=r.World(Path(d)/'w.db');cmds=sequence('hold');real=t.settle_due
            try:
                for cmd in cmds[:-1]:w.execute(*cmd)
                before=audit.snapshot(w)
                def fault(st,*a,**kw):
                    rec=real(st,*a,**kw);rec[0]['price']+=1;return rec
                with patch.object(t,'settle_due',side_effect=fault),self.assertRaises(Rejected):w.execute(*cmds[-1])
                self.assertEqual(audit.snapshot(w),before);rec=w.execute(*cmds[-1]);self.assertEqual(w.execute(*cmds[-1]),rec);w.checkpoint();self.assertEqual(w.verify()['trade']['contracts']['x']['status'],'DELIVERED')
            finally:w.close()
    def test_legacy_default(self):
        with patch.object(e,'action',side_effect=AssertionError),patch.object(e,'settle_due',side_effect=AssertionError):
            s=old.genesis();s,_=old.apply('alice',old.command('offer',0,'offer',**offer()),s);s,_=old.apply('coordinator',old.command('step',1,'step',to=C),s)
        self.assertEqual(s['trade']['contracts']['a']['status'],'OFFERED')
if __name__=='__main__':unittest.main()
