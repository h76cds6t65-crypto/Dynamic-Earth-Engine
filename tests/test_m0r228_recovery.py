import hashlib
from pathlib import Path
import tempfile
import unittest
from tools.audit_m0r228_recovery import entries,verify,science

class Recovery(unittest.TestCase):
    def test_both_modes(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);data=b'abc'*200000;(root/'a').write_bytes(data);(root/'b').write_bytes(b'')
            a=hashlib.sha256(data).hexdigest()+'  a\n';b=hashlib.sha256(b'').hexdigest()+'  b\n'
            self.assertEqual(verify(root,[a,b]),verify(root,[a,b],streaming=True));self.assertEqual(science(root,[a,b])['entries'],2)
    def test_paths_duplicates(self):
        for p in ('../a','/a','a//b','a/./b','a/../b','a\\b','.'):
            with self.subTest(p=p),self.assertRaises(ValueError):entries(['0'*64+'  '+p+'\n'])
        with self.assertRaises(ValueError):entries(['0'*64+'  a\n']*2)
        with self.assertRaises(ValueError):entries(['garbage'])
    def test_missing_tamper_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'a').write_bytes(b'x');(root/'l').symlink_to(root/'a')
            for mode in (False,True):
                for name in ('missing','a','l'):
                    with self.subTest(mode=mode,name=name),self.assertRaises(ValueError):verify(root,['0'*64+'  '+name+'\n'],streaming=mode)
                with self.assertRaises(ValueError):verify(root,[hashlib.sha256(b'x').hexdigest()+'  l\n'],streaming=mode)
