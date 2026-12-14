"""Research-only pinned pending transaction; original schema21 execution untouched."""
import hashlib,json,os,shutil,sqlite3,sys,time
from pathlib import Path
from unittest.mock import patch
from src import m1_coast_durable as d
from src.m0 import canonical,digest
from m1_coast_transport import Transport
from m1_coast_research_resume_v5 import inspect,need,sha,blob,source_pins,PINS


def own_pin():return blob(Path(__file__).read_bytes())
def opening(path,f,pin,full=False):
    source_pins();need(sha(path.read_bytes())==pin,'opening DB pin')
    need(not any(Path(str(path)+x).exists() for x in ('-wal','-shm','-journal')),'opening sidecar')
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        if full:s,h,_=inspect(db,f)
        else:
            raw,h,ident=db.execute('SELECT state,chain,identity FROM state21').fetchone();s=json.loads(raw)
            need(ident==canonical(d.identity(f)) and raw==canonical(s),'opening identity');d.verify(s,f)
    return s,h

def fresh(s,h,pin,f):
    end=min(s['tick']+10_000_000,1_000_000_000);need(end>s['tick'],'already complete')
    cmd=d.command(f,f'step-{end}',s['version'],'step',to=end)
    return dict(schema=1,scope='RESEARCH_EXECUTION_ONLY_PENDING_NOT_COMMITTED',source=own_pin(),factor=f,db_pin=pin,opening_hash=digest(s),opening_chain=h,command=cmd,coast=s['coast'],effects=[],counts=0)

def validate_stage(p,s,h,pin,f):
    base=fresh(s,h,pin,f);need(set(p)==set(base) and all(p[k]==base[k] for k in base if k not in ('coast','effects','counts')),'stage binding')
    tick=s['tick'];need(type(p['effects']) is list and len(p['effects'])<=10000,'stage effects')
    for e in p['effects']:
        need(set(e)=={'start','end','rejected_ns','receipt'} and e['start']==tick and tick<e['end']<=base['command']['args']['to'] and e['end']-tick<=d.CAP,'stage clock')
        tick=e['end']
    need(p['coast']['tick']==tick and p['coast']['initial']==s['coast']['initial'] and p['coast']['factor']==f,'stage state');d.c.verify(p['coast']);d.b.integer(p['counts'])
    if not p['effects']:need(p['coast']==s['coast'],'empty stage')
    return tick==base['command']['args']['to']

def load(path,expected,s,h,pin,f):
    raw=path.read_bytes();need(sha(raw)==expected,'external stage pin');p=json.loads(raw);need(raw==canonical(p).encode(),'stage encoding');validate_stage(p,s,h,pin,f);return p

def save(path,p):
    raw=canonical(p).encode();tmp=path.with_suffix('.tmp')
    with tmp.open('wb') as a:a.write(raw);a.flush();os.fsync(a.fileno())
    os.replace(tmp,path);fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return sha(raw)

def segment(p,path,max_steps):
    need(type(max_steps) is int and 1<=max_steps<=10,'step budget');end=p['command']['args']['to'];x=p['coast']
    for _ in range(max_steps):
        if x['tick']==end:break
        need(len(p['effects'])<10000,'internal step limit');start=x['tick'];dt=min(end-start,d.cfl_bound(x));need(dt>0,'CFL bound below 1ns')
        x,r,calls,paid,rejected=d.trial(x,dt);need(x['tick']==start+paid,'internal clock');p['coast']=x;p['effects'].append(dict(start=start,end=x['tick'],rejected_ns=rejected,receipt=r));p['counts']+=calls
        print('PENDING',x['tick'],save(path,p),flush=True)
    return p

def apply_stage(p,s,h,pin,f,fn):
    need(validate_stage(p,s,h,pin,f),'incomplete stage')
    def staged_advance(x,end,cached=True):
        need(x==s['coast'] and end==p['command']['args']['to'] and cached is True,'advance binding')
        return d.b.copy(p['coast']),d.b.copy(p['effects']),p['counts']
    with patch.object(d,'advance',staged_advance):return fn()

def publish(src,dst,path,expected,f,pin):
    need(not dst.exists() and not dst.is_symlink(),'destination exists');s,h=opening(src,f,pin,True);p=load(path,expected,s,h,pin,f);need(validate_stage(p,s,h,pin,f),'incomplete stage')
    with src.open('rb') as a,dst.open('xb') as b:shutil.copyfileobj(a,b)
    need(sha(dst.read_bytes())==pin,'copy pin')
    class ResearchOpening(d.World):
        def verify(self):
            with d.tx(self.db):
                raw,chain,_=self.row();need((raw,chain)==(canonical(s),h),'copy opening');return s
    w=ResearchOpening(dst,f)
    try:
        rec=apply_stage(p,s,h,pin,f,lambda:w.execute('coordinator',p['command'],s['generation']));after=w.snapshot();chain=w.row()[1]
        with d.tx(w.db):checked,ch,n=inspect(w.db,f)
        need(after==checked and chain==ch,'published head')
    finally:w.close()
    water,solid=d.b.totals(after['coast']['cells']);x=after['coast']
    return dict(status='RESEARCH_EXECUTION_ONLY_COMMITTED',factor=f,tick=after['tick'],steps=n,version=after['version'],new_steps=len(p['effects']),receipt_hash=digest(rec),state_hash=digest(after),chain=chain,db_sha256=sha(dst.read_bytes()),stage_sha256=expected,water_residual_ng=water-x['initial'][0]-x['rain']-x['sea_in']+x['sea_out'],solid_residual_ng=solid+x['solid_out']-x['initial'][1],solid_out_ng=x['solid_out'],independent_replay='NOT_RUN')

if __name__=='__main__':
    op=sys.argv[1];f=int(sys.argv[2]);src=Path(sys.argv[3]);pin=sys.argv[4];path=Path(sys.argv[5]);need(f in PINS,'factor')
    if op=='segment':
        expected=sys.argv[6];s,h=opening(src,f,pin,expected=='NEW')
        if expected=='NEW':need(not path.exists(),'stage exists');p=fresh(s,h,pin,f);save(path,p)
        else:p=load(path,expected,s,h,pin,f)
        with Transport():segment(p,path,int(sys.argv[7]))
        print(json.dumps(dict(pending_tick=p['coast']['tick'],complete=validate_stage(p,s,h,pin,f),sha256=sha(path.read_bytes()),steps=len(p['effects'])),sort_keys=True))
    elif op=='publish':print(json.dumps(publish(src,Path(sys.argv[7]),path,sys.argv[6],f,pin),sort_keys=True))
    else:raise ValueError('operation')
