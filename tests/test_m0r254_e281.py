import unittest,tempfile
from pathlib import Path
from dataclasses import FrozenInstanceError
from src import historical_precedence as h,e281_precedence_receipt as c
from src.m0 import Rejected
from tools.experiment_m0r254_e281 import GUIDE,run,check_edits
class E281Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.s=h.load(GUIDE)
    def test_exact_source_and_diffs(self):
        r=run();self.assertEqual((r['rules'],r['new_f01'],r['source_checks'],r['rejections']),(23,2,73,276))
    def test_receipt_immutable_and_rejections(self):
        t=c.compiled(self.s);k=sorted(c.F01_KEYS)[0];r=c.lookup(t,*k)
        with self.assertRaises(TypeError):t[k]=None
        with self.assertRaises(FrozenInstanceError):r.disposition='bad'
        for bad in ((),(*k,'extra'),(k[0],k[1],k[2],k[3],'science'),(k[0],'v0.03',*k[2:])):
            with self.assertRaises(Rejected):c.resolve(self.s,*bad)
            with self.assertRaises(Rejected):c.lookup(t,*bad)
    def test_snapshot_and_legacy(self):
        for k in h.RULES:
            r=c.resolve(self.s,*k);legacy=self.s.resolve(*k);self.assertEqual(r.disposition,legacy['disposition']);self.assertEqual(r.old,legacy['old']);check_edits(r)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'g.zip';p.write_bytes(GUIDE.read_bytes()+b'x')
            with self.assertRaises(Rejected):h.load(p)
