import unittest
from tools.audit_batch_results import reconcile

ID='test_sample.A.test_one'
LOG=f"""test_one ({ID}) ... dep.py:17: PendingDeprecationWarning: example
  call()
ok

----------------------------------------------------------------------
Ran 1 test in 0.023s

OK
""".encode()
ROWS=[[ID,'ok']]


class BatchEvidence(unittest.TestCase):
    def test_interleaved_warning(self):
        self.assertEqual(reconcile(LOG,'test_sample',0,0,ROWS),{ID:'ok'})

    def test_disagreement_blocked(self):
        for rows in [[],ROWS*2,[[ID,'FAIL']],[[ID,'skipped']],[[ID+'x','ok']]]:
            with self.assertRaises(ValueError):
                reconcile(LOG,'test_sample',0,0,rows)
        for x,y in [(1,0),(0,1),(2,2)]:
            with self.assertRaises(ValueError):
                reconcile(LOG,'test_sample',x,y,ROWS)

    def test_short_changed_foreign(self):
        for log in [LOG[:-4],LOG+LOG,LOG.replace(b'Ran 1',b'Ran 2')]:
            with self.assertRaises(ValueError):
                reconcile(log,'test_sample',0,0,ROWS)
        with self.assertRaises(ValueError):
            reconcile(LOG,'test_other',0,0,ROWS)

    def test_failure_stays_failed(self):
        bad=LOG.replace(b'ok\n',f'FAIL\nFAIL: test_one ({ID})\n'.encode()).replace(b'\nOK\n',b'\nFAILED (failures=1)\n')
        self.assertEqual(reconcile(bad,'test_sample',1,1,[[ID,'FAIL']]),{ID:'FAIL'})
        with self.assertRaises(ValueError):
            reconcile(bad,'test_sample',1,1,ROWS)
