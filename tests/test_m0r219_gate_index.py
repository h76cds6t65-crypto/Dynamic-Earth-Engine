import copy,tempfile,unittest
from pathlib import Path
from src import admission_audit as a
from tools import audit_m0r219_gates as g
ROOT=Path(__file__).resolve().parents[1]
class GateIndex(unittest.TestCase):
    def test_complete(self):
        r=g.audit(ROOT); self.assertEqual(r['focused_rows'],26); self.assertEqual(r['admission'],'BLOCKED'); self.assertEqual(r['formal_E'],{'NOT_RUN':331}); self.assertEqual(r['formal_PLAY'],{'NOT_RUN':13}); self.assertEqual(len(r['open_prerequisites']),44); self.assertTrue(all(f['formal']=='NOT_RUN' for f in r['families']))
    def test_missing_duplicate(self):
        rows=g.load_index(ROOT)
        for bad in (rows[:-1],rows[:-1]+rows[:1]): self.assertRaises(a.AuditError,g.audit,ROOT,bad)
    def test_ref_mismatch(self):
        rows=g.load_index(ROOT); rows[0]['references'][0]['sha256']='0'*64
        self.assertRaises(a.AuditError,g.audit,ROOT,rows)
    def test_status_injection(self):
        rows=g.load_index(ROOT); rows[0]['formal']='PASS'; self.assertRaises(a.AuditError,g.audit,ROOT,rows)
    def test_missing_modified_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'docs/x_review.md';p.parent.mkdir(); rows=[{'references':[{'path':'docs/x_review.md','sha256':a.digest(b'good')}]}]
            self.assertRaises(a.AuditError,g.reference_check,d,rows); p.write_bytes(b'bad'); self.assertRaises(a.AuditError,g.reference_check,d,rows); p.write_bytes(b'good'); self.assertEqual(g.reference_check(d,rows)[1],1)
    def test_scan_index(self):
        rows=g.load_index(ROOT); x,n=g.reference_check(ROOT,rows);y,m=g.reference_check(ROOT,rows,False);self.assertEqual(x,y);self.assertLess(n,m)
