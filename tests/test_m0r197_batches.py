from pathlib import Path
import tempfile
import unittest
from tools.regression_batches import checked,previous,dump,digest,run,fingerprint

GOOD = b'test_a (test_example.C.test_a) ... ok\n\n----------------------------------------------------------------------\nRan 1 test in 0.001s\n\nOK\n'


class Batches(unittest.TestCase):
    def test_reject_corrupt_incomplete_and_duplicate(self):
        rec = dict(module='test_example',input='p',exit=0,ids=['test_example.C.test_a'],log_sha256=digest(GOOD))
        self.assertEqual(checked(GOOD,rec,'p','test_example'),rec['ids'])
        for log,record in ((GOOD[:-3],rec),(GOOD,dict(rec,exit=1)),(GOOD,dict(rec,input='q')),
                           (GOOD,dict(rec,ids=[])),(GOOD,dict(rec,module='test_foreign')),
                           (GOOD+GOOD,dict(rec,log_sha256=digest(GOOD+GOOD)))):
            with self.assertRaises(ValueError):
                checked(log,record,'p','test_example')

    def test_interrupted(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'test_example.x.log').write_bytes(GOOD)
            (p/'test_example.x.json.part').write_bytes(b'{}')
            self.assertIsNone(previous(p,'p','test_example'))

    def test_frozen_input(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'inputs').write_bytes(b'1')
            a = fingerprint(p)
            (p/'inputs').write_bytes(b'2')
            self.assertNotEqual(fingerprint(p),a)

    def test_no_duplicate_modules_or_inplace_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            with self.assertRaises(ValueError):
                run(p,p,['test_a'])
            with self.assertRaises(ValueError):
                run(p,p.parent,['test_a','test_a'])

    def test_io_handle_closed(self):
        from unittest.mock import mock_open, patch
        from tools.experiment_m0r63_cost import io
        source = mock_open(read_data='read_bytes: 12\nwrite_bytes: 31\nignored: 42\n')
        with patch('builtins.open', source):
            self.assertEqual(io(), {'read_bytes':12, 'write_bytes':31})
            source.return_value.__exit__.assert_called_once()
        with patch('builtins.open', side_effect=OSError):
            self.assertIsNone(io())
