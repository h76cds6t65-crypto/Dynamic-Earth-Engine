import tempfile
import unittest
from pathlib import Path
from tools.regression_batches import fingerprint
from tools.terrain_environment_audit import source_pin, hash_file, environment


class EnvironmentAudit(unittest.TestCase):
    def test_pin_equivalence_and_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'a').write_bytes(b'abc')
            (p/'b').write_bytes(b'x'*1100000)
            expected = fingerprint(p)
            self.assertEqual(expected,source_pin(p))
            self.assertEqual(expected,source_pin(p,True))
            (p/'a').write_bytes(b'abd')
            self.assertNotEqual(expected,source_pin(p,True))

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'a').write_bytes(b'x')
            (p/'b').symlink_to(p/'a')
            for mode in (False,True):
                with self.assertRaises(ValueError): source_pin(p,mode)

    def test_environment_replay(self):
        a = environment()
        self.assertEqual(a,environment(True))
        self.assertGreater(a['package_file_count'],0)
        self.assertEqual(len(a['package_files_sha256']),64)
