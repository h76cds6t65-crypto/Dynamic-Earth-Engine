import unittest
from src.evidence_index_candidate import Record, EvidenceIndex, scan, recovery_state

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.a = Record('v1', 'a'*40, 'src/a.py', '1'*64, 'WIP', 'source')
        self.b = Record('v2', 'b'*40, 'src/a.py', '2'*64, 'FAIL', 'failure')
        self.rows = (self.a, self.b)
        self.index = EvidenceIndex(self.rows)

    def test_exact_identity(self):
        for row in self.rows:
            self.assertEqual(scan(self.rows, row.key), self.index.lookup(row.key))
        self.assertEqual(self.index.lookup(self.b.key).status, 'FAIL')

    def test_missing_wrong_version_commit(self):
        for key in [('v3','a'*40,'src/a.py'), ('v1','b'*40,'src/a.py'), ('v1','a'*40,'missing')]:
            self.assertIsNone(self.index.lookup(key))
            self.assertIsNone(scan(self.rows,key))

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): EvidenceIndex((self.a,self.a))
        with self.assertRaises(ValueError): scan((self.a,self.a),self.a.key)

    def test_invalid_record(self):
        for path, digest in [('../x','1'*64), ('a','bad'), ('/a','1'*64)]:
            with self.assertRaises(ValueError): Record('v','a'*40,path,digest,'WIP','raw')

    def test_recovery_stages(self):
        for a,p,out in [(False,False,'RESTORE_AND_VERIFY_ARCHIVE'),(True,False,'VERIFY_PUBLICATION'),(True,True,'POINTER_UPDATE_PENDING')]:
            self.assertEqual(recovery_state(expected_commit='a'*40,pointer_commit='b'*40,archive_checked=a,public_checked=p,pointer_updated=False),out)
        self.assertEqual(recovery_state(expected_commit='a'*40,pointer_commit='a'*40,archive_checked=True,public_checked=True,pointer_updated=True),'READBACK_RECORDED')

    def test_premature_pointer(self):
        for commit,a,p in [('a'*40,False,True),('b'*40,True,True)]:
            self.assertEqual(recovery_state(expected_commit='a'*40,pointer_commit=commit,archive_checked=a,public_checked=p,pointer_updated=True),'INCONSISTENT_POINTER')
