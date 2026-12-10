import json,unittest
from fractions import Fraction as F
from src.m0 import canonical,digest,Rejected
from src.m0_v2 import connect,tx
from src.swe_ng_bridge import quantize,advance
from src.swe_2d_candidate import step
from tools.experiment_m0r62_bridge import fixture,experiment


def submit(db,key,expected,dt,fail=False):
    # Test-only coordinator harness: reuse existing SQLite transaction helper.
    cmd=canonical([expected,dt]); h=digest(cmd)
    with tx(db):
        row=db.execute('SELECT hash,receipt FROM events WHERE id=?',(key,)).fetchone()
        if row:
            if row[0]!=h: raise Rejected('duplicate conflict')
            return json.loads(row[1])
        s=json.loads(db.execute('SELECT state FROM head').fetchone()[0])
        if s['version']!=expected: raise Rejected('stale version')
        new,r=advance(s,dt)
        db.execute('UPDATE head SET state=?',(canonical(new),))
        db.execute('INSERT INTO events VALUES (?,?,?)',(key,h,canonical(r)))
        if fail: raise RuntimeError('injected post-write rollback')
        return json.loads(canonical(r))


class Bridge(unittest.TestCase):
    def test_screen(self): self.assertEqual(experiment()['screen'],'PASS_BOUNDED')
    def test_fraction_and_reversal(self):
        w={'a':10,'b':10}; edges=(('a','b'),); debt=(F(0),); net=0; want=F(0)
        for q in (F(3,5),F(3,5),F(-3,5),F(-7,10)):
            w,debt,moves=quantize(w,edges,(q,),debt); want+=q
            net+=sum(m['amount_ng']*(1 if m['source']=='a' else -1) for m in moves)
            self.assertEqual(F(net)+debt[0],want); self.assertEqual(sum(w.values()),20)
        self.assertEqual(w,{'a':10,'b':10}); self.assertEqual(debt,(F(-1,10),))
    def test_rejections(self):
        w={'a':1,'b':5,'c':0}; edges=(('a','b'),('b','c'),('c','a'))
        with self.assertRaisesRegex(Rejected,'donor overdraw'): quantize(w,edges,(F(2),F(1),F(1)),(F(0),)*3)
        self.assertEqual(w,{'a':1,'b':5,'c':0})
        with self.assertRaises(Rejected): quantize(w,(('a','b'),('b','a')),(F(0),)*2,(F(0),)*2)
        with self.assertRaises(Rejected): advance(fixture(),10**9)
    def test_trace_equivalence(self):
        s=fixture(); u=tuple((s['water_ng'][str(i)]/250000000000000,*q) for i,q in enumerate(s['q']))
        args=(4,4,s['bed'],u,.5,.5,.01,9.81); kw=dict(muscl=True,strict=True,terrain=True,adaptive=True)
        log=[]; self.assertEqual(step(*args,**kw),step(*args,**kw,face_log=log)); self.assertEqual(len(log),1)
        self.assertEqual(sum(len(b) for b in log[0]),32)
    def test_atomic(self):
        db=connect(':memory:'); self.addCleanup(db.close)
        db.execute('CREATE TABLE head (state TEXT NOT NULL)'); db.execute('INSERT INTO head VALUES (?)',(canonical(fixture()),))
        db.execute('CREATE TABLE events (id TEXT PRIMARY KEY, hash TEXT NOT NULL, receipt TEXT NOT NULL)')
        snap=lambda: (db.execute('SELECT state FROM head').fetchone()[0],db.execute('SELECT * FROM events ORDER BY id').fetchall())
        r=submit(db,'a',0,10**7); a=snap(); self.assertEqual(submit(db,'a',0,10**7),r); self.assertEqual(snap(),a)
        for id,version,dt in (('a',0,2*10**7),('b',0,10**7),('b',1,10**9)):
            with self.assertRaises(Rejected): submit(db,id,version,dt)
            self.assertEqual(snap(),a)
        with self.assertRaisesRegex(RuntimeError,'post-write'): submit(db,'b',1,10**7,True)
        self.assertEqual(snap(),a); submit(db,'b',1,10**7)
        s=fixture()
        for _ in range(2): s,_=advance(s,10**7)
        self.assertEqual(snap()[0],canonical(s)); self.assertEqual(len(snap()[1]),2)
