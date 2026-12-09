"""Schema19 isolated delegation runtime; v18 remains the owner solver."""
import json, os, sqlite3, pathlib, tempfile
from src.m0 import canonical,digest,Rejected,MAX
from src.m0_v2 import connect,tx
from src.spacetime import Frames,Frame
from src import m0_v18 as base, delegation as d
from src.partition_reference import policy
ZERO=base.ZERO
FRAME=base.FRAME
fail=base.fail

def identity(profile):
    return dict(base.identity(profile),branch='m3a04-alpha1',schema=19)
def genesis(profile='civil'):
    return dict(base.genesis(profile),delegations={})
def command(key,version,op,*,profile='civil',**args):
    return dict(identity(profile),key=key,expected_version=version,op=op,args=args)
def validate(actor,p,profile):
    ident=identity(profile);base.exact(p,(*ident,'key','expected_version','op','args'))
    if any(type(p[k]) is not type(v) or p[k]!=v for k,v in ident.items()):fail('identity')
    base.validate(actor,dict(p,**base.identity(profile)),profile)
    if p['key'].startswith(('player:','delegated:')):fail('reserved namespace')
def invariant(s):
    base.invariant({k:v for k,v in s.items() if k!='delegations'});d.verify(s)
def apply(actor,p,prior,*,partition=None):
    partition=policy(partition)
    profile=prior['profile'];validate(actor,p,profile);s=json.loads(canonical(prior));v=s['version'];op=p['op'];a=p['args']
    if p['expected_version']!=v or v>=MAX:fail('stale version')
    if op=='delegate':effects=[d.create(s,actor,a)];s['version']=v+1
    elif op=='revoke_delegate':
        base.exact(a,('plan_id',));effects=[d.revoke(s,actor,a['plan_id'])];s['version']=v+1
    else:
        due=[]
        if op=='step':
            end=base.tick(a.get('to'));due=d.due_rows(s['delegations'],end)
            if any(x[0]<end for x in due):fail('split at delegation boundary')
        owner={k:x for k,x in s.items() if k!='delegations'}
        after,r=base.apply(actor,dict(p,**base.identity(profile)),owner,_owned_irrigation=True,_owned_grain=True,_owned_land=True,_owned_population=True,_owned_coast=True,_owned_step=True,_partition=partition,_owned_trade=True,_owned_ledger=True,_owned_direct=True);effects=r['effects'];after['delegations']=s['delegations'];s=after
        if op=='rotate':
            for k in sorted(s['delegations']):
                if any(a['status']=='PENDING' for a in s['delegations'][k]['actions']):effects.append(d.revoke(s,'admin',k))
        for _,key,i in due:s,e=d.execute(s,key,i,owned_grain=True,owned_trade=True);effects.append(e)
    invariant(s)
    return s,dict(identity(profile),actor=actor,key=p['key'],payload_hash=digest(p),version=s['version'],tick=s['tick'],effects=effects,state_hash=digest(s))

def replay(db,profile,*,partition=None):
    partition=policy(partition)
    s=genesis(profile); prev=ZERO
    cps={v:(raw,chain,h) for v,raw,chain,h in db.execute('SELECT version,state,chain,hash FROM checkpoint19')}
    def check():
        v=s['version']
        if v in cps and cps.pop(v)!=(canonical(s),prev,digest([s,prev])): fail('checkpoint mismatch')
    check()
    for v,actor,key,payload,receipt,chain in db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal19 ORDER BY version'):
        p=json.loads(payload); s,r=apply(actor,p,s,partition=partition)
        expected=digest([prev,actor,p,r]);
        if v!=s['version'] or key!=p['key'] or payload!=canonical(p) or receipt!=canonical(r) or chain!=expected: fail('journal mismatch')
        prev=chain; check()
    if cps: fail('checkpoint version')
    if list(db.execute('SELECT version,receipt FROM journal19 ORDER BY version'))!=list(db.execute('SELECT version,receipt FROM outbox19 ORDER BY version')): fail('outbox mismatch')
    return s,prev

class World:
    def __init__(self,path,*,profile='civil',partition=None):
        self.partition=policy(partition)
        self.identity=identity(profile); self.profile=profile
        self.db=connect(path)
        try:
            with tx(self.db):
                existing={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                tables={'state19','journal19','outbox19','checkpoint19'}
                if existing and existing!=tables: fail('foreign/incomplete schema; no migration')
                for sql in ('CREATE TABLE IF NOT EXISTS state19(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,chain TEXT NOT NULL,identity TEXT NOT NULL)', 'CREATE TABLE IF NOT EXISTS journal19(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL,UNIQUE(actor,key))','CREATE TABLE IF NOT EXISTS outbox19(version INTEGER PRIMARY KEY REFERENCES journal19(version),receipt TEXT NOT NULL,acked INTEGER NOT NULL DEFAULT 0 CHECK(acked IN(0,1)))','CREATE TABLE IF NOT EXISTS checkpoint19(version INTEGER PRIMARY KEY,state TEXT NOT NULL,chain TEXT NOT NULL,hash TEXT NOT NULL)'): self.db.execute(sql)
                if not existing: self.db.execute('INSERT INTO state19 VALUES(1,?,?,?)',(canonical(genesis(profile)),ZERO,canonical(self.identity)))
            self.verify()
        except BaseException: self.db.close(); raise
    def close(self): self.db.close()
    def _row(self):
        r=self.db.execute('SELECT state,chain,identity FROM state19 WHERE id=1').fetchone()
        if not r or r[2]!=canonical(self.identity): fail('identity/state')
        return r
    def snapshot(self):
        with tx(self.db): return json.loads(self._row()[0])
    def verify(self):
        with tx(self.db):
            s,h=replay(self.db,self.profile,partition=self.partition); raw,chain,_=self._row()
            if raw!=canonical(s) or h!=chain: fail('state mismatch')
            return s
    def checkpoint(self):
        with tx(self.db):
            s,chain=replay(self.db,self.profile,partition=self.partition); raw,h,_=self._row()
            if raw!=canonical(s) or h!=chain: fail('state mismatch')
            v=s['version']; h=digest([s,chain]); old=self.db.execute('SELECT state,chain,hash FROM checkpoint19 WHERE version=?',(v,)).fetchone()
            if old and old!=(raw,chain,h): fail('checkpoint mismatch')
            if not old:self.db.execute('INSERT INTO checkpoint19 VALUES(?,?,?,?)',(v,raw,chain,h))
            return h
    def execute(self,actor,p,generation,*,_crash=None):
        validate(actor,p,self.profile)
        with tx(self.db):
            raw,prev,_=self._row(); prior=json.loads(raw)
            if type(generation) is not int or generation!=prior['generation']: fail('stale lease')
            old=self.db.execute('SELECT payload,receipt FROM journal19 WHERE actor=? AND key=?',(actor,p['key'])).fetchone()
            if old:
                if old[0]!=canonical(p): fail('idempotency conflict')
                return json.loads(old[1])
            s,r=apply(actor,p,prior,partition=self.partition); h=digest([prev,actor,p,r]); v=s['version']; rr=canonical(r)
            self.db.execute('INSERT INTO journal19 VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h))
            self.db.execute('UPDATE state19 SET state=?,chain=? WHERE id=1',(canonical(s),h))
            self.db.execute('INSERT INTO outbox19(version,receipt) VALUES(?,?)',(v,rr))
            if _crash=='before': os._exit(81)
        if _crash=='after': os._exit(82)
        return r
    def observe(self):
        from src.world_projection import project
        return project(self.snapshot())
    def project(self,source,target,p,v):
        s=self.snapshot(); f=Frames(s['tick'],{'root':Frame(None),FRAME:Frame('root',(10**29,0,0))})
        pos,vel=f.transform(source,target,p,v,s['tick']); return s['tick'],pos,vel
    def deliver(self,inbox,*,_crash=False):
        pending=list(self.db.execute('SELECT version,receipt FROM outbox19 WHERE acked=0 ORDER BY version'))
        for v,raw in pending:
            inbox.accept(v,raw)
            if _crash: os._exit(83)
            with tx(self.db): self.db.execute('UPDATE outbox19 SET acked=1 WHERE version=? AND receipt=?',(v,raw))
        return len(pending)

class Inbox:
    def __init__(self,path,*,profile='civil'):
        self.identity=identity(profile)
        self.db=connect(path); self.db.execute('CREATE TABLE IF NOT EXISTS inbox19(world TEXT,branch TEXT,version INTEGER,receipt TEXT NOT NULL,PRIMARY KEY(world,branch,version))')
    def close(self): self.db.close()
    def accept(self,v,raw):
        r=json.loads(raw)
        if any(r.get(k)!=x for k,x in self.identity.items()) or r.get('version')!=v or canonical(r)!=raw: fail('receiver envelope')
        k=(self.identity['world'],self.identity['branch'],v)
        with tx(self.db):
            old=self.db.execute('SELECT receipt FROM inbox19 WHERE world=? AND branch=? AND version=?',k).fetchone()
            if old and old[0]!=raw: fail('receiver conflict')
            if not old:self.db.execute('INSERT INTO inbox19 VALUES(?,?,?,?)',(*k,raw))
    def count(self): return self.db.execute('SELECT COUNT(*) FROM inbox19').fetchone()[0]

def recover_copy(source,destination,*,profile='civil'):
    ident=identity(profile)
    src=pathlib.Path(source).resolve(strict=True); dst=pathlib.Path(destination).absolute()
    if dst.exists() or dst.is_symlink(): raise FileExistsError(dst)
    fd,p=tempfile.mkstemp(prefix='.recover19-',dir=dst.parent); os.close(fd)
    try:
        original=sqlite3.connect(src.as_uri()+'?mode=ro',uri=True); db=connect(p)
        try:
            original.backup(db)
            with tx(db):
                s,h=replay(db,profile)
                row=db.execute('SELECT identity FROM state19 WHERE id=1').fetchone()
                if not row or row[0]!=canonical(ident): fail('identity')
                db.execute('UPDATE state19 SET state=?,chain=? WHERE id=1',(canonical(s),h))
        finally: db.close(); original.close()
        w=World(p,profile=profile)
        try: result=w.verify()
        finally: w.close()
        os.link(p,dst); return result
    finally: pathlib.Path(p).unlink(missing_ok=True)
