"""Read-only incremental physical replay, bound to a previously replayed pinned archive.
Local research evidence, not an authority opening or independent full replay.
"""
import hashlib,json,sqlite3,sys,tempfile,zipfile,time
from pathlib import Path
from src import m1_coast_durable as d
from src.m0 import canonical,digest
from m1_coast_transport import Transport
ANCHOR='18d10bad89ed76931c5ff3a9f3ce9d97b692d7bdeddc03e2d22503cd8e6e4f40'
TARGET='3fb4c5794b79e1882289d99751101be76d57c91abd029dd1062ad19162b64692'
ANCHOR_DB='3b2dae6af7684aaf97c102d037e327a5151d7a02e7155f7e80f6230eaf9dfc3a'
ANCHOR_STATE='c88ada011dc8d93c4873ce889459cdaf8c608e647bbfad78ed0a762a972d1b87'
ANCHOR_CHAIN='291bf5196f14b7ba3603882f3db22cc3f2588bf076bbc223e403f878843f5d21'
SOURCE_PINS={d.__file__:'59a7565310025871ba25845117e8cf1558ad86ca',str(Path(__file__).with_name('m1_coast_transport.py')):'e2ec63ff4d90c010b7ec2ffb4000d0edd019b04b'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def open_ro(path):return sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
def inspect(db):
    need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'integrity')
    need(not db.execute('PRAGMA foreign_key_check').fetchall(),'foreign key')
    raw,chain,ident=db.execute('SELECT state,chain,identity FROM state21').fetchone();s=json.loads(raw)
    need(ident==canonical(d.identity(4)) and raw==canonical(s),'identity/state encoding');d.verify(s,4)
    rows=list(db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version'))
    need([(v,r) for v,_,_,_,r,_ in rows]==list(db.execute('SELECT version,receipt FROM outbox21 ORDER BY version')),'outbox')
    prev=d.ZERO
    for i,(v,a,k,p,r,h) in enumerate(rows,1):
        cmd=json.loads(p);rec=json.loads(r);need((v,k,p,r)==(i,cmd['key'],canonical(cmd),canonical(rec)),'journal encoding');prev=digest([prev,a,cmd,rec]);need(h==prev,'journal chain')
    need(len(rows)==s['version'] and prev==chain and json.loads(rows[-1][4])['state_hash']==digest(s),'head')
    need(not db.execute('SELECT 1 FROM checkpoint21').fetchone(),'unexpected original checkpoint')
    return s,chain,rows

def run(anchor,target,certificate,max_commands):
    d.check_sources()
    for name,pin in SOURCE_PINS.items():
        raw=Path(name).read_bytes();need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin,'source pin')
    need(sha(anchor.read_bytes())==ANCHOR and sha(target.read_bytes())==TARGET,'archive/database pin')
    with zipfile.ZipFile(anchor) as z:
        m=json.loads(z.read('SHA256_MANIFEST.json'));need(set(z.namelist())==set(m)|{'SHA256_MANIFEST.json'} and len(z.namelist())==len(m)+1,'archive inventory')
        for k,v in m.items():need(sha(z.read(k))==v,'archive payload '+k)
        raw=z.read('run/f4.sqlite');need(sha(raw)==ANCHOR_DB,'anchor DB')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'anchor.sqlite';p.write_bytes(raw)
        with open_ro(p) as db:a,ah,ar=inspect(db)
    need(a['version']==7 and a['tick']==50_000_000 and digest(a)==ANCHOR_STATE and ah==ANCHOR_CHAIN,'anchor state')
    with open_ro(target) as db:end,eh,rows=inspect(db)
    need(rows[:len(ar)]==ar,'prefix mismatch');need(end['version']==15 and end['tick']==130_000_000,'target scope')
    # A certificate records actual previous calls in a trusted local filesystem; the hash detects accidental corruption,
    # not a malicious forged history. Each certificate state is also independently bound to the pinned journal receipt.
    def body(s,h,history):return dict(schema=1,anchor=ANCHOR,target=TARGET,anchor_version=7,version=s['version'],tick=s['tick'],state=s,chain=h,history=history,scope='cumulative replay anchored to prior full replay; no authority opening')
    s,h,history=a,ah,[]
    if certificate.exists():
        cert=json.loads(certificate.read_text());proof=cert.pop('digest');need(digest(cert)==proof,'certificate digest')
        need(cert['anchor']==ANCHOR and cert['target']==TARGET and cert['anchor_version']==7,'certificate scope')
        s,h,history=cert['state'],cert['chain'],cert['history'];v=s['version'];need(7<=v<=15 and cert==body(s,h,history),'certificate schema');d.verify(s,4)
        need(h==rows[v-1][5] and digest(s)==json.loads(rows[v-1][4])['state_hash'],'certificate state/chain')
        need(history==[{'version':i,'chain':rows[i-1][5],'state_hash':json.loads(rows[i-1][4])['state_hash']} for i in range(8,v+1)],'certificate history')
    opening=s['version'];start=time.monotonic()
    if opening<end['version']:
        with Transport() as t:
            for v,actor,key,p,r,stored in rows[opening:opening+max_commands]:
                cmd=json.loads(p);s,rec=d.apply(actor,cmd,s,4);h=digest([h,actor,cmd,rec]);need((v,key,p,r,stored)==(s['version'],cmd['key'],canonical(cmd),canonical(rec),h),'physical replay mismatch')
                history.append(dict(version=v,chain=h,state_hash=digest(s)))
                cert=body(s,h,history);cert['digest']=digest(cert);temp=certificate.with_suffix('.tmp');temp.write_text(json.dumps(cert,sort_keys=True)+'\n');temp.replace(certificate)
    if s['version']==end['version']:need(s==end and h==eh,'final state')
    return dict(status='SUFFIX_REPLAY_COMPLETE' if s==end and h==eh else 'SUFFIX_REPLAY_PARTIAL',opening_version=opening,version=s['version'],tick=s['tick'],new_commands=s['version']-opening,chain=h,state_hash=digest(s),seconds=time.monotonic()-start,certificate_sha256=sha(certificate.read_bytes()) if certificate.exists() else None)
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4])),sort_keys=True))
