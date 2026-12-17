"""Original ledger equivalence, rollback, rejection and real process exit tests."""
import subprocess, sys, tempfile, unittest
from pathlib import Path
from batch_ledger import BatchLedger, Ledger, pin, token


class Counter:
    def __init__(self, fail_at=None):self.calls=0;self.fail_at=fail_at
    def __call__(self,s,kind,q):
        self.calls+=1
        if kind!='advance' or q['opening']!=pin(s):raise ValueError('opening')
        if s['n']==self.fail_at:raise ValueError('injected failure')
        return dict(n=s['n']+1),dict(paid=1)


def rows(ledger):
    return ledger.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()


class Tests(unittest.TestCase):
    def test_equivalence(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Counter(),Counter();x=Ledger(Path(d)/'a',dict(n=0),a);y=BatchLedger(Path(d)/'b',dict(n=0),b)
            h=token(x.genesis());g=token(y.genesis())
            for i in range(10):h=x.commit(h,'advance',dict(opening=pin(dict(n=i)),dt_ns=1000000))
            g=y.advance_many(g,10,1000000)
            self.assertEqual((a.calls,b.calls),(55,10));self.assertEqual(h,g);self.assertEqual(rows(x),rows(y));self.assertEqual(x.verify(h),y.verify(g));x.close();y.close()
            print('CALLS',55,10,'HEAD',h)

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db';m=Counter(2);x=BatchLedger(path,dict(n=0),m);h=token(x.genesis());before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'injected failure'):x.advance_many(h,5,1000000)
            self.assertEqual(before,path.read_bytes());self.assertEqual(x.verify(h),x.genesis())
            for count,dt in [(0,1),(129,1),(True,1),(1,0),(1,1000001)]:
                with self.assertRaises(ValueError):x.advance_many(h,count,dt)
            m.fail_at=None;g=x.advance_many(h,3,1000000);before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'external head'):x.advance_many(h,2,1000000)
            self.assertEqual(before,path.read_bytes());x.db.execute("UPDATE epoch_events SET hash='bad' WHERE seq=1");before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'replay mismatch'):x.advance_many(g,2,1000000)
            self.assertEqual(before,path.read_bytes());x.close();print('REJECTIONS',8)

    def test_process_exit(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'db';x=BatchLedger(path,dict(n=0),Counter());h=token(x.genesis());x.close()
            for mode,code,expected in [('before',81,0),('after',82,3)]:
                proc=subprocess.run([sys.executable,__file__,'crash',str(path),mode],capture_output=True,timeout=20)
                self.assertEqual(proc.returncode,code,proc.stderr.decode())
                x=Ledger(path,dict(n=0),Counter());b=x._replay();self.assertEqual(b['seq'],expected);self.assertEqual(x.db.execute('pragma integrity_check').fetchone(),('ok',));x.close()
            print('CRASH',81,82,'RECOVERED',token(b))

if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='crash':
        x=BatchLedger(Path(sys.argv[2]),dict(n=0),Counter());x.advance_many(token(x.genesis()),3,1000000,crash=sys.argv[3]);raise RuntimeError('missing process exit')
    unittest.main(verbosity=2)
