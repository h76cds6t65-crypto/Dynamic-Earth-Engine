import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as r, m0_v18 as b, delegation as d, due_envelope as e, core_recovery_audit as audit
from src.m0 import Rejected
C=d.CYCLE

def plan(key,plot='r3c2',budget=4):
    return dict(plan_id=key,principal='alice',expires=4*C,budget=dict(d.zero(),material_g=budget,work_slots=budget),actions=[dict(due=C,op='build',args=dict(project_id=key,plot=plot,kind='farm'))])
def cmd(s,op,**a):return r.command('test-'+str(s['version']),s['version'],op,profile=s['profile'],**a)
def before_due(*plans):
    s=r.genesis()
    for p in plans:s,_=r.apply('admin',cmd(s,'delegate',**p),s)
    owner={k:v for k,v in s.items() if k!='delegations'}
    q,_=b.apply('coordinator',b.command('step',s['version'],'step',to=C),owner,_owned_irrigation=True,_owned_grain=True,_owned_land=True,_owned_population=True,_owned_coast=True,_owned_step=True,_owned_trade=True,_owned_ledger=True,_owned_direct=True)
    q['delegations']=s['delegations'];return q,d.due_rows(q['delegations'],C)

class DueEnvelope(unittest.TestCase):
    def test_order_conflict(self):
        s,rows=before_due(plan('z'),plan('a'));old=copy.deepcopy(s);q,eff=e.publish(s,rows)
        self.assertEqual([(x['plan_id'],x['status']) for x in eff],[('a','APPLIED'),('z','FAILED')]);self.assertEqual(q['delegations']['z']['spent'],d.zero());self.assertEqual(s,old)
    def test_budget(self):
        s,rows=before_due(plan('a',budget=0));q,eff=e.publish(s,rows);self.assertEqual(eff[0]['reason'],'BUDGET');self.assertEqual(q['land'],s['land']);self.assertEqual(q['delegations']['a']['spent'],d.zero())
    def test_empty(self):
        s=r.genesis('natural');self.assertIs(e.publish(s,[])[0],s)
        with patch.object(e,'reference',side_effect=AssertionError):self.assertEqual(e.publish(s,[]),(s,[]))
    def test_invalid_rows(self):
        s,rows=before_due(plan('a'),plan('z'));old=copy.deepcopy(s)
        for bad in ([],rows[::-1],rows+rows,rows[:1],[(C+1,'a',0),rows[1]]):
            with self.subTest(bad=bad),self.assertRaises(Rejected):e.publish(s,bad)
            self.assertEqual(s,old)
        s['tick']+=1
        with self.assertRaises(Rejected):e.publish(s,rows)
    def test_reference_copy(self):
        s,rows=before_due(plan('a'),plan('z','r3c4'));self.assertEqual(e.publish(s,rows),e.publish(s,rows,copy_all=True))
    def test_faults(self):
        real=d.execute
        for mode in ('stock','tick','generation','version','budget','receipt','other_plan','args','charge','raise'):
            s,rows=before_due(plan('a'),plan('z','r3c4'));old=copy.deepcopy(s)
            def fault(st,key,i,**kw):
                q,eff=real(st,key,i,**kw)
                if mode=='stock':q['stock']['water']['A']+=1
                elif mode=='tick':q['tick']+=1
                elif mode=='generation':q['generation']+=1
                elif mode=='version':q['version']+=1
                elif mode=='budget':q['delegations'][key]['budget']['tokens']=1
                elif mode=='receipt':eff['status']='BAD'
                elif mode=='other_plan':q['delegations']['z']['actions'][0]['status']='REVOKED'
                elif mode=='args':q['delegations'][key]['actions'][i]['args']['project_id']='bad'
                elif mode=='charge':eff['charge']['tokens']=1
                else:raise Rejected('injected')
                return q,eff
            with self.subTest(mode=mode),patch.object(d,'execute',side_effect=fault),self.assertRaises(Rejected):e.publish(s,rows)
            self.assertEqual(s,old)
    def test_second_failure(self):
        s,rows=before_due(plan('a'),plan('z','r3c4'));old=copy.deepcopy(s);real=d.execute
        def fault(st,key,i,**kw):
            if key=='z':raise Rejected('second action')
            return real(st,key,i,**kw)
        with patch.object(d,'execute',side_effect=fault),self.assertRaises(Rejected):e.publish(s,rows)
        self.assertEqual(s,old)
    def test_earlier_receipt_mutation(self):
        s,rows=before_due(plan('a'),plan('z','r3c4'));old=copy.deepcopy(s);real=d.execute;seen=[]
        def fault(st,key,i,**kw):
            q,eff=real(st,key,i,**kw)
            if seen:seen[0]['status']='BAD'
            seen.append(eff);return q,eff
        with patch.object(d,'execute',side_effect=fault),self.assertRaisesRegex(Rejected,'batch receipt'):e.publish(s,rows)
        self.assertEqual(s,old)
    def test_world_rollback_retry_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'w.db';w=r.World(path)
            try:
                for a in (plan('a'),plan('z','r3c4')):w.execute('admin',cmd(w.snapshot(),'delegate',**a),1)
                p=cmd(w.snapshot(),'step',to=C);before=audit.snapshot(w);real=d.execute
                def fault(st,key,i,**kw):
                    if key=='z':raise Rejected('second action')
                    return real(st,key,i,**kw)
                with patch.object(d,'execute',side_effect=fault),self.assertRaises(Rejected):w.execute('coordinator',p,1)
                self.assertEqual(audit.snapshot(w),before);rec=w.execute('coordinator',p,1);self.assertEqual(w.execute('coordinator',p,1),rec);w.checkpoint();fp=audit.fingerprints(w)
            finally:w.close()
            w=r.World(path)
            try:self.assertEqual(audit.fingerprints(w),fp)
            finally:w.close()
