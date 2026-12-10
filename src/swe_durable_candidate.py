"""Isolated offline durable integer-ng SWE bridge; NOT schema19 or runtime authority."""
import json
import os
from src.m0 import canonical, digest, Rejected, MAX
from src.m0_v2 import connect, tx
from src.m0_v18 import exact, integer, label, ZERO
from src.swe_ng_bridge import advance

TABLES={'swe_head','swe_journal','swe_outbox','swe_checkpoint'}
IDENT={'world':'w04-isolated-periodic','branch':'m0r85-diagnostic','schema':'swe-durable-v1','owner':'HYD','unit':'ng','time_unit':'ns'}


def command(key,version,dt_ns):
    return dict(IDENT,key=key,expected_version=version,dt_ns=dt_ns)


def validate(actor,p):
    exact(p,(*IDENT,'key','expected_version','dt_ns'))
    if actor!='coordinator' or any(type(p[k]) is not type(v) or p[k]!=v for k,v in IDENT.items()):
        raise Rejected('identity/actor')
    label(p['key']); integer(p['expected_version']); integer(p['dt_ns'],1,10**8)


def calculate(actor,p,s):
    validate(actor,p)
    if p['expected_version']!=s['version'] or s['version']>=MAX: raise Rejected('stale version')
    new,physics=advance(s,p['dt_ns'])
    if new['tick']!=s['tick']+p['dt_ns'] or new['version']!=s['version']+1 or sum(new['water_ng'].values())!=sum(s['water_ng'].values()):
        raise Rejected('bridge conservation/clock')
    return new,dict(IDENT,actor=actor,key=p['key'],payload_hash=digest(p),version=new['version'],tick=new['tick'],state_hash=digest(new),physics=physics)


class World:
    def __init__(self,path,initial):
        self.initial=json.loads(canonical(initial))
        if self.initial['version']!=0 or self.initial['tick']!=0: raise Rejected('genesis clock')
        self.identity=dict(IDENT,genesis_hash=digest(self.initial))
        self.db=connect(path)
        try:
            with tx(self.db):
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if tables and tables!=TABLES: raise Rejected('foreign schema; no migration')
                if not tables:
                    for sql in (
                        'CREATE TABLE swe_head(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,chain TEXT NOT NULL,identity TEXT NOT NULL)',
                        'CREATE TABLE swe_journal(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL,UNIQUE(actor,key))',
                        'CREATE TABLE swe_outbox(version INTEGER PRIMARY KEY REFERENCES swe_journal(version),receipt TEXT NOT NULL)',
                        'CREATE TABLE swe_checkpoint(version INTEGER PRIMARY KEY,state TEXT NOT NULL,chain TEXT NOT NULL,hash TEXT NOT NULL)'):
                        self.db.execute(sql)
                    self.db.execute('INSERT INTO swe_head VALUES(1,?,?,?)',(canonical(self.initial),ZERO,canonical(self.identity)))
            self.verify()
        except BaseException:
            self.db.close(); raise

    def close(self): self.db.close()

    def _head(self):
        row=self.db.execute('SELECT state,chain,identity FROM swe_head WHERE id=1').fetchone()
        if not row or row[2]!=canonical(self.identity): raise Rejected('head identity')
        return row[:2]

    def _replay(self):
        s=json.loads(canonical(self.initial)); prev=ZERO
        cps={v:(raw,h,checksum) for v,raw,h,checksum in self.db.execute('SELECT * FROM swe_checkpoint')}
        def check():
            if s['version'] in cps and cps.pop(s['version'])!=(canonical(s),prev,digest([s,prev])): raise Rejected('checkpoint mismatch')
        check()
        for v,actor,key,payload,receipt,chain in self.db.execute('SELECT * FROM swe_journal ORDER BY version'):
            p=json.loads(payload); s,r=calculate(actor,p,s); expected=digest([prev,actor,p,r])
            if (v,key,payload,receipt,chain)!=(s['version'],p['key'],canonical(p),canonical(r),expected): raise Rejected('journal mismatch')
            prev=expected; check()
        if cps: raise Rejected('checkpoint orphan')
        if list(self.db.execute('SELECT version,receipt FROM swe_journal ORDER BY version'))!=list(self.db.execute('SELECT * FROM swe_outbox ORDER BY version')): raise Rejected('outbox mismatch')
        if self._head()!=(canonical(s),prev): raise Rejected('head mismatch')
        return s,prev

    def verify(self):
        with tx(self.db): return self._replay()[0]

    def snapshot(self):
        with tx(self.db): return json.loads(self._head()[0])

    def checkpoint(self):
        with tx(self.db):
            s,h=self._replay(); raw=canonical(s); checksum=digest([s,h]); v=s['version']
            self.db.execute('INSERT OR IGNORE INTO swe_checkpoint VALUES(?,?,?,?)',(v,raw,h,checksum))
            return checksum

    def execute(self,actor,p,*,_crash=None):
        validate(actor,p)
        if _crash not in (None,'before','after'): raise ValueError('crash hook')
        with tx(self.db):
            raw,prev=self._head()
            old=self.db.execute('SELECT payload,receipt FROM swe_journal WHERE actor=? AND key=?',(actor,p['key'])).fetchone()
            if old:
                if old[0]!=canonical(p): raise Rejected('idempotency conflict')
                return json.loads(old[1])
            s,r=calculate(actor,p,json.loads(raw)); h=digest([prev,actor,p,r]); v=s['version']; rr=canonical(r)
            self.db.execute('INSERT INTO swe_journal VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h))
            self.db.execute('UPDATE swe_head SET state=?,chain=? WHERE id=1',(canonical(s),h))
            self.db.execute('INSERT INTO swe_outbox VALUES(?,?)',(v,rr))
            if _crash=='before': os._exit(81)
        if _crash=='after': os._exit(82)
        return json.loads(rr)
