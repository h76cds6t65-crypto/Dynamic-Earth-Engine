import tempfile,unittest
from pathlib import Path
from src.m0 import Rejected
from src.advance_request_candidate import AdvanceRequests
from tools.experiment_m0r232_request import start,send,rows

class ExternalAdvance(unittest.TestCase):
    def test_old_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c,q=start(Path(d))
            with s:
                a=send(q,1);send(q,2);state=rows(q,w)
                self.assertEqual(send(q,1),a);self.assertEqual(send(q,1,indexed=True),a);self.assertEqual(rows(q,w),state)
    def test_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c,q=start(Path(d))
            with s:
                send(q,1);state=rows(q,w)
                for rid,target,pin in [('req-1',2,q.pin),('other',1,q.pin),('other',3,q.pin),('req-1',1,'bad'),('',2,q.pin),('other',True,q.pin)]:
                    with self.assertRaises(Rejected):q.submit(rid,target,pin)
                    self.assertEqual(rows(q,w),state)
    def test_missing_log(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c,q=start(Path(d))
            with s:
                send(q,1)
                with self.assertRaises(Rejected):AdvanceRequests(Path(d)/'missing.db',c)
    def test_unowned_pending(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c,q=start(Path(d))
            with s:
                from src.m0 import canonical
                c.db.execute('INSERT INTO barrier VALUES(1,?,NULL)',(canonical(p[0]),))
                with self.assertRaises(Rejected):q.audit()
