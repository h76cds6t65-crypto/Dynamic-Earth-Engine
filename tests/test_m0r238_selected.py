import unittest
from tools.audit_m0r238_selected import audit,module_record

M='test_example'; N='test_other'
def record(m,failed=False):
    name=m+'.Case.test_a';status='FAIL' if failed else 'ok'
    header=f'FAIL: test_a ({name})\n' if failed else ''
    return (m,f'test_a ({name}) ... {status}\n{header}Ran 1 test in 0.1s\n'+('FAILED (failures=1)' if failed else 'OK')+'\n',int(failed))
class Selected(unittest.TestCase):
    def test_equivalence(self):
        rows=[record(N,True),record(M)];a=audit(rows,roster=(M,N));self.assertEqual(a,audit(rows,indexed=True,roster=(M,N)));self.assertEqual((a['passed'],a['failed'],a['selected']),(1,1,2));self.assertFalse(a['full_suite'])
    def test_missing_duplicate(self):
        for rows in ([record(M)],[record(M),record(M)],[record(M),record(N),record(N)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):audit(rows,roster=(M,N))
    def test_incomplete(self):
        m,raw,code=record(M)
        for bad,c in [(raw,124),(raw.replace('Ran 1','Ran 2'),0),(raw.replace(' ... ok',' ... skipped'),0),(raw.replace('OK','FAILED (failures=1)'),0),(raw,1),(raw+'OK\n',0),(raw.replace(M+'.Case',N+'.Case'),0),(raw.replace('Ran 1 test',''),0)]:
            for mode in (False,True):
                with self.subTest(bad=bad,c=c,mode=mode), self.assertRaises(ValueError):module_record(m,bad,c,indexed=mode)
    def test_failure_header(self):
        m,raw,c=record(M,True)
        for bad in (raw.replace('FAIL: test_a','FAIL: test_b'),raw.replace('FAIL: test_a','ERROR: test_a')):
            with self.assertRaises(ValueError):module_record(m,bad,c)
