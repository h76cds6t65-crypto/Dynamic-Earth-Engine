import tempfile,unittest,subprocess,sys,sqlite3,json,copy
from pathlib import Path
from src import m0_v19 as r,core_recovery_audit as a
from src.m0 import Rejected
from tools import experiment_m0r01 as x

class RecoveryAudit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.path=self.root/'world.db';self.w=r.World(self.path);self.addCleanup(self.w.close)
    def rotate(self):return self.w.execute('admin',r.command('r',0,'rotate'),1)
    def test_full_fault_matrix(self):
        result=x.exercise(self.root);self.assertEqual(result['exact_prefix_comparisons'],18);self.assertEqual(result['inbox_rows'],9)
    def test_stale_version(self):
        self.rotate();before=a.snapshot(self.w)
        with self.assertRaisesRegex(Rejected,'stale version'):self.w.execute('admin',r.command('new',0,'rotate'),2)
        self.assertEqual(a.snapshot(self.w),before)
    def test_unauthorized_worker(self):
        before=a.snapshot(self.w)
        with self.assertRaises(Rejected):self.w.execute('alice',r.command('r',0,'rotate'),1)
        self.assertEqual(a.snapshot(self.w),before)
    def test_changed_business_payload(self):
        p=r.command('offer',0,'offer',contract_id='trade',seller='A',buyer='B',grain_g=2,price=3,expiry=x.C);self.w.execute('alice',p,1);before=a.snapshot(self.w);q=copy.deepcopy(p);q['args']['grain_g']=3
        with self.assertRaisesRegex(Rejected,'idempotency conflict'):self.w.execute('alice',q,1)
        self.assertEqual(a.snapshot(self.w),before)
    def test_exact_duplicate_concurrent(self):
        # Both children use the same original lease/version; offer has no lease rotation.
        script="""from src import m0_v19 as r\nimport sys,json\nw=r.World(sys.argv[1]);p=r.command('offer',0,'offer',contract_id='trade',seller='A',buyer='B',grain_g=2,price=3,expiry=250000000);print(json.dumps(w.execute('alice',p,1)));w.close()"""
        children=[subprocess.Popen([sys.executable,'-c',script,str(self.path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
        results=[p.communicate(timeout=30) for p in children];self.assertEqual([p.returncode for p in children],[0,0],results);self.assertEqual(json.loads(results[0][0]),json.loads(results[1][0]));self.assertEqual(self.w.verify()['version'],1)
    def test_conflicting_concurrent(self):
        script="""from src import m0_v19 as r\nfrom src.m0 import Rejected\nimport sys\nw=r.World(sys.argv[1]);p=r.command('offer',0,'offer',contract_id='trade',seller='A',buyer='B',grain_g=int(sys.argv[2]),price=3,expiry=250000000)\ntry:w.execute('alice',p,1);print('committed')\nexcept Rejected as e:print(str(e))\nfinally:w.close()"""
        children=[subprocess.Popen([sys.executable,'-c',script,str(self.path),str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for i in (2,3)];results=[p.communicate(timeout=30) for p in children];self.assertEqual([p.returncode for p in children],[0,0],results);self.assertEqual(sorted(y[0].strip() for y in results),['committed','idempotency conflict']);self.assertEqual(self.w.verify()['version'],1)
    def test_journal_tamper(self):
        self.rotate();self.w.db.execute("UPDATE journal19 SET receipt='{}'")
        with self.assertRaisesRegex(Rejected,'journal mismatch'):self.w.verify()
    def test_outbox_tamper(self):
        self.rotate();self.w.db.execute("UPDATE outbox19 SET receipt='{}'")
        self.assertFalse(a.outbox_equal_sql(self.w.db));self.assertFalse(a.outbox_equal_reference(self.w.db))
        with self.assertRaisesRegex(Rejected,'outbox mismatch'):self.w.verify()
    def test_checkpoint_tamper(self):
        self.rotate();self.w.checkpoint();self.w.db.execute("UPDATE checkpoint19 SET hash='bad'")
        with self.assertRaisesRegex(Rejected,'checkpoint mismatch'):self.w.verify()
    def test_missing_outbox(self):
        self.rotate();self.w.db.execute('DELETE FROM outbox19');self.assertFalse(a.outbox_equal_sql(self.w.db));self.assertFalse(a.outbox_equal_reference(self.w.db))
    def test_extra_outbox(self):
        self.rotate();self.w.db.execute('PRAGMA foreign_keys=OFF');self.w.db.execute("INSERT INTO outbox19(version,receipt) VALUES(2,'{}')");self.assertFalse(a.outbox_equal_sql(self.w.db));self.assertFalse(a.outbox_equal_reference(self.w.db))
    def test_readonly_equivalence(self):
        self.assertTrue(a.outbox_equal_sql(self.w.db));self.rotate();before=a.snapshot(self.w);self.assertEqual(a.outbox_equal_sql(self.w.db),a.outbox_equal_reference(self.w.db));self.assertEqual(a.snapshot(self.w),before)
    def test_old_lease_rejects_old_and_new_key(self):
        self.rotate();before=a.snapshot(self.w)
        for p in (r.command('r',0,'rotate'),r.command('new',1,'rotate')):
            with self.assertRaisesRegex(Rejected,'stale lease'):self.w.execute('admin',p,1)
        self.assertEqual(a.snapshot(self.w),before)
