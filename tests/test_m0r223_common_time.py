import copy,tempfile,unittest
from pathlib import Path
from src.m0 import Rejected
from src.common_time_publication_candidate import Coordinator
from tools.experiment_m0r223_common_time import opened,validate
class CommonTime(unittest.TestCase):
    def test_full(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                for i in range(3):
                    a=c.advance();validate(a,r);self.assertEqual(a['published'],i+1);self.assertEqual(a,c.audit(batched=True))
                self.assertEqual(c.advance(),a)
    def test_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                for bad in (None,{}, {'kind':'unknown'}):
                    q=copy.deepcopy(p);q[0]['d0']=bad
                    with self.assertRaises(Rejected):Coordinator(Path(d)/'bad.db',w,q)
                self.assertEqual(c.audit()['counts'],{'d0':0,'d1':0})
    def test_partial(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                from src.m0 import canonical
                c.db.execute('INSERT INTO barrier VALUES(1,?,NULL)',(canonical(p[0]),));w['d0'].execute(p[0]['d0'])
                a=c.audit();self.assertEqual(a['published'],0);self.assertEqual(a['ledger'],[]);self.assertEqual(a['counts'],{'d0':1,'d1':0})
                a=c.advance();validate(a,r);self.assertEqual(a['counts'],{'d0':1,'d1':1})
    def test_outside_intent(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                w['d0'].execute(p[0]['d0'])
                with self.assertRaises(Rejected):c.audit()
    def test_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            s,w,p,r,c=opened(Path(d),2)
            with s:
                q=copy.deepcopy(p[:1]);q[0]['d0']['forcing']['end']+=1
                with self.assertRaisesRegex(Rejected,'common time mismatch'):Coordinator(Path(d)/'bad.db',w,q)
                q=copy.deepcopy(p);q[1]['d0']['id']=q[0]['d0']['id']
                with self.assertRaisesRegex(Rejected,'duplicate native command id'):Coordinator(Path(d)/'bad.db',w,q)
                self.assertEqual(c.audit()['counts'],{'d0':0,'d1':0})
