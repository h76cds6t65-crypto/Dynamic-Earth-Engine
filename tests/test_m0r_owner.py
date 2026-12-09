import unittest, tempfile, pathlib, copy
from dataclasses import replace
from src import owner_contract as a, m0_v19 as r, coupling as c, core_recovery_audit as audit
from src.m0 import Rejected, digest
from tools.experiment_m0r02 import C,transfer,boundary,submissions,valid,exercise

class OwnerContract(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name);self.w=r.World(self.root/'world.db')
    def tearDown(self):self.w.close();self.tmp.cleanup()
    def go(self,ps,key='go',version=0,start=0,end=C,generation=1):return a.execute(self.w,key,version,start,end,ps,generation)
    def rejected(self,fn,reason=None):
        before=audit.snapshot(self.w)
        with self.assertRaises(Rejected) as cm:fn()
        if reason:self.assertIn(reason,str(cm.exception))
        self.assertEqual(audit.snapshot(self.w),before)
    def test_registry_coverage(self):
        self.assertEqual(len(a.REGISTRY.rows),8)
        for row in a.REGISTRY.rows:self.assertEqual(a.REGISTRY.get(row.path),a.REGISTRY.get(row.path,reference=True))
        with self.assertRaises(TypeError):a.REGISTRY._index['other']=None
    def test_registry_duplicate(self):
        with self.assertRaisesRegex(Rejected,'duplicate'):a.Registry(a.REGISTRY.rows+(a.REGISTRY.rows[0],))
    def test_registry_missing_and_version(self):
        with self.assertRaises(Rejected):a.Registry(a.REGISTRY.rows[1:])
        for field,v in [('owner','CORE'),('unit','kg'),('version',2),('version',True),('frame','root')]:
            with self.subTest(field=field,v=v),self.assertRaises(Rejected):a.Registry((replace(a.REGISTRY.rows[0],**{field:v}),)+a.REGISTRY.rows[1:])
    def test_owner_conflict_atomic(self):
        q=transfer('x');q['owner']='CIV'
        self.rejected(lambda:self.go(submissions(transfer('hyd'),q)),'ownership')
    def test_producer_identity_mismatch(self):
        ps=valid();ps[0]=('CIV:ledger-v1',ps[0][1]);self.rejected(lambda:self.go(ps),'producer')
    def test_manifest_and_packet_envelope(self):
        for k,v in [('schema',18),('world','other'),('branch','other'),('profile','natural'),('module','unregistered'),('field_version',True),('source_version',2),('target_version',2),('interval',[1,C]),('support','planet'),('payload_hash','x')]:
            ps=valid();ps[0][1][k]=v
            with self.subTest(k=k):self.rejected(lambda:self.go(ps))
        for k in ['field_version','source_version','support','module','payload_hash']:
            ps=valid();del ps[0][1][k];self.rejected(lambda:self.go(ps))
    def test_invalid_submission_shape(self):
        for ps in [[],[None],[(1,2,3)],[('unknown',{})],[('HYD:ledger-v1',None)]]:
            self.rejected(lambda:self.go(ps))
    def test_wrong_unit_frame_and_field(self):
        for k,v in [('unit','kg'),('frame','root'),('kind','unknown')]:
            q=transfer('x');q['flow'][k]=v;self.rejected(lambda:self.go(submissions(q)))
        q=transfer('x');q['writes'][0]['kind']='grain';self.rejected(lambda:self.go(submissions(q)))
    def test_success_and_replay(self):
        rec=self.go(valid());self.assertEqual(self.w.verify()['stock'],{'water':{'A':69990,'B':30010},'grain':{'A':11998,'B':8002}})
        before=audit.snapshot(self.w);self.assertEqual(self.go(list(reversed(valid()))),rec);self.assertEqual(audit.snapshot(self.w),before)
        self.w.close();self.w=r.World(self.root/'world.db');self.assertEqual(audit.snapshot(self.w),before)
    def test_boundary_balance(self):
        self.go(submissions(boundary('in','input','A',70000,20),boundary('out','output','B',30000,8)))
        s=self.w.verify();self.assertEqual(s['boundary']['water'],{'in':5,'out':2});self.assertEqual(sum(s['stock']['water'].values()),100003)
    def test_dependency_rejections(self):
        for ps,reason in [(submissions(transfer('x',after=['y']),transfer('y',after=['x'])),'cycle'),(submissions(transfer('x',after=['missing'])),'unknown dependency'),(submissions(transfer('x'),transfer('y')),'unordered')]:
            self.rejected(lambda:self.go(ps),reason)
    def test_staged_read_rollback(self):
        self.rejected(lambda:self.go(submissions(transfer('hyd'),transfer('civ','grain',8,after=['hyd'],extra=[c.read('water','B',30000)]))),'staged read')
    def test_lease_version_interval_and_retry(self):
        self.rejected(lambda:self.go(valid(),generation=0),'lease');self.go(valid())
        self.rejected(lambda:self.go(valid(),key='other'),'stale version')
        ps=valid()
        for _,p in ps:p['interval']=[1,C]
        self.rejected(lambda:self.go(ps,start=1),'retry interval')
        self.rejected(lambda:self.go(submissions(transfer('x',rate=44)),key='go'),'retry mismatch')
    def test_nonzero_version_interval(self):
        self.w.execute('admin',r.command('rotate',0,'rotate'),1)
        ps=submissions(transfer('hyd'),version=1)
        rec=self.go(ps,version=1,generation=2);self.assertEqual(self.go(ps,version=1,generation=2),rec)
        self.assertEqual(self.w.verify()['version'],2)
    def test_reservation_and_profile(self):
        self.w.execute('alice',r.command('reserve',0,'schedule',event_id='r',due=2*C,priority=0,move=r.base.movement(amount=69999),reserve=True),1)
        self.rejected(lambda:self.go(submissions(transfer('hyd'),version=1),version=1),'unreserved')
        w=r.World(self.root/'natural.db',profile='natural')
        try:
            old=audit.snapshot(w)
            with self.assertRaises(Rejected):a.execute(w,'bad',0,0,C,valid(),1)
            self.assertEqual(audit.snapshot(w),old)
        finally:w.close()
    def test_projection_non_authority(self):
        s=self.w.snapshot();view=self.w.observe();view['cells'][0]['water_ng']=0;s['stock']['water']['A']=0
        self.assertEqual(self.w.verify()['stock']['water']['A'],70000)
    def test_actual_fixture(self):
        with tempfile.TemporaryDirectory() as root:res=exercise(root)
        self.assertEqual(len(res['negative_rejections']),17)
        self.assertEqual(len(set(res['receipt_hashes'])),1)
