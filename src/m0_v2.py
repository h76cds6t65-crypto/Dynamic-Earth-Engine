"""M0-alpha2, a new synthetic schema; no implicit alpha1 migration."""
import json, os, sqlite3
from contextlib import contextmanager
from src.m0 import canonical,digest,Rejected,GENESIS,OWNERS,MAX
from src.spacetime import ns,decode_tick
IDENT=dict(world='river-fixture',branch='main',schema=2,frame='local-static',owner='CORE',kind='water',unit='g',time_unit='ns')
FIELDS=set(IDENT)|{'source','destination','amount','expected_version','tick','key'}
def intent(key='t1',**kw):
    return dict(IDENT,source='A',destination='B',amount=1,expected_version=0,tick=1,key=key)|kw

@contextmanager
def tx(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback(); raise

def connect(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=5)
    db.execute('PRAGMA synchronous=FULL'); db.execute('PRAGMA foreign_keys=ON')
    return db

def validate(actor,p):
    if type(actor) is not str or type(p) is not dict or set(p)!=FIELDS: raise Rejected('envelope')
    if any(type(p[k]) is not type(v) or p[k]!=v for k,v in IDENT.items()): raise Rejected('identity')
    if type(p['key']) is not str or not 0<len(p['key'])<=128: raise Rejected('key')
    a,b=p['source'],p['destination']
    if type(a) is not str or type(b) is not str or a not in GENESIS or b not in GENESIS or a==b or OWNERS[a]!=actor: raise Rejected('authorization')
    for k in ('amount','expected_version'):
        if type(p[k]) is not int or not 0<=p[k]<=MAX: raise Rejected('integer range')
    if p['amount']==0: raise Rejected('zero transfer')
    try: ns(p['tick'])
    except ValueError as e: raise Rejected('clock') from e

def genesis(): return dict(tick=0,version=0,stock=GENESIS.copy())
def calculate(actor,p,state):
    validate(actor,p)
    if p['expected_version']!=state['version'] or state['version']>=MAX: raise Rejected('stale version')
    if p['tick']<=state['tick']: raise Rejected('non-forward clock')
    a,b,n=p['source'],p['destination'],p['amount']; stock=state['stock'].copy()
    if stock[a]<n: raise Rejected('insufficient stock')
    stock[a]-=n; stock[b]+=n
    if min(stock.values())<0 or sum(stock.values())!=sum(GENESIS.values()): raise Rejected('conservation')
    state=dict(tick=p['tick'],version=state['version']+1,stock=stock)
    return state,dict(state,actor=actor,key=p['key'],payload_hash=digest(p),delta={a:-n,b:n})

class World:
    def __init__(self,path):
        self.db=connect(path)
        try:
            with tx(self.db):
                existing={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if existing and 'meta2' not in existing: raise Rejected('foreign or alpha1 database; migration not supported')
                for sql in (
                    'CREATE TABLE IF NOT EXISTS meta2(id INTEGER PRIMARY KEY CHECK(id=1),tick TEXT NOT NULL,version INTEGER NOT NULL,identity TEXT NOT NULL,generation INTEGER NOT NULL)',
                    'CREATE TABLE IF NOT EXISTS stock(id TEXT PRIMARY KEY,grams INTEGER NOT NULL CHECK(grams>=0))',
                    'CREATE TABLE IF NOT EXISTS lease(generation INTEGER PRIMARY KEY,at_version INTEGER NOT NULL)',
                    'CREATE TABLE IF NOT EXISTS events(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,hash TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,generation INTEGER NOT NULL REFERENCES lease(generation),UNIQUE(actor,key))',
                    'CREATE TABLE IF NOT EXISTS outbox(version INTEGER PRIMARY KEY REFERENCES events(version),receipt TEXT NOT NULL,acked INTEGER NOT NULL DEFAULT 0 CHECK(acked IN(0,1)))',
                    'CREATE TABLE IF NOT EXISTS checkpoints(version INTEGER PRIMARY KEY,state TEXT NOT NULL,hash TEXT NOT NULL)'):
                    self.db.execute(sql)
                row=self.db.execute('SELECT identity FROM meta2 WHERE id=1').fetchone()
                if row is None:
                    if existing: raise Rejected('missing genesis')
                    self.db.execute('INSERT INTO meta2 VALUES(1,?,0,?,1)',('0',canonical(IDENT)))
                    self.db.executemany('INSERT INTO stock VALUES(?,?)',GENESIS.items())
                    self.db.execute('INSERT INTO lease VALUES(1,0)')
                elif row[0]!=canonical(IDENT): raise Rejected('identity mismatch')
            self.verify()
        except BaseException:
            self.db.close(); raise
    def close(self): self.db.close()
    def _snapshot(self):
        tick,version=self.db.execute('SELECT tick,version FROM meta2 WHERE id=1').fetchone()
        return dict(tick=decode_tick(tick),version=version,stock=dict(self.db.execute('SELECT id,grams FROM stock ORDER BY id')))
    def snapshot(self):
        with tx(self.db): return self._snapshot()
    def generation(self): return self.db.execute('SELECT generation FROM meta2 WHERE id=1').fetchone()[0]
    def rotate_lease(self):
        with tx(self.db):
            g=self.generation()+1
            if g>MAX: raise Rejected('lease overflow')
            self.db.execute('INSERT INTO lease VALUES(?,?)',(g,self._snapshot()['version']))
            self.db.execute('UPDATE meta2 SET generation=? WHERE id=1',(g,))
            return g
    def transfer(self,actor,p,generation,*,_crash=None):
        validate(actor,p); h=digest(p)
        with tx(self.db):
            if type(generation) is not int or generation!=self.generation(): raise Rejected('stale lease')
            old=self.db.execute('SELECT hash,receipt FROM events WHERE actor=? AND key=?',(actor,p['key'])).fetchone()
            if old:
                if old[0]!=h: raise Rejected('idempotency conflict')
                return json.loads(old[1])
            state,r=calculate(actor,p,self._snapshot())
            for id_,grams in state['stock'].items(): self.db.execute('UPDATE stock SET grams=? WHERE id=?',(grams,id_))
            v=state['version']; raw=canonical(r)
            self.db.execute('UPDATE meta2 SET tick=?,version=? WHERE id=1',(str(state['tick']),v))
            self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(v,actor,p['key'],h,canonical(p),raw,generation))
            self.db.execute('INSERT INTO outbox(version,receipt) VALUES(?,?)',(v,raw))
            if _crash=='before': os._exit(71)
        if _crash=='after': os._exit(72)
        return r
    def checkpoint(self):
        with tx(self.db):
            state=self._snapshot(); raw=canonical(state); v=state['version']; h=digest(state)
            old=self.db.execute('SELECT state,hash FROM checkpoints WHERE version=?',(v,)).fetchone()
            if old and old!=(raw,h): raise Rejected('checkpoint conflict')
            if not old: self.db.execute('INSERT INTO checkpoints VALUES(?,?,?)',(v,raw,h))
            return h
    def verify(self):
        with tx(self.db):
            current=self._snapshot(); leases=list(self.db.execute('SELECT generation,at_version FROM lease ORDER BY generation'))
            if not leases or leases[0]!=(1,0) or self.generation()!=len(leases): raise Rejected('lease history')
            for i,(g,v) in enumerate(leases):
                if g!=i+1 or not 0<=v<=current['version'] or (i and v<leases[i-1][1]): raise Rejected('lease history')
            state=genesis(); cps={v:(raw,h) for v,raw,h in self.db.execute('SELECT version,state,hash FROM checkpoints')}
            def check():
                v=state['version']
                if v in cps and cps.pop(v)!=(canonical(state),digest(state)): raise Rejected('checkpoint mismatch')
            check()
            gi=0
            for v,actor,key,h,p,r,g in self.db.execute('SELECT version,actor,key,hash,payload,receipt,generation FROM events ORDER BY version'):
                while gi+1<len(leases) and leases[gi+1][1]<v: gi+=1
                if g!=leases[gi][0]: raise Rejected('event lease mismatch')
                payload=json.loads(p); state,receipt=calculate(actor,payload,state)
                if v!=state['version'] or key!=payload['key'] or h!=digest(payload) or r!=canonical(receipt) or p!=canonical(payload): raise Rejected('journal mismatch')
                check()
            if cps or state!=current: raise Rejected('snapshot/checkpoint mismatch')
            if list(self.db.execute('SELECT version,receipt FROM events ORDER BY version'))!=list(self.db.execute('SELECT version,receipt FROM outbox ORDER BY version')): raise Rejected('outbox mismatch')
            return state
    def deliver(self,inbox,*,_crash=False):
        # Separate durable receiver; sender marks ack only after receiver commit.
        pending=list(self.db.execute('SELECT version,receipt FROM outbox WHERE acked=0 ORDER BY version'))
        for v,raw in pending:
            inbox.accept(v,raw)
            if _crash: os._exit(73)
            with tx(self.db): self.db.execute('UPDATE outbox SET acked=1 WHERE version=? AND receipt=?',(v,raw))
        return len(pending)

class Inbox:
    def __init__(self,path):
        self.db=connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS inbox(world TEXT,branch TEXT,version INTEGER,receipt TEXT NOT NULL,PRIMARY KEY(world,branch,version))')
    def close(self): self.db.close()
    def accept(self,v,raw):
        with tx(self.db):
            k=(IDENT['world'],IDENT['branch'],v)
            old=self.db.execute('SELECT receipt FROM inbox WHERE world=? AND branch=? AND version=?',k).fetchone()
            if old and old[0]!=raw: raise Rejected('receiver conflict')
            if not old: self.db.execute('INSERT INTO inbox VALUES(?,?,?,?)',(*k,raw))
    def count(self): return self.db.execute('SELECT COUNT(*) FROM inbox').fetchone()[0]
