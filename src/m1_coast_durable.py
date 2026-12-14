"""Schema21 coastal candidate: exact-clock bounded steps and atomic journal, not activated."""
import hashlib, json, math, os
from pathlib import Path
from src import m1_authority_coast as c, m1_authority_bridge as b, m0_v19 as old
from src.m0 import canonical, digest, Rejected, MAX
from src.m0_v2 import connect, tx

CAP=1_000_000
MAX_COMMAND=10_000_000
ZERO='0'*64
need=b.need
PINS={c.__file__:'4b61a97def21534fa9ad17e77f8f6ad6b3a4b6ec',str(c.WORKER):'f4321bef61bc77790118cb49f7eb11f307c9196f',b.__file__:'7f036b061687ebac205dbbaa36351f71e2e3a91f'}


def check_sources():
    for name,pin in PINS.items():
        raw=Path(name).read_bytes(); need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'source pin')


def identity(factor):
    need(type(factor) is int and factor in (1,2,4),'factor')
    return dict(old.identity('natural'),branch=f'm1-coast-durable-v1-f{factor}',schema=21)


def config(factor):
    return dict(identity=identity(factor),material=b.config()['material'],source_blobs=sorted(PINS.values()),kernel=b.PIN,cap_ns=CAP,command_ns=MAX_COMMAND,cfl=.18,retry_limit=16,boundary='connected-reservoir',rain='10g/m2/s-carried')


def genesis(factor):
    cfg=config(factor); x=c.genesis(factor)
    return dict(config=cfg,config_hash=digest(cfg),initial=x['initial'],version=0,generation=1,tick=0,coast=x)


def verify(s,factor):
    need(set(s)=={'config','config_hash','initial','version','generation','tick','coast'},'state schema')
    cfg=config(factor); need(s['config']==cfg and s['config_hash']==digest(cfg),'config pin')
    for k in ('version','generation','tick'):b.integer(s[k])
    need(s['generation']>0 and s['tick']==s['coast']['tick'] and s['coast']['factor']==factor,'clock/factor')
    need(s['initial']==c.genesis(factor)['initial']==s['coast']['initial'],'genesis totals')
    c.verify(s['coast'])


def cfl_bound(s):
    """Conservative upper wave speed: opening q/h plus maximum post-rain depth."""
    area=(1/s['factor'])**2; dx=1/s['factor']; rate=0.; sea=set(s['sea'])
    for v in s['cells']:
        h=v['water_ng']/(c.RHO*c.KG*area)
        rain=0 if v['id'] in sea else (v['rain_rem']+10*CAP*(1000//s['factor'])**2)//10**6
        hr=h+rain/(c.RHO*c.KG*area)
        u=(abs(v['q'][0])+abs(v['q'][1]))/h if h else 0.
        rate=max(rate,u+2*math.sqrt(9.81*hr))
    if not rate:return CAP
    return min(CAP,math.floor(.18*dx/rate*1e9))


def trial(s,dt,cached=True):
    """Retry only a genuine kernel CFL rejection; preserve all other errors."""
    rejected=[]
    for _ in range(16):
        need(dt>0,'CFL minimum')
        try:
            x,r,calls=c.step(s,dt,cached);return x,r,calls,dt,rejected
        except Rejected as e:
            if '\nError: CFL\n' not in str(e):raise
            rejected.append(dt);dt//=2
    raise Rejected('CFL retry limit')


def advance(s,end,cached=True):
    b.integer(end);need(0<end-s['tick']<=MAX_COMMAND,'command duration')
    x=s; receipts=[]; counts=0
    while x['tick']<end:
        need(len(receipts)<10000,'internal step limit')
        dt=min(end-x['tick'],cfl_bound(x));need(dt>0,'CFL bound below 1ns')
        start=x['tick'];x,r,calls,paid,rejected=trial(x,dt,cached);counts+=calls
        need(x['tick']==start+paid,'internal clock')
        receipts.append(dict(start=start,end=x['tick'],rejected_ns=rejected,receipt=r))
    return x,receipts,counts


def command(factor,key,version,op,**args):return dict(identity(factor),key=key,expected_version=version,op=op,args=args)


def validate(actor,p,factor):
    ident=identity(factor);need(type(p) is dict and all(type(p.get(k)) is type(v) and p[k]==v for k,v in ident.items()),'candidate identity')
    old.validate(actor,dict(p,**old.identity('natural')),'natural')
    need(p['op'] in ('step','sea_level','rotate'),'candidate operation')


def apply(actor,p,s,factor):
    validate(actor,p,factor);verify(s,factor);need(p['expected_version']==s['version']<MAX,'stale version')
    x=b.copy(s);a=p['args'];op=p['op'];effects=[]
    if op=='rotate':
        need(actor=='admin' and not a and x['generation']<MAX,'lease owner');x['generation']+=1
    elif op=='sea_level':
        need(actor=='coordinator' and set(a)=={'level_mm'},'sea owner/fields');x['coast'],r=c.change(s['coast'],a['level_mm']);effects=[dict(kind='sea_level',receipt=r)]
    else:
        need(actor=='coordinator' and set(a)=={'to'},'step owner/fields');x['coast'],r,_=advance(s['coast'],a['to']);x['tick']=x['coast']['tick'];effects=r
    x['version']+=1;verify(x,factor)
    return x,dict(identity(factor),actor=actor,key=p['key'],payload_hash=digest(p),version=x['version'],tick=x['tick'],effects=effects,state_hash=digest(x))


class World:
    def __init__(self,path,factor):
        check_sources();self.factor=factor;self.identity=identity(factor);self.db=connect(path)
        try:
            with tx(self.db):
                tables={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")};need(not tables or tables=={'state21','journal21','outbox21','checkpoint21'},'foreign schema')
                for sql in ('CREATE TABLE IF NOT EXISTS state21(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,chain TEXT NOT NULL,identity TEXT NOT NULL)','CREATE TABLE IF NOT EXISTS journal21(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL,UNIQUE(actor,key))','CREATE TABLE IF NOT EXISTS outbox21(version INTEGER PRIMARY KEY REFERENCES journal21(version),receipt TEXT NOT NULL)','CREATE TABLE IF NOT EXISTS checkpoint21(version INTEGER PRIMARY KEY,state TEXT NOT NULL,chain TEXT NOT NULL,hash TEXT NOT NULL)'):self.db.execute(sql)
                if not tables:self.db.execute('INSERT INTO state21 VALUES(1,?,?,?)',(canonical(genesis(factor)),ZERO,canonical(self.identity)))
            self.verify()
        except BaseException:self.db.close();raise
    def close(self):self.db.close()
    def row(self):
        r=self.db.execute('SELECT state,chain,identity FROM state21 WHERE id=1').fetchone();need(r and r[2]==canonical(self.identity),'database identity');return r
    def snapshot(self):
        with tx(self.db):return json.loads(self.row()[0])
    def replay(self):
        s=genesis(self.factor);prev=ZERO;cps={v:(raw,h,d) for v,raw,h,d in self.db.execute('SELECT version,state,chain,hash FROM checkpoint21')}
        def check():
            if s['version'] in cps:need(cps.pop(s['version'])==(canonical(s),prev,digest([s,prev])),'checkpoint mismatch')
        check()
        for v,a,k,p,r,h in self.db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version'):
            cmd=json.loads(p);s,receipt=apply(a,cmd,s,self.factor);prev=digest([prev,a,cmd,receipt]);need((v,k,p,r,h)==(s['version'],cmd['key'],canonical(cmd),canonical(receipt),prev),'journal mismatch');check()
        need(not cps,'checkpoint version');need(list(self.db.execute('SELECT version,receipt FROM journal21 ORDER BY version'))==list(self.db.execute('SELECT version,receipt FROM outbox21 ORDER BY version')),'outbox mismatch')
        need(self.row()[:2]==(canonical(s),prev),'state mismatch');return s,prev
    def verify(self):
        with tx(self.db):return self.replay()[0]
    def checkpoint(self):
        with tx(self.db):
            s,h=self.replay();d=digest([s,h]);self.db.execute('INSERT OR IGNORE INTO checkpoint21 VALUES(?,?,?,?)',(s['version'],canonical(s),h,d));return d
    def execute(self,actor,p,generation,*,_crash=None):
        validate(actor,p,self.factor)
        with tx(self.db):
            raw,h,_=self.row();s=json.loads(raw);need(type(generation) is int and generation==s['generation'],'stale lease')
            row=self.db.execute('SELECT payload,receipt FROM journal21 WHERE actor=? AND key=?',(actor,p['key'])).fetchone()
            if row:need(row[0]==canonical(p),'idempotency conflict');return json.loads(row[1])
            s,r=apply(actor,p,s,self.factor);h=digest([h,actor,p,r]);rr=canonical(r);v=s['version']
            self.db.execute('INSERT INTO journal21 VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h));self.db.execute('UPDATE state21 SET state=?,chain=? WHERE id=1',(canonical(s),h));self.db.execute('INSERT INTO outbox21 VALUES(?,?)',(v,rr))
            if _crash=='before':os._exit(81)
        if _crash=='after':os._exit(82)
        return r
