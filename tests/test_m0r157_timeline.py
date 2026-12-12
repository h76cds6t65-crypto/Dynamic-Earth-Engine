import unittest,random
from dataclasses import replace
from src.receipt_timeline_candidate import Record,query,validate,pin
from tools.experiment_m0r157_timeline import oracle,archive_rows
H='a'*64; P='b'*64; Q='c'*64; R='d'*64
S=('fixture',H,'a','ns'); T=('fixture',H,'b','ns')
def rec(key,kind,a,b,v,stream=S,**kw):return Record(stream,key,kind,a,b,v,H,**kw)
class TimelineTests(unittest.TestCase):
    def test_point_interval_event_boundary(self):
        rows=[rec('p0','point',0,0,0),rec('p1','point',0,0,1),rec('e','event',0,0,1),rec('i','interval',0,2,2),rec('p2','point',2,2,2)]
        qs=[(S,0),(S,1),(S,2),(S,3),(T,0)]
        self.assertEqual(query(rows,qs),oracle(rows,qs));self.assertEqual(query(rows,qs,indexed=True),oracle(rows,qs));self.assertEqual([len(a or ()) for a in query(rows,qs)],[4,1,1,0,0])
    def test_missing_and_quarantine_not_zero(self):
        rows=[rec('m','interval',0,3,0,status='MISSING'),rec('q','point',3,3,1,status='QUARANTINED')]
        a=query(rows,[(S,1),(S,3),(S,4)],indexed=True);self.assertEqual(a[0][0].status,'MISSING');self.assertEqual(a[1][0].status,'QUARANTINED');self.assertIsNone(a[2])
    def test_commit_chain(self):
        a=rec('c0','commit',0,1,1,before_pin=H,after_pin=P);b=rec('c1','commit',1,2,2,predecessor='c0',before_pin=P,after_pin=Q)
        self.assertEqual(validate([b,a]),(b,a))
        for bad in [replace(b,before_pin=R),replace(b,version=3),replace(b,start=0),replace(b,predecessor='unknown'),replace(b,stream=T),replace(b,predecessor=None),replace(b,support='{}',support_pin=pin({}))]:
            with self.assertRaises(ValueError):validate([a,bad])
        with self.assertRaises(ValueError):validate([replace(a,predecessor='c1'),b])
    def test_bad_inputs(self):
        a=rec('x','point',1,1,0)
        for rows in [[a,a],[a,replace(a,payload_pin=P)],[replace(a,start=True)],[replace(a,kind='interval')],[replace(a,predecessor='x')],[replace(a,stream=('fixture',H,'a',''))],[replace(a,status='UNKNOWN'),replace(a,support='{}'),replace(a,source_state_pin='bad')]]:
            with self.assertRaises(ValueError):validate(rows)
        for req in [(S,-1),(S,True),(S,1.0),(('fixture',H,[], 'ns'),1)]:
            with self.assertRaises(ValueError):query([a],[req])
    def test_seeded(self):
        rng=random.Random(157)
        for i in range(200):
            rows=[]
            for k in range(rng.randrange(1,40)):
                a=rng.randrange(20);kind=rng.choice(['point','event','interval']);b=a+rng.randrange(1,6) if kind=='interval' else a
                rows.append(rec(str(k),kind,a,b,k,rng.choice([S,T])))
            qs=[(rng.choice([S,T]),rng.randrange(25)) for _ in range(30)];rng.shuffle(rows)
            self.assertEqual(query(rows,qs),oracle(rows,qs));self.assertEqual(query(rows,qs,indexed=True),oracle(rows,qs))
    def test_archive_aliases(self):
        rows=archive_rows();self.assertEqual(sum(r.status=='MISSING' for r in rows),100);self.assertEqual(sum(r.status=='QUARANTINED' for r in rows),2)
        self.assertEqual(sum(r.kind=='event' for r in rows),2);self.assertEqual(sum(r.kind=='commit' for r in rows),0)
