import copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from src import land_envelope as e, road_land as land, m0_v19 as r, m0_v18 as old, delegation as d, core_recovery_audit as audit
from src.m0 import Rejected
C=land.CYCLE
A=dict(project_id='p',village='A',plot='r3c2',kind='farm')
def apply(s,actor,op,**a):return r.apply(actor,r.command(str(s['version']),s['version'],op,**a),s)
class MapAction(unittest.TestCase):
    def test_parity(self):
        s=r.genesis()
        for op,a in [('build',A),('cancel_build',{'project_id':'p'})]:
            q=copy.deepcopy(s); ref=land.action(q,'alice',op,a); got=e.publish(s,'alice',op,a); self.assertEqual((s,got),(q,ref))
    def test_bad_authority_duplicate_flood(self):
        s=r.genesis(); before=copy.deepcopy(s)
        with self.assertRaises(Rejected):e.publish(s,'bob','build',A)
        self.assertEqual(s,before); e.publish(s,'alice','build',A);before=copy.deepcopy(s)
        with self.assertRaises(Rejected):e.publish(s,'alice','build',A)
        self.assertEqual(s,before)
        s=r.genesis();s,_=apply(s,'coordinator','sea_level',level_mm=5000);before=copy.deepcopy(s)
        with self.assertRaises(Rejected):e.publish(s,'alice','build',A)
        self.assertEqual(s,before)
    def test_midcycle(self):
        s,_=apply(r.genesis(),'coordinator','step',to=C//2);before=copy.deepcopy(s)
        with self.assertRaises(Rejected):e.publish(s,'alice','build',A)
        self.assertEqual(s,before)
    def test_faults(self):
        real=land.action
        for mode in ('parcel','sea','tick','receipt','row','other','extra','raise'):
            s=r.genesis();e.publish(s,'alice','build',dict(A,project_id='q',plot='r3c4'));before=copy.deepcopy(s)
            def fault(q,actor,op,a):
                rec=real(q,actor,op,a)
                if mode=='parcel':q['land']['parcels']['r3c2'][0]='B'
                elif mode=='sea':q['natural']['sea'].append('r3c2')
                elif mode=='tick':q['tick']+=1
                elif mode=='receipt':rec['status']='BAD'
                elif mode=='row':q['land']['projects']['p']['work']=1
                elif mode=='other':q['land']['projects']['q']['kind']='house'
                elif mode=='extra':q['stock']={}
                else:raise Rejected('injected')
                return rec
            with self.subTest(mode=mode),patch.object(land,'action',side_effect=fault),self.assertRaises(Rejected):e.publish(s,'alice','build',A)
            self.assertEqual(s,before)
    def test_arg_isolation(self):
        real=land.action;s=r.genesis();a=copy.deepcopy(A)
        def fault(q,actor,op,args):
            rec=real(q,actor,op,args);args['kind']='house';return rec
        with patch.object(land,'action',side_effect=fault):e.publish(s,'alice','build',a)
        self.assertEqual(a,A);self.assertEqual(s['land']['projects']['p']['kind'],'farm')
    def test_reference_copy(self):
        a=r.genesis();b=copy.deepcopy(a);self.assertEqual(e.publish(a,'alice','build',A,copy_all=False),e.publish(b,'alice','build',A,copy_all=True));self.assertEqual(a,b)
    def test_legacy_route(self):
        with patch.object(e,'publish',side_effect=AssertionError('legacy must not call')):old.apply('alice',old.command('b',0,'build',**A),old.genesis())
    def test_delegated_route(self):
        s,_=apply(r.genesis(),'admin','delegate',plan_id='p',principal='alice',expires=4*C,budget=dict(d.zero(),material_g=4,work_slots=4),actions=[dict(due=C,op='build',args=dict(project_id='p',plot='r3c2',kind='farm'))])
        with patch.object(e,'publish',wraps=e.publish) as spy:q,rec=apply(s,'coordinator','step',to=C)
        self.assertGreaterEqual(spy.call_count,2);self.assertIn('p',q['land']['projects']);self.assertEqual(q['delegations']['p']['actions'][0]['status'],'APPLIED')
    def test_persistent_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'w.db';w=r.World(path)
            try:
                p=r.command('build',0,'build',**A);before=audit.snapshot(w)
                with patch.object(land,'action',side_effect=Rejected('injected')),self.assertRaises(Rejected):w.execute('alice',p,1)
                self.assertEqual(audit.snapshot(w),before);rec=w.execute('alice',p,1);self.assertEqual(w.execute('alice',p,1),rec);w.checkpoint();fp=audit.fingerprints(w)
            finally:w.close()
            w=r.World(path)
            try:self.assertEqual(audit.fingerprints(w),fp)
            finally:w.close()
    def test_registry_inventory(self):
        import csv
        with (Path(__file__).resolve().parents[1]/'docs/m0r17_registry.csv').open() as f:rows=list(csv.DictReader(f))
        paths=[row['path'] for row in rows]; self.assertEqual(len(paths),len(set(paths)))
        s=r.genesis(); expected=set(s)-{'natural','civil','trade','land'}
        for group in ('natural','trade','land'):expected.update(f'{group}/{k}' for k in s[group])
        expected.update('civil/'+k for k in s['civil'] if k!='villages')
        for v in s['civil']['villages'].values():expected.update('civil/villages/*/'+k for k in v)
        self.assertEqual(set(paths),expected)
        self.assertTrue(all(row['authority_candidate'] and row['unit_or_kind'] and row['coverage'] and row['writer_or_origin'] for row in rows))
