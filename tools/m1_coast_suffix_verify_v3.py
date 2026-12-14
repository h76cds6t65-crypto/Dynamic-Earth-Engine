"""Physical replay of the next suffix from an externally pinned prior replayed anchor."""
import json,sys,time,sqlite3
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import canonical,digest
from m1_coast_transport import Transport
from m1_coast_research_resume_v3 import inspect,need,sha,source_pins
ANCHOR='aa939c47409c66d924dc9258c3b41acf0add0c4f97f21435f9b55d00aa32a106'
PROOF='1d596e75f40c0a1a8eaf2f2488b1e9b89a3c9f6277c627da32da4d5f30a95026'
TARGET='8daf0bc50b6d9a9ff40e0482dd57c09880d5258936b606f4432e15206d1cbf51'

def run(anchor,proof,target,destination):
    source_pins();need(not destination.exists(),'destination exists')
    for p,h in [(anchor,ANCHOR),(proof,PROOF),(target,TARGET)]:need(sha(p.read_bytes())==h,'input pin')
    p=json.loads(proof.read_text());need(p['target']==ANCHOR,'anchor proof')
    with sqlite3.connect(anchor.resolve().as_uri()+'?mode=ro',uri=True) as db:
        s,h,n=inspect(db,4);old=list(db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version'))
    need(s['tick']==160000000 and s['version']==18 and digest(s)==p['state_hash'] and h==p['chain'],'anchor head')
    with sqlite3.connect(target.resolve().as_uri()+'?mode=ro',uri=True) as db:
        end,eh,en=inspect(db,4);rows=list(db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version'))
    need(rows[:len(old)]==old and len(rows)==20 and end['tick']==180000000,'prefix/scope')
    trace=[];start=time.monotonic()
    with Transport():
        for v,a,k,raw,r,stored in rows[len(old):]:
            cmd=json.loads(raw);s,rec=d.apply(a,cmd,s,4);h=digest([h,a,cmd,rec]);need((v,k,raw,r,stored)==(s['version'],cmd['key'],canonical(cmd),canonical(rec),h),'physics mismatch')
            trace.append(dict(tick=s['tick'],version=v,state_hash=digest(s),chain=h,receipt_hash=digest(rec),steps=len(rec['effects'])))
            body=dict(scope='cumulative actual physical replay; not independent genesis replay',anchor_db=ANCHOR,anchor_proof=PROOF,target_db=TARGET,trace=trace,complete=s==end and h==eh)
            tmp=destination.with_suffix('.tmp');tmp.write_text(json.dumps(body,sort_keys=True,indent=2)+'\n');tmp.replace(destination)
            print('REPLAY',s['tick'],flush=True)
    need(s==end and h==eh,'final head');return dict(steps=sum(v['steps'] for v in trace),tick=s['tick'],proof_sha256=sha(destination.read_bytes()),seconds=time.monotonic()-start)
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:5])),sort_keys=True))
