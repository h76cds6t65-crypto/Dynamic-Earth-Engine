"""Isolated trusted local M148 adapter; reuse SQLite transaction contract."""
import json,os
from src.m0 import canonical,digest,Rejected
from src.m0_v2 import connect,tx
from src.scheduler_receipt_candidate import State,step,registry_pin

TABLES={'head','journal','outbox','checkpoint'}

def raw(s):
    return canonical([s.world,s.registry_pin,s.version,s.tick,s.deadlines,s.stocks,sorted(s.seen),s.history])

def decode(r):
    w,p,v,t,d,b,i,h=json.loads(r)
    return State(w,p,v,t,tuple(d),tuple(map(tuple,b)),frozenset(i),tuple(map(tuple,h)))

class World:
    def __init__(self,path,reg,genesis):
        self.reg=reg;self.genesis=genesis
        if genesis.history or genesis.seen or genesis.registry_pin!=registry_pin(reg):raise Rejected('genesis')
        self.identity=digest(['natural-durable-v1',raw(genesis)])
        self.db=connect(path)
        try:
            with tx(self.db):
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if tables and tables!=TABLES:raise Rejected('foreign schema')
                if not tables:
                    for sql in ('CREATE TABLE head(id INTEGER PRIMARY KEY CHECK(id=1),identity TEXT,state TEXT,pin TEXT)', 'CREATE TABLE journal(version INTEGER PRIMARY KEY,key TEXT UNIQUE,payload TEXT,receipt TEXT,pin TEXT)', 'CREATE TABLE outbox(version INTEGER PRIMARY KEY REFERENCES journal(version),receipt TEXT)', 'CREATE TABLE checkpoint(version INTEGER PRIMARY KEY,pin TEXT)'):
                        self.db.execute(sql)
                    self.db.execute('INSERT INTO head VALUES(1,?,?,?)',(self.identity,raw(genesis),genesis.pin))
                self._verify()
        except BaseException:
            self.db.close();raise
    def close(self):self.db.close()
    def _head(self):
        r=self.db.execute('SELECT identity,state,pin FROM head WHERE id=1').fetchone()
        if not r or r[0]!=self.identity:raise Rejected('identity')
        return r[1:]
    def _verify(self):
        s=self.genesis;cps=dict(self.db.execute('SELECT * FROM checkpoint'))
        def check():
            if s.version in cps and cps.pop(s.version)!=s.pin:raise Rejected('checkpoint')
        check()
        for v,k,p,r,h in self.db.execute('SELECT * FROM journal ORDER BY version'):
            cmd=json.loads(p);n,rr=step(self.reg,s,cmd)
            if (v,k,p,r,h)!=(s.version+1,cmd['id'],canonical(cmd),rr,n.pin) or n.version!=v:raise Rejected('journal')
            s=n;check()
        if cps or self._head()!=(raw(s),s.pin):raise Rejected('head/checkpoint')
        if list(self.db.execute('SELECT version,receipt FROM journal ORDER BY version'))!=list(self.db.execute('SELECT * FROM outbox ORDER BY version')):raise Rejected('outbox')
        return s
    def verify(self):
        with tx(self.db):return self._verify()
    def checkpoint(self):
        with tx(self.db):
            s=self._verify();self.db.execute('INSERT OR IGNORE INTO checkpoint VALUES(?,?)',(s.version,s.pin));return s.pin
    def execute(self,cmd,*,indexed=True,crash=None):
        if crash not in (None,'before','after'):raise ValueError('crash hook')
        with tx(self.db):
            if indexed and type(cmd) is dict and type(cmd.get('id')) is str:
                row=self.db.execute('SELECT payload,receipt FROM journal WHERE key=?',(cmd['id'],)).fetchone()
                if row:
                    if row[0]!=canonical(cmd):raise Rejected('transaction conflict')
                    return row[1]
            r,h=self._head();s=decode(r)
            if s.pin!=h:raise Rejected('head pin')
            n,receipt=step(self.reg,s,cmd)
            if n==s:return receipt
            self.db.execute('INSERT INTO journal VALUES(?,?,?,?,?)',(n.version,cmd['id'],canonical(cmd),receipt,n.pin))
            self.db.execute('INSERT INTO outbox VALUES(?,?)',(n.version,receipt))
            self.db.execute('UPDATE head SET state=?,pin=? WHERE id=1',(raw(n),n.pin))
            if crash=='before':os._exit(81)
        if crash=='after':os._exit(82)
        return receipt
