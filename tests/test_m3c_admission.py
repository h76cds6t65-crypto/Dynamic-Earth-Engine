import json, subprocess, sys, tempfile, unittest, shutil
from pathlib import Path
from src import admission_audit as a
ROOT=Path(__file__).resolve().parents[1]
class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        shutil.copytree(ROOT/'validation',self.root/'validation')
        rows=json.loads((ROOT/'validation/m3c01_candidates.json').read_text())
        for r in rows.values():
            for ref in r['references']:
                p=self.root/ref['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/ref['path'],p)
    def test_original_counts(self):
        e,d,f,p=a.load_registers(self.root); self.assertEqual((len(e),len(d),len(f),len(p)),(331,88,31,13))
    def test_no_promotions(self):
        r=a.audit(self.root);self.assertEqual(r['admission'],'BLOCKED'); self.assertEqual(r['formal_E'],{'NOT_RUN':331});self.assertEqual(r['formal_PLAY'],{'NOT_RUN':13});self.assertTrue(all(x['formal']=='NOT_RUN' for x in r['families']))
    def test_required(self):
        r=a.audit(self.root);self.assertEqual(r['required_counts'],{'M0':14,'M1':11,'M2':17});self.assertEqual(len(r['open_prerequisites']),44);self.assertIn('LC07',r['open_prerequisites']);self.assertIn('E299',r['open_prerequisites'])
    def test_crosswalk_equal(self):
        _,d,_,_=a.load_registers(self.root); self.assertEqual(a.indexed_crosswalk(d),a.scan_crosswalk(d))
    def test_original_register_tamper(self):
        p=self.root/'validation/v0.11/64_Unified_Validation_Register.csv';p.write_bytes(p.read_bytes().replace(b'NOT_RUN',b'PASS',1));self.assertRaises(a.AuditError,a.audit,self.root)
    def test_missing_original(self):
        (self.root/'validation/v0.11/75_Draft_Validation_Trace.csv').unlink();self.assertRaises(a.AuditError,a.audit,self.root)
    def test_candidate_tamper(self):
        p=self.root/'validation/m3c01_candidates.json';p.write_bytes(p.read_bytes().replace(b'PARTIAL_LOCAL',b'PASS',1));self.assertRaises(a.AuditError,a.audit,self.root)
    def test_missing_candidate(self):
        (self.root/'validation/m3c01_candidates.json').unlink();self.assertRaises(a.AuditError,a.audit,self.root)
    def test_reference_tamper(self):
        p=self.root/'evidence/M2f-experiment.json';p.write_bytes(p.read_bytes()+b'\n');self.assertRaises(a.AuditError,a.audit,self.root)
    def test_reference_missing(self):
        (self.root/'docs/m1e_alpha4_gate_review.md').unlink();self.assertRaises(a.AuditError,a.audit,self.root)
    def test_unique_rejects_duplicate(self): self.assertRaises(a.AuditError,a.unique,[{'id':'E001'},{'id':'E001'}],'id')
    def test_path_escape(self): self.assertRaises(a.AuditError,a.read_pinned,self.root,'../outside','x')
    def test_cli_blocked(self):
        r=subprocess.run([sys.executable,'-m','tools.audit_admission','--root',str(self.root),'--summary'],capture_output=True,text=True,cwd=ROOT);self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stdout)['admission'],'BLOCKED')
    def test_cli_invalid(self):
        (self.root/'validation/m3c01_candidates.json').unlink();r=subprocess.run([sys.executable,'-m','tools.audit_admission','--root',str(self.root)],capture_output=True,text=True,cwd=ROOT);self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stderr)['admission'],'INVALID')
    def test_read_only(self):
        before={str(p.relative_to(self.root)):a.digest(p.read_bytes()) for p in self.root.rglob('*') if p.is_file()};a.audit(self.root);self.assertEqual(before,{str(p.relative_to(self.root)):a.digest(p.read_bytes()) for p in self.root.rglob('*') if p.is_file()})
