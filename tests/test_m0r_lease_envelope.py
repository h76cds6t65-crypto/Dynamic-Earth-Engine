import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as r, delegation as d, lease_envelope as e, core_recovery_audit as audit
from src.m0 import Rejected, MAX
C=d.CYCLE

def args(key='p',principal='alice'):
    return dict(plan_id=key,principal=principal,expires=4*C,budget=dict(d.zero(),material_g=4,work_slots=4),actions=[dict(due=C,op='build',args=dict(project_id=key,plot='r3c2',kind='farm'))])
def cmd(s,op,**a):return r.command('test-'+str(s['version']),s['version'],op,profile=s['profile'],**a)
def seeded():
    s=r.genesis()
    for key in ('z','a'):s,_=e.publish(s,'admin',cmd(s,'delegate',**args(key)))
    return s

class LeaseEnvelope(unittest.TestCase):
    def test_parity(self):
        s=r.genesis()
        for actor,op,a in [('admin','delegate',args()),('alice','revoke_delegate',dict(plan_id='p')),('alice','revoke_delegate',dict(plan_id='p')),('admin','rotate',{})]:
            p=cmd(s,op,**a);self.assertEqual(e.publish(s,actor,p),e.kernel(copy.deepcopy(s),actor,copy.deepcopy(p)));s,_=e.publish(s,actor,p)
    def test_rotation_order(self):
        s=seeded();before=copy.deepcopy(s);q,eff=e.publish(s,'admin',cmd(s,'rotate'));self.assertEqual([x['plan_id'] for x in eff],['a','z']);self.assertEqual(q['generation'],2);self.assertEqual(q['version'],3);self.assertEqual(s,before);self.assertTrue(all(x['actions'][0]['status']=='REVOKED' for x in q['delegations'].values()))
    def test_terminal_preserved(self):
        s=seeded();s,_=r.apply('coordinator',cmd(s,'step',to=C),s);before=copy.deepcopy(s['delegations']);q,eff=e.publish(s,'admin',cmd(s,'rotate'));self.assertEqual(eff,[]);self.assertEqual(q['delegations'],before)
    def test_invalid(self):
        s=seeded();before=copy.deepcopy(s)
        for actor,op,a in [('alice','delegate',args('q')),('admin','delegate',args('a')),('bob','revoke_delegate',dict(plan_id='a')),('admin','revoke_delegate',dict(plan_id='missing')),('alice','rotate',{}),('admin','rotate',dict(extra=1)),('admin','delegate',dict(args('q'),expires=C))]:
            with self.subTest(op=op,a=a),self.assertRaises(Rejected):e.publish(s,actor,cmd(s,op,**a))
            self.assertEqual(s,before)
    def test_limits_and_natural(self):
        s=r.genesis();s['generation']=MAX
        with self.assertRaises(Rejected):e.publish(s,'admin',cmd(s,'rotate'))
        s=r.genesis('natural');q,eff=e.publish(s,'admin',cmd(s,'rotate'));self.assertEqual((q['generation'],eff),(2,[]))
        with self.assertRaises(Rejected):e.publish(s,'admin',cmd(s,'delegate',**args()))
        s=r.genesis()
        for i in range(d.LIMIT):s,_=e.publish(s,'admin',cmd(s,'delegate',**args('p'+str(i))))
        with self.assertRaises(Rejected):e.publish(s,'admin',cmd(s,'delegate',**args('extra')))
    def test_faults(self):
        real=e.kernel
        for mode in ('stock','clock','generation','version','budget','receipt','other_plan','args','raise'):
            s=seeded();before=copy.deepcopy(s);p=cmd(s,'delegate',**args('q'));p0=copy.deepcopy(p)
            def fault(st,actor,pp):
                q,eff=real(st,actor,pp)
                if mode=='stock':q['stock']['water']['A']+=1
                elif mode=='clock':q['tick']+=1
                elif mode=='generation':q['generation']+=1
                elif mode=='version':q['version']+=1
                elif mode=='budget':q['delegations']['q']['budget']['tokens']=1
                elif mode=='receipt':eff[0]['status']='BAD'
                elif mode=='other_plan':q['delegations']['a']['actions'][0]['status']='REVOKED'
                elif mode=='args':q['delegations']['q']['actions'][0]['args']['project_id']='bad'
                else:raise Rejected('injected')
                return q,eff
            with self.subTest(mode=mode),patch.object(e,'kernel',side_effect=fault),self.assertRaises(Rejected):e.publish(s,'admin',p)
            self.assertEqual(s,before);self.assertEqual(p,p0)
    def test_second_revoke_failure(self):
        s=seeded();before=copy.deepcopy(s);real=d.revoke
        def fault(st,actor,key):
            if key=='z':raise Rejected('injected second revoke')
            return real(st,actor,key)
        with patch.object(d,'revoke',side_effect=fault),self.assertRaises(Rejected):e.publish(s,'admin',cmd(s,'rotate'))
        self.assertEqual(s,before)
    def test_reference_copy(self):
        s=seeded();p=cmd(s,'rotate');self.assertEqual(e.publish(s,'admin',p),e.publish(s,'admin',p,copy_all=True))
    def test_world_lease_rollback_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'w.db';w=r.World(path)
            try:
                p=cmd(w.snapshot(),'delegate',**args());rec=w.execute('admin',p,1);self.assertEqual(w.execute('admin',p,1),rec)
                rot=cmd(w.snapshot(),'rotate');before=audit.snapshot(w)
                with patch.object(d,'revoke',side_effect=Rejected('injected')),self.assertRaises(Rejected):w.execute('admin',rot,1)
                self.assertEqual(audit.snapshot(w),before);rec=w.execute('admin',rot,1)
                with self.assertRaisesRegex(Rejected,'stale lease'):w.execute('admin',rot,1)
                self.assertEqual(w.execute('admin',rot,2),rec);w.checkpoint();fp=audit.fingerprints(w)
            finally:w.close()
            w=r.World(path)
            try:self.assertEqual(audit.fingerprints(w),fp)
            finally:w.close()
