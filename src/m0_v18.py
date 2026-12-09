"""M2f profile isolation and read-only projection, schema18; synthetic fixture."""
import json, os, sqlite3, pathlib, tempfile
from src.m0 import canonical,digest,Rejected,MAX
from src.m0_v2 import connect,tx
from src.spacetime import ns,Frames,Frame
from src import road_natural as natural, road_villages as villages, road_logistics as logistics, health, demography, road_land as land
from src.coupling import apply_flux, available, verify_reservations, verify_boundaries, empty_boundaries
PROFILES=('civil','natural')
def identity(profile):
    if type(profile) is not str or profile not in PROFILES: raise Rejected('profile')
    return {'world':'two-village-fixture' if profile=='civil' else 'natural-fixture','branch':'m2f-alpha1','schema':18,'profile':profile}
IDENT=identity('civil')
REGISTRY={'water':{'owner':'HYD','unit':'g','total':100000},'grain':{'owner':'CIV','unit':'g','total':20000}}
ACCOUNTS={'A':'alice','B':'bob'}
MAX_PENDING=128
MAX_BATCH=64
FRAME='local-static'
ZERO='0'*64

def fail(msg): raise Rejected(msg)
def exact(x,keys):
    if type(x) is not dict or set(x)!=set(keys): fail('fields')
def integer(x,lo=0,hi=MAX):
    if type(x) is not int or not lo<=x<=hi: fail('integer range')
    return x
def tick(x):
    try: return ns(x)
    except ValueError: fail('clock')
def label(x):
    if type(x) is not str or not 0<len(x)<=128: fail('id')
    return x
def genesis(profile='civil'):
    identity(profile)
    if profile=='natural':
        return dict(profile=profile,tick=0,version=0,generation=1,stock={},pending={},boundary={},natural=natural.genesis(),civil=None,trade=None,land=None,permissions={})
    return dict(profile=profile,tick=0,version=0,generation=1,stock={'water':{'A':70000,'B':30000},'grain':{'A':12000,'B':8000}},pending={},boundary=empty_boundaries(REGISTRY),natural=natural.genesis(),civil= villages.genesis(),trade=logistics.genesis(),land=land.genesis(),permissions={a:sorted(REGISTRY) for a in ACCOUNTS.values()})
def command(key,version,op,*,profile='civil',**args): return dict(identity(profile),key=key,expected_version=version,op=op,args=args)
def movement(kind='water',source='A',destination='B',amount=1):
    return dict(kind=kind,owner=REGISTRY[kind]['owner'],unit=REGISTRY[kind]['unit'],frame=FRAME,source=source,destination=destination,amount=amount)
def validate(actor,p,profile='civil'):
    ident=identity(profile)
    label(actor); exact(p,(*ident,'key','expected_version','op','args'))
    if any(type(p[k]) is not type(v) or p[k]!=v for k,v in ident.items()): fail('identity')
    label(p['key']); integer(p['expected_version']); label(p['op'])
    if type(p['args']) is not dict: fail('args')
    try: canonical(p)
    except (TypeError,ValueError): fail('encoding')
def validate_move(m):
    exact(m,('kind','owner','unit','frame','source','destination','amount'))
    for k in ('kind','owner','unit','frame','source','destination'): label(m[k])
    r=REGISTRY.get(m['kind'])
    if not r or m['owner']!=r['owner'] or m['unit']!=r['unit'] or m['frame']!=FRAME: fail('field contract')
    if m['source'] not in ACCOUNTS or m['destination'] not in ACCOUNTS or m['source']==m['destination']: fail('accounts')
    integer(m['amount'],1)
def authorize(s,actor,m):
    validate_move(m)
    if ACCOUNTS[m['source']]!=actor or m['kind'] not in s['permissions'].get(actor,[]): fail('authorization')
def invariant(s):
    profile=s['profile']; identity(profile)
    if profile=='natural':
        if any(s[k] is not None for k in ('civil','trade','land')) or any(s[k]!={} for k in ('stock','pending','boundary','permissions')): fail('disabled civilization state')
        if s['natural']['irrigation_out_ng']!=0: fail('disabled civilization flux')
        natural.verify(s['natural'],s['tick']); return
    for k,r in REGISTRY.items():
        a=s['stock'][k]
        if set(a)!=set(ACCOUNTS) or any(type(v) is not int or not 0<=v<=MAX for v in a.values()) or sum(a.values())!=r['total']+s['boundary'][k]['in']-s['boundary'][k]['out']: fail('conservation')
    if len(s['pending'])>MAX_PENDING: fail('pending budget')
    verify_boundaries(s,REGISTRY,MAX)
    verify_reservations(s,REGISTRY,ACCOUNTS,MAX)
    natural.verify(s['natural'],s['tick']); land.verify(s['land'],s['natural'],s['tick']); villages.verify(s['civil'],s['natural'],s['tick'],s['trade'],s['land']); logistics.verify(s)
    for k,v in s['civil']['villages'].items():
        if logistics.jobs(s['trade'],k,s['tick']//villages.CYCLE*villages.CYCLE)>health.named_capacity(v['health']):fail('health named labor budget')
def apply(actor,p,prior,*,_owned_irrigation=False,_owned_grain=False,_owned_land=False,_owned_population=False,_owned_coast=False,_owned_step=False,_partition=None,_owned_trade=False,_owned_ledger=False):
    profile=prior['profile']; validate(actor,p,profile); s=json.loads(canonical(prior)); v=s['version']
    if p['expected_version']!=v or v>=MAX: fail('stale version')
    a=p['args']; op=p['op']; effects=[]
    if profile=='natural' and op not in ('step','sea_level','rotate'): fail('civilization disabled')
    if profile=='natural' and op=='step':
        exact(a,('to',))
        if actor!='coordinator': fail('coordinator required')
        end=tick(a['to'])
        if end<=s['tick']: fail('non-forward clock')
        effects.append(natural.step(s['natural'],s['tick'],end,owned_coast=_owned_coast,owned_step=_owned_step,partition=_partition)); s['tick']=end
    elif op=='schedule':
        if 'reserve' in a: exact(a,('event_id','due','priority','move','reserve'))
        else: exact(a,('event_id','due','priority','move'))
        reserve=a.get('reserve',False)
        if type(reserve) is not bool: fail('reservation type')
        e=label(a['event_id']);
        if len(e)>100: fail('event label length')
        due=tick(a['due']); priority=integer(a['priority'],0,100)
        authorize(s,actor,a['move'])
        if due<=s['tick']: fail('past or same tick')
        # Event identity includes monotonically increasing schedule version, not reused display label.
        eid=f'{v+1}:{e}'
        if len(s['pending'])>=MAX_PENDING: fail('pending budget')
        m=a['move']
        if reserve and available(s,m['kind'],m['source'])<m['amount']: fail('insufficient unreserved stock')
        s['pending'][eid]=dict(actor=actor,due=due,priority=priority,seq=v+1,move=m,reserved=reserve)
        effects.append(dict(event_id=eid,status='SCHEDULED'))
    elif op=='cancel':
        exact(a,('event_id',)); eid=label(a['event_id']); e=s['pending'].get(eid)
        if not e or (actor!=e['actor'] and actor!='admin'): fail('cancel authorization or missing')
        del s['pending'][eid]; effects.append(dict(event_id=eid,status='CANCELLED'))
    elif op=='permission':
        exact(a,('subject','kind','allow'))
        if actor!='admin': fail('admin required')
        label(a['subject']); label(a['kind'])
        if a['subject'] not in s['permissions'] or a['kind'] not in REGISTRY or type(a['allow']) is not bool: fail('permission arguments')
        kinds=set(s['permissions'][a['subject']]); (kinds.add if a['allow'] else kinds.discard)(a['kind']); s['permissions'][a['subject']]=sorted(kinds)
    elif op=='rotate':
        exact(a,());
        if actor!='admin' or s['generation']>=MAX: fail('lease admin or limit')
        s['generation']+=1
    elif op in ('advance','couple'):
        fail('active natural world requires step; legacy clock advance disabled')
    elif op in ('offer','accept','withdraw','dispatch'):
        if op=='dispatch':
            r=s['trade']['contracts'].get(a.get('contract_id')) if type(a.get('contract_id')) is str else None
            if r and actor==logistics.ACTORS[r['seller']]:
                k=r['seller']; start=s['tick']//villages.CYCLE*villages.CYCLE
                if logistics.jobs(s['trade'],k,start)>=health.named_capacity(s['civil']['villages'][k]['health']):fail('health named labor budget')
        if _owned_trade:
            from src import trade_envelope
            effects.append(trade_envelope.action(s,actor,op,a))
        else:effects.append(logistics.action(s,actor,op,a,owned_grain=_owned_grain))
    elif op in ('build','cancel_build'):
        effects.append(land.action(s,actor,op,a))
    elif op in ('birth','death','migrate','mature'):
        if op=='migrate' and actor=='coordinator':
            dest=a.get('destination');q=a.get('count')
            if type(dest) is str and dest in land.ACTORS and type(q) is int and q>0:
                if s['civil']['villages'][dest]['population']+q>land.summary(s['land'],s['natural']['sea'])[dest]['housing']:fail('insufficient dry housing')
        if _owned_population:
            effects.append(demography.owned_action(s['civil']['villages'],tuple(s['natural']['sea']),s['tick'],actor,op,a,villages.CYCLE,{k:x[0] for k,x in villages.SPEC.items()}))
        else:effects.append(demography.action(s,actor,op,a,villages.CYCLE))
    elif op=='sea_level':
        exact(a,('level_mm',))
        if actor!='coordinator': fail('coordinator required')
        effects.append(natural.change(s['natural'],s['tick'],a['level_mm'],owned_coast=_owned_coast))
    elif op=='step':
        exact(a,('to','proposals') if 'proposals' in a else ('to',))
        if actor!='coordinator': fail('coordinator required')
        end=tick(a['to'])
        if end<=s['tick']: fail('non-forward clock')
        due=sorted(((eid,e) for eid,e in s['pending'].items() if e['due']<=end),key=lambda x:(x[1]['due'],x[1]['priority'],x[1]['seq']))
        if len(due)>MAX_BATCH: fail('batch budget; split or cancel')
        if any(e['due']<end for _,e in due): fail('split at event boundary')
        villages.check_interval(s['civil'],s['tick'],end)
        logistics.check_interval(s,end)
        effects.append(natural.step(s['natural'],s['tick'],end,paved=land.paved(s['land']),owned_coast=_owned_coast,owned_step=_owned_step,partition=_partition))
        if _owned_trade:
            from src import trade_envelope
            effects.extend(trade_envelope.settle_due(s,end))
        else:effects.extend(logistics.settle_due(s,end,owned_grain=_owned_grain))
        if end==s['civil']['next_tick']:
            effects.append(villages.cycle(s['civil'],s['natural'],end,s['trade'],s['land'],owned=_owned_irrigation,owned_land=_owned_land))
        if _owned_ledger:
            from src import ledger_envelope, m0_v18
            effects.extend(ledger_envelope.publish(s,a.get('proposals'),due,end,m0_v18,has_proposals='proposals' in a))
        else:
            if 'proposals' in a:
                effects.extend(apply_flux(s,a['proposals'],end,REGISTRY,ACCOUNTS,FRAME,MAX))
            for eid,e in due:
                m=e['move']; result=dict(event_id=eid,tick=e['due'],kind=m['kind'])
                try:
                    authorize(s,e['actor'],m); stock=s['stock'][m['kind']]; n=m['amount']
                    if available(s,m['kind'],m['source'],exclude=eid)<n: fail('insufficient unreserved stock')
                    if stock[m['destination']]>MAX-n: fail('destination overflow')
                except Rejected as exc: result.update(status='FAILED',reason=str(exc))
                else:
                    stock[m['source']]-=n; stock[m['destination']]+=n
                    result.update(status='APPLIED',delta={m['source']:-n,m['destination']:n})
                del s['pending'][eid]; effects.append(result)
        s['tick']=end
    else: fail('unknown op')
    s['version']=v+1; invariant(s)
    return s,dict(identity(profile),actor=actor,key=p['key'],payload_hash=digest(p),version=s['version'],tick=s['tick'],effects=effects,state_hash=digest(s))

def replay(db,profile):
    s=genesis(profile); prev=ZERO
    cps={v:(raw,chain,h) for v,raw,chain,h in db.execute('SELECT version,state,chain,hash FROM checkpoint18')}
    def check():
        v=s['version']
        if v in cps and cps.pop(v)!=(canonical(s),prev,digest([s,prev])): fail('checkpoint mismatch')
    check()
    for v,actor,key,payload,receipt,chain in db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal18 ORDER BY version'):
        p=json.loads(payload); s,r=apply(actor,p,s)
        expected=digest([prev,actor,p,r]);
        if v!=s['version'] or key!=p['key'] or payload!=canonical(p) or receipt!=canonical(r) or chain!=expected: fail('journal mismatch')
        prev=chain; check()
    if cps: fail('checkpoint version')
    if list(db.execute('SELECT version,receipt FROM journal18 ORDER BY version'))!=list(db.execute('SELECT version,receipt FROM outbox18 ORDER BY version')): fail('outbox mismatch')
    return s,prev

class World:
    def __init__(self,path,*,profile='civil'):
        self.identity=identity(profile); self.profile=profile
        self.db=connect(path)
        try:
            with tx(self.db):
                existing={r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                tables={'state18','journal18','outbox18','checkpoint18'}
                if existing and existing!=tables: fail('foreign/incomplete schema; no migration')
                for sql in ('CREATE TABLE IF NOT EXISTS state18(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,chain TEXT NOT NULL,identity TEXT NOT NULL)', 'CREATE TABLE IF NOT EXISTS journal18(version INTEGER PRIMARY KEY,actor TEXT NOT NULL,key TEXT NOT NULL,payload TEXT NOT NULL,receipt TEXT NOT NULL,chain TEXT NOT NULL,UNIQUE(actor,key))','CREATE TABLE IF NOT EXISTS outbox18(version INTEGER PRIMARY KEY REFERENCES journal18(version),receipt TEXT NOT NULL,acked INTEGER NOT NULL DEFAULT 0 CHECK(acked IN(0,1)))','CREATE TABLE IF NOT EXISTS checkpoint18(version INTEGER PRIMARY KEY,state TEXT NOT NULL,chain TEXT NOT NULL,hash TEXT NOT NULL)'): self.db.execute(sql)
                if not existing: self.db.execute('INSERT INTO state18 VALUES(1,?,?,?)',(canonical(genesis(profile)),ZERO,canonical(self.identity)))
            self.verify()
        except BaseException: self.db.close(); raise
    def close(self): self.db.close()
    def _row(self):
        r=self.db.execute('SELECT state,chain,identity FROM state18 WHERE id=1').fetchone()
        if not r or r[2]!=canonical(self.identity): fail('identity/state')
        return r
    def snapshot(self):
        with tx(self.db): return json.loads(self._row()[0])
    def verify(self):
        with tx(self.db):
            s,h=replay(self.db,self.profile); raw,chain,_=self._row()
            if raw!=canonical(s) or h!=chain: fail('state mismatch')
            return s
    def checkpoint(self):
        with tx(self.db):
            s,chain=replay(self.db,self.profile); raw,h,_=self._row()
            if raw!=canonical(s) or h!=chain: fail('state mismatch')
            v=s['version']; h=digest([s,chain]); old=self.db.execute('SELECT state,chain,hash FROM checkpoint18 WHERE version=?',(v,)).fetchone()
            if old and old!=(raw,chain,h): fail('checkpoint mismatch')
            if not old:self.db.execute('INSERT INTO checkpoint18 VALUES(?,?,?,?)',(v,raw,chain,h))
            return h
    def execute(self,actor,p,generation,*,_crash=None):
        validate(actor,p,self.profile)
        with tx(self.db):
            raw,prev,_=self._row(); prior=json.loads(raw)
            if type(generation) is not int or generation!=prior['generation']: fail('stale lease')
            old=self.db.execute('SELECT payload,receipt FROM journal18 WHERE actor=? AND key=?',(actor,p['key'])).fetchone()
            if old:
                if old[0]!=canonical(p): fail('idempotency conflict')
                return json.loads(old[1])
            s,r=apply(actor,p,prior); h=digest([prev,actor,p,r]); v=s['version']; rr=canonical(r)
            self.db.execute('INSERT INTO journal18 VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h))
            self.db.execute('UPDATE state18 SET state=?,chain=? WHERE id=1',(canonical(s),h))
            self.db.execute('INSERT INTO outbox18(version,receipt) VALUES(?,?)',(v,rr))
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
        pending=list(self.db.execute('SELECT version,receipt FROM outbox18 WHERE acked=0 ORDER BY version'))
        for v,raw in pending:
            inbox.accept(v,raw)
            if _crash: os._exit(83)
            with tx(self.db): self.db.execute('UPDATE outbox18 SET acked=1 WHERE version=? AND receipt=?',(v,raw))
        return len(pending)

class Inbox:
    def __init__(self,path,*,profile='civil'):
        self.identity=identity(profile)
        self.db=connect(path); self.db.execute('CREATE TABLE IF NOT EXISTS inbox18(world TEXT,branch TEXT,version INTEGER,receipt TEXT NOT NULL,PRIMARY KEY(world,branch,version))')
    def close(self): self.db.close()
    def accept(self,v,raw):
        r=json.loads(raw)
        if any(r.get(k)!=x for k,x in self.identity.items()) or r.get('version')!=v or canonical(r)!=raw: fail('receiver envelope')
        k=(self.identity['world'],self.identity['branch'],v)
        with tx(self.db):
            old=self.db.execute('SELECT receipt FROM inbox18 WHERE world=? AND branch=? AND version=?',k).fetchone()
            if old and old[0]!=raw: fail('receiver conflict')
            if not old:self.db.execute('INSERT INTO inbox18 VALUES(?,?,?,?)',(*k,raw))
    def count(self): return self.db.execute('SELECT COUNT(*) FROM inbox18').fetchone()[0]

def recover_copy(source,destination,*,profile='civil'):
    ident=identity(profile)
    src=pathlib.Path(source).resolve(strict=True); dst=pathlib.Path(destination).absolute()
    if dst.exists() or dst.is_symlink(): raise FileExistsError(dst)
    fd,p=tempfile.mkstemp(prefix='.recover18-',dir=dst.parent); os.close(fd)
    try:
        original=sqlite3.connect(src.as_uri()+'?mode=ro',uri=True); db=connect(p)
        try:
            original.backup(db)
            with tx(db):
                s,h=replay(db,profile)
                row=db.execute('SELECT identity FROM state18 WHERE id=1').fetchone()
                if not row or row[0]!=canonical(ident): fail('identity')
                db.execute('UPDATE state18 SET state=?,chain=? WHERE id=1',(canonical(s),h))
        finally: db.close(); original.close()
        w=World(p,profile=profile)
        try: result=w.verify()
        finally: w.close()
        os.link(p,dst); return result
    finally: pathlib.Path(p).unlink(missing_ok=True)
