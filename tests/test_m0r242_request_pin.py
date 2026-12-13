import tempfile,unittest
from pathlib import Path
from src.m0 import Rejected
from src.request_pin_candidate import read
from tools.experiment_m0r242_request_pin import pin,expected,state,open_n
from tools.experiment_m0r232_request import send
class RequestPin(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,_,_,c,q=open_n(Path(d),2)
            with s:
                rr=[send(q,i) for i in (1,2,3)];p=pin(q,rr,3,3);before=state(q,w)
                self.assertEqual(read(q,p,(3,1,2)),expected(rr,3,3,(3,1,2)))
                self.assertEqual(read(q,p,(3,1,2),batched=True),expected(rr,3,3,(3,1,2)))
                self.assertEqual(state(q,w),before)
    def test_rename(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,_,_,c,q=open_n(Path(d),2)
            with s:
                rr=[send(q,1)];p=pin(q,rr,1,1);q.db.execute("UPDATE request SET rid='other'")
                self.assertEqual(q.audit()[1],[(1,'other')]);before=state(q,w)
                with self.assertRaisesRegex(Rejected,'ownership'):read(q,p,(1,))
                self.assertEqual(state(q,w),before)
    def test_stale(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,_,_,c,q=open_n(Path(d),2)
            with s:
                rr=[send(q,1)];p=pin(q,rr,1,1);send(q,2)
                with self.assertRaises(Rejected):read(q,p,(1,))
    def test_pending(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,_,_,c,q=open_n(Path(d),2)
            with s:
                rr=[send(q,1)];q.db.execute("INSERT INTO request VALUES(2,'req-2')");p=pin(q,rr,1,2);before=state(q,w)
                self.assertEqual(read(q,p,(2,1),batched=True),expected(rr,1,2,(2,1)))
                self.assertEqual(state(q,w),before)
    def test_bad(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,_,_,c,q=open_n(Path(d),2)
            with s:
                rr=[send(q,1)];p=pin(q,rr,1,1)
                for query in ((True,),(0,),(2,),()):
                    with self.assertRaises(Rejected):read(q,p,query)
                for k,v in [('ledger_pin','wrong'),('published',True),('ids',('unknown',))]:
                    with self.assertRaises(Rejected):read(q,dict(p,**{k:v}),(1,))
