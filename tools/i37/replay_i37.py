"""Read-only, resumable genesis replay for pinned I36 histories; not independent host evidence."""
import hashlib,json,sqlite3,sys,time,os
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import canonical,digest
from m1_coast_transport import Transport
PINS={1:'d6e7c9053a44ce81fe58ec923fd19a5f4d97f0cb5ca6e7ce722f1aea2a91f0ea',2:'3933dd3dceab56fcf5b5946b02d1ea64d61b9055d59186198aa7506ade962fc5',4:'a81627513e993b7d105461aa69a72770f44d48a048c80fa32ffe5bebdc792739'}
MANIFEST='a7578392cdc52f7c125b7df14726d72aff5d85e81691fe23b40031cbb7d4cfb2'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def save(path,body):
    temp=path.with_suffix('.tmp');temp.write_text(canonical(dict(body,certificate_digest=digest(body)))+'\n');os.replace(temp,path)
def run(root,out,f,budget):
    m=root/'SHA256_MANIFEST.json';need(sha(m)==MANIFEST,'root manifest pin');pins=json.loads(m.read_text())
    for name,h in pins.items():
        if name.startswith(('positive/','public/')):need(sha(root/name)==h,'source pin '+name)
    d.check_sources();need(Path(d.__file__).resolve()==(root/'positive/src/m1_coast_durable.py').resolve(),'import origin')
    target=root/f'run/f{f}.sqlite';need(sha(target)==PINS[f],'target pin')
    out.mkdir(parents=True,exist_ok=True);cert=out/f'f{f}_replay.json';start=time.monotonic()
    with sqlite3.connect(target.resolve().as_uri()+'?mode=ro',uri=True) as db:
        need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'integrity');need(not db.execute('PRAGMA foreign_key_check').fetchall(),'foreign key')
        raw,endchain,ident=db.execute('SELECT state,chain,identity FROM state21').fetchone();end=json.loads(raw);d.verify(end,f)
        need(ident==canonical(d.identity(f)) and raw==canonical(end) and end['tick']==1_000_000_000,'target identity/state')
        cps={v:(s,h,q) for v,s,h,q in db.execute('SELECT version,state,chain,hash FROM checkpoint21')}
        s=d.genesis(f);h=d.ZERO;history=[]
        def body():return dict(schema=1,target_sha256=PINS[f],source_manifest_sha256=MANIFEST,runner_sha256=sha(Path(__file__)),factor=f,genesis_state_hash=digest(d.genesis(f)),state=s,chain=h,history=history,scope='locally generated genesis replay, trusted local continuation, exact full receipts; not independent host')
        if cert.exists():
            q=json.loads(cert.read_text());sig=q.pop('certificate_digest');need(sig==digest(q),'certificate digest');s,h,history=q['state'],q['chain'],q['history'];d.verify(s,f);need(q==body(),'certificate scope');need(len(history)==s['version'],'prefix length')
        v0=s['version'];need(0<=v0<=end['version'],'version range');prev=d.ZERO;expected=[]
        for v,a,k,p,r,stored in db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 WHERE version<=? ORDER BY version',(v0,)):
            cmd=json.loads(p);rec=json.loads(r);prev=digest([prev,a,cmd,rec]);need(v==len(expected)+1 and p==canonical(cmd) and r==canonical(rec) and k==cmd['key'] and prev==stored,'prefix chain');need(db.execute('SELECT receipt FROM outbox21 WHERE version=?',(v,)).fetchone()==(r,),'prefix outbox');expected.append(dict(version=v,tick=rec['tick'],chain=stored,state_hash=rec['state_hash'],receipt_sha256=hashlib.sha256(r.encode()).hexdigest()))
        need(history==expected and h==prev and (digest(s)==expected[-1]['state_hash'] if expected else s==d.genesis(f)),'certificate history/state')
        def checkpoint():
            if s['version'] in cps:need(cps[s['version']]==(canonical(s),h,digest([s,h])),'checkpoint mismatch')
        checkpoint()
        with Transport():
            for v,a,k,p,r,stored in db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 WHERE version>? ORDER BY version',(v0,)):
                if time.monotonic()-start>=budget:break
                cmd=json.loads(p);s,receipt=d.apply(a,cmd,s,f);h=digest([h,a,cmd,receipt]);need((v,k,p,r,stored)==(s['version'],cmd['key'],canonical(cmd),canonical(receipt),h),'physical replay mismatch at '+str(v));need(db.execute('SELECT receipt FROM outbox21 WHERE version=?',(v,)).fetchone()==(r,),'outbox mismatch');checkpoint()
                history.append(dict(version=v,tick=s['tick'],chain=h,state_hash=digest(s),receipt_sha256=hashlib.sha256(r.encode()).hexdigest()));save(cert,body());print(f,v,s['tick'],flush=True)
        complete=s['version']==end['version'];need(not complete or (canonical(s)==raw and h==endchain and set(cps)<=set(range(end['version']+1)) and db.execute('SELECT COUNT(*) FROM outbox21').fetchone()[0]==end['version']),'final state/outbox/checkpoints');need(sha(target)==PINS[f],'target mutated')
        result=dict(factor=f,opening_version=v0,version=s['version'],tick=s['tick'],status='FULL_GENESIS_REPLAY_PASS_LOCAL' if complete else 'PARTIAL_GENESIS_REPLAY',new_commands=s['version']-v0,chain=h,state_hash=digest(s),certificate_sha256=sha(cert) if cert.exists() else None,seconds=time.monotonic()-start)
        print(json.dumps(result,sort_keys=True),flush=True);return result
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),int(sys.argv[3]),float(sys.argv[4]))
