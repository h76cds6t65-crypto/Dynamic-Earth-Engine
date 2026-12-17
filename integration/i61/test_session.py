import copy, hashlib, json, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path
from fractions import Fraction as F
from session_ledger import SessionLedger
from batch_ledger import BatchLedger, Ledger, pin, token, canonical
from src.r02_epoch_physics import PhysicalModel, initial
from src.r02_independent_support import Patch, stitch
from src.r02_joint_checkpoint import context, unstock

class Counter:
    def __init__(self): self.calls=0; self.fail=None
    def __call__(self,s,k,q):
        self.calls+=1
        if s['n']==self.fail: raise ValueError('injected')
        if q['opening']!=pin(s): raise ValueError('opening')
        return {'n':s['n']+1},{'paid':1}

def rows(l): return l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()

def fixture():
    a=Patch('a',2,2,1000,(0,0),frozenset({(0,1)})); b=Patch('b',2,2,1000,(4000,0),frozenset())
    n=len(stitch(a,b)[0]); c=context(a,b,tuple(F(0) for _ in range(n)),0)
    x=tuple((F(1,10)+F(i,1000),F(0),F(0),F(1,10000)) for i in range(n))
    return initial((a,b),c,x)

class Tests(unittest.TestCase):
    def test_counter(self):
        with tempfile.TemporaryDirectory() as d:
            m,n=Counter(),Counter(); a=BatchLedger(Path(d)/'a',{'n':0},m); b=SessionLedger(Path(d)/'b',{'n':0},n)
            h=token(a.genesis()); g=token(b.genesis())
            for _ in range(4): h=a.advance_many(h,5,1000000); g=b.advance_many(g,5,1000000)
            self.assertEqual((m.calls,n.calls),(50,20));self.assertEqual(h,g);self.assertEqual(rows(a),rows(b));self.assertEqual(a.verify(h),b.verify(g));a.close();b.close()
            b=SessionLedger(Path(d)/'b',{'n':0},Counter()); b.advance_many(g,1,1000000); self.assertEqual(b.model.calls,21);b.close()
    def test_physical(self):
        with tempfile.TemporaryDirectory() as d:
            s=fixture();a=BatchLedger(Path(d)/'a',s,PhysicalModel(cached=True));b=SessionLedger(Path(d)/'b',s,PhysicalModel(cached=True));h=token(a.genesis());g=token(b.genesis())
            for _ in range(3): h=a.advance_many(h,2,1000000);g=b.advance_many(g,2,1000000)
            self.assertEqual(h,g);self.assertEqual(rows(a),rows(b));old=unstock(s['stocks']);new=unstock(b.verify(g)['state']['stocks'])
            self.assertNotEqual(old,new);self.assertEqual(tuple(sum(v[i] for v in old) for i in (0,3)),tuple(sum(v[i] for v in new) for i in (0,3)))
            a.close();b.close();z=Ledger(Path(d)/'b',s,PhysicalModel(cached=False));self.assertEqual(token(z.verify(g)),g);z.close();print('PHYSICAL',len(old),g,flush=True)
    def test_reject(self):
        for mode in ('body','hash','delete','append','coherent','stale','failure'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as d:
                p=Path(d)/'b'; m=Counter(); b=SessionLedger(p,{'n':0},m);g=b.advance_many(token(b.genesis()),3,1000000)
                with sqlite3.connect(p) as other:
                    if mode=='body':other.execute("UPDATE epoch_events SET body='{}' WHERE seq=1")
                    if mode=='hash':other.execute("UPDATE epoch_events SET hash='bad' WHERE seq=1")
                    if mode=='delete':other.execute('DELETE FROM epoch_events WHERE seq=2')
                    if mode=='append':other.execute("INSERT INTO epoch_events VALUES(4,'bad','{}')")
                    if mode=='coherent':
                        h,raw=other.execute('SELECT hash,body FROM epoch_events WHERE seq=1').fetchone(); x=json.loads(raw);x['receipt']['paid']=2;other.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=1',(pin(x),canonical(x)))
                if mode=='failure': m.fail=4
                before=p.read_bytes();bad=token(b.genesis()) if mode=='stale' else g
                with self.assertRaises(ValueError):b.advance_many(bad,3,1000000)
                self.assertEqual(p.read_bytes(),before);self.assertIsNone(b._prefix);b.close()
    def test_crash(self):
        with tempfile.TemporaryDirectory() as d:
            for mode,code,count in [('before',81,2),('after',82,5)]:
                p=Path(d)/mode;z=SessionLedger(p,{'n':0},Counter());z.close()
                x=subprocess.run([sys.executable,__file__,'crash',str(p),mode],capture_output=True,timeout=15);self.assertEqual(x.returncode,code,x.stderr.decode())
                z=Ledger(p,{'n':0},Counter());g=z._replay();self.assertEqual(g['seq'],count);self.assertEqual(z.db.execute('pragma integrity_check').fetchone(),('ok',));z.close()
if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='crash':
        z=SessionLedger(sys.argv[2],{'n':0},Counter());g=z.advance_many(token(z.genesis()),2,1000000);z.advance_many(g,3,1000000,crash=sys.argv[3]);raise RuntimeError('missing exit')
    unittest.main(verbosity=2)
