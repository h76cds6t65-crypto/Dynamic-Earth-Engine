import math,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import adaptive_coast as a
from batch_ledger import token,Ledger

def rate(model,s,dt):
    v=200 if s['tick']<1000000 else 401
    return v,v*dt/10**9

class Model:
    def __init__(self):self.fail=None
    def __call__(self,s,k,q):
        dt=q['dt_ns'];c=rate(self,s,dt)[1]
        if s['tick']==self.fail:raise ValueError('non-CFL failure')
        if c>.4:raise ValueError('CFL')
        return {'tick':s['tick']+dt},{'cfl':c}

class Tests(unittest.TestCase):
    def test_schedule_and_invalid(self):
        with patch.object(a,'rate_for',rate):
            self.assertEqual(a.choose(None,{'tick':0},1500000)[0],1000000)
            self.assertEqual(a.choose(None,{'tick':1000000},2000000)[0],500000)
            self.assertEqual(a.choose(None,{'tick':1500000},1750001)[0],250001)
            for value in (0,1000001,True):
                with self.assertRaises(ValueError):a.choose(None,{'tick':0},1000000,value)
        for v in (float('nan'),float('inf'),-1):
            with patch.object(a,'rate_for',lambda *args:(v,v)):
                with self.assertRaisesRegex(ValueError,'invalid CFL'):a.choose(None,{'tick':0},1000000)
        with patch.object(a,'rate_for',lambda *args:(1e10,1.0)):
            with self.assertRaisesRegex(ValueError,'minimum ns'):a.choose(None,{'tick':0},1000000)
    def test_replay_and_rollback(self):
        with tempfile.TemporaryDirectory() as d,patch.object(a,'rate_for',rate):
            p=Path(d)/'db';m=Model();l=a.ledger_class()(p,{'tick':0},m);h=token(l.genesis());h,s=l.advance_to(h,2000000,1);self.assertEqual(h[:3],(1,0,1000000));before=p.read_bytes();m.fail=1500000
            with self.assertRaisesRegex(ValueError,'non-CFL'):l.advance_to(h,2000000,2)
            self.assertEqual(before,p.read_bytes());self.assertIsNone(l._prefix);m.fail=None
            h,s=l.advance_to(h,2000000,2);self.assertEqual(h[:3],(3,0,2000000));self.assertEqual([x['closing_ns'] for x in s],[1500000,2000000]);l.close()
            l=Ledger(p,{'tick':0},Model());self.assertEqual(token(l.verify(h)),h);l.close()
    def test_stale_and_tamper(self):
        with tempfile.TemporaryDirectory() as d,patch.object(a,'rate_for',rate):
            p=Path(d)/'db';l=a.ledger_class()(p,{'tick':0},Model());g=token(l.genesis());h,_=l.advance_to(g,1000000,1);before=p.read_bytes()
            with self.assertRaisesRegex(ValueError,'external head'):l.advance_to(g,2000000,1)
            self.assertEqual(before,p.read_bytes());h,_=l.advance_to(h,1500000,1)
            with sqlite3.connect(p) as db:db.execute("UPDATE epoch_events SET body='{}' WHERE seq=1")
            before=p.read_bytes()
            with self.assertRaisesRegex(ValueError,'verified prefix'):l.advance_to(h,2000000,1)
            self.assertEqual(before,p.read_bytes());l.close()
if __name__=='__main__':unittest.main(verbosity=2)
