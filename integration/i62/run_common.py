"""I62: unchanged I58 physics + I60 source + I61 persistence.
An aligned one-square-metre mixed support diagnostic, not formal admission.
No solver switching or history splice. Fresh DB per resolution, original replay.
"""
import argparse
import ast
import hashlib
import json
import os
import sqlite3
import sys
import time
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from fractions import Fraction as F
import copy

# Public source blobs pinned at I61 handoff (overlay paths after staging).
PINS = {
    'src/r02_integer_solid_remap.py':'a3f49397d74a0ba8658dbeab6689689cf1c9c995',
    'src/r02_integer_solid_epoch.py':'5a17d1c8311f2599cd2eb478659af29a1a6ba327',
    'src/coast_mixed_support.py':'c8b32bc5e32f70946efa61f615023e44be9498b4',
    'src/coast_mixed_surface.py':'bb681a27e5c3a01384b56f1c133fd979dee7edc9',
    'layered.py':'55fba85e69bd6d87d9c382e4da1e0f686eca447f',
    'native_local.cjs':'a97078acd4f605197ed894d3ae7e07c229a10466',
    'coupled.py':'ea383815af9153ebb448930afcc63aba184488f7',
    'native_b.cjs':'f75075b1a1c222d9612d10305e04185d1cfacd69',
    'coast_friction.py':'ae2c1a2366722ddc48a434bdfd27854302677cf8',
    'friction.py':'147f37566a6e0785a51d9652085a35c23ec65cb5',
    'native_friction.cjs':'d844b06f2aad3c15faa7caf560a365887baf1d31',
    'bounded.py':'840c6bf2b35b0374dd6df17d9c57a740c61896d0',
    'test_bounded.py':'dc0d1b56a6a259708aa83fc0a679d8963d174299',
}
INPUTS = {
    1: ('597ab5fbb5fc4fa36f1c9c82138f182be5031d96e4d3333b9a24c76777f6f6fa','a9f4d1df60221f025eb6c64745cdda06ba9ec050208bb772db8dd5b9780971dc','f47a3f08e9cb2e90cb5a21ae40593315a908bb9938a9894a92b3b370d9a87a60'),
    2: ('0a4b24688e180976f7718e3d2f789d9edf77cda3f3b1b16d047890001bd79cf8','b391958aa1d9bbd370755ccf1a114658189b638689818f914f27094b39d488ce','d470b9099fa769d1534c55308df4b7e022035c0445e86a6a398774d87f184de9'),
    4: ('8dafd7c0db7a1edca526438cc70eaa9e376b6aeff700170083e4e7b5fca09b2e','55bd58259cf74c058d6cb10a8250931cddd402fff52669caf12da0fc4ca9b894','1dcd4cc6356af3522ba7693514bc368ddf03974cf354014dccf67c41b9f6a250'),
}
DT=1_000_000
TARGET=1000

def need(ok, msg):
    if not ok: raise ValueError(msg)

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def blob(p):
    b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def preflight(a):
    need(__debug__, 'assertions must be enabled')
    for name,want in PINS.items():need(blob(a.overlay/name)==want,'source blob mismatch: '+name)
    for path,want in [(a.carbon/'src/m1_coast_solid_carbon.py','00dbd17a2109be5aff8c4a583e757c642056d50c'),(a.i59/'batch_ledger.py','03f194735b2ad1528e620b8069d10d53069cfeca'),(a.i61/'session_ledger.py','7cc63ce5de29d61f3cf175612fe746552604fe54')]:need(blob(path)==want,'source blob mismatch: '+str(path))
    # The parent directory is the verified extracted I33 archive. Check every positive member against its archive manifest.
    manifest=json.loads((a.base.parent/'SHA256_MANIFEST.json').read_text())
    need(len(manifest)==438,'I33 manifest count')
    names={k:v for k,v in manifest.items() if k.startswith('positive/')}
    need(len(names)==380,'I33 positive count')
    for k,v in names.items():need(sha(a.base.parent/k)==v,'I33 source mismatch: '+k)
    # Pinned archive digest anchors the manifest rather than trusting a rewritten local list.
    need(sha(a.base_archive)=='73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98','I33 archive pin')
    import zipfile
    with zipfile.ZipFile(a.base_archive) as z:need(z.read('SHA256_MANIFEST.json')==(a.base.parent/'SHA256_MANIFEST.json').read_bytes(),'I33 manifest pin')
    sys.path[:0]=[str(p.resolve()) for p in (a.overlay,a.carbon,a.base,a.base/'tools',a.i59,a.i61)]


def load_audit(path):
    # Extract the original two functions verbatim from the pinned I58 test file.
    # Avoid importing test_layered, which mutates argv on import. No audit logic changed.
    from bounded import BoundedSurface, bounded_pay, debt_key, SUB, MOM, F, NG, pin, fraction, mass, geometry
    from friction import kinetic
    from src.r02_epoch_ledger import canonical
    ns=locals().copy();ns.update(copy=copy,defaultdict=defaultdict)
    tree=ast.parse(path.read_text(),filename=str(path));tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('audit','stats')]
    need(len(tree.body)==2,'audit functions');exec(compile(tree,str(path),'exec'),ns);return ns['audit'],ns['stats']


def source(path,f):
    from src.r02_epoch_ledger import pin
    digest,head,state_pin=INPUTS[f];need(sha(path)==digest,'I60 input SHA')
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        need(db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall(),'input integrity')
        rows=db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall();need(len(rows)==3,'I60 event count')
        prior=None
        for i,(seq,h,raw) in enumerate(rows):
            b=json.loads(raw);need(seq==i and b['seq']==i and b['prior']==prior and h==pin(b) and b['tick']==0,'input chain');prior=h
        need(prior==head and pin(b['state'])==state_pin,'I60 head/state pin')
        s=b['state'];need(s['physical']['tick']==0 and s['physical']['coast']['factor']==f,'source clock/factor')
    need(sha(path)==digest,'source changed');return s


def mask(f):
    # Same physical region [1,2]m east and [1,2]m south, not same index at every resolution.
    return frozenset((r,c) for r in range(f,2*f) for c in range(f,2*f))


def verify_history(path, model, head, audit, stats):
    from src.r02_epoch_ledger import Ledger, token, pin
    from bounded import fraction, NG
    before=sha(path);start=time.perf_counter();l=Ledger(path,model.initial,model)
    try:
        final=l.verify(head);replay=time.perf_counter()-start
        old=model.initial;gross={k:F(0) for k in 'EDBT'};export=F(0);co=0;cancelled=0;maxima=dict(bits=0,state_bytes=0,receipt_bytes=0);n=0
        for seq,raw in l.db.execute('SELECT seq,body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            b=json.loads(raw);s=b['state'];r=b['receipt'];need(seq==n+1 and b['tick']==s['tick']==seq*DT,'event clock')
            g,_,c=audit(model,old,s,r);cancelled+=c
            for k,v in g.items():gross[k]+=v
            for k,v in stats(model,s,r).items():maxima[k]=max(maxima[k],v)
            export+=sum((fraction(v[2])*NG for _,v,_ in r['reset']),F(0));co+=sum(tag for _,_,tag in r['reset']);old=s;n+=1
        need(n==head[0] and old==final['state'] and export==fraction(old['solid_out'])*NG and co==old['carbon_out'],'export audit')
        need(l.db.execute('pragma integrity_check').fetchone()==('ok',) and not l.db.execute('pragma foreign_key_check').fetchall(),'database integrity')
    finally:l.close()
    need(sha(path)==before,'replay altered database')
    return dict(head=head,tick_ns=head[2],state_pin=pin(old),replay_seconds=replay,receipt_audits=n,export_ng=str(export),carbon_export_ng=co,gross_kg={k:float(v) for k,v in gross.items()},cancelled_subunits=cancelled,maxima=maxima,db_sha256=before,db_bytes=path.stat().st_size)


def run(a):
    preflight(a)
    from bounded import BoundedSurface
    from src.r02_epoch_ledger import token
    from session_ledger import SessionLedger
    from batch_ledger import BatchLedger
    audit,stats=load_audit(a.overlay/'test_bounded.py')
    s=source(a.source,a.factor);m=BoundedSurface(s,mask(a.factor));need(len(m.keys)==32*a.factor*a.factor and sum(m.area)==25,'aligned support')
    need(1<=a.steps<=TARGET and 1<=a.batch<=128,'run limits');need(not a.output.exists() or a.resume is not None,'fresh destination required')
    cls=SessionLedger if a.ledger=='session' else BatchLedger
    if a.resume is None:need(not a.output.exists(),'fresh destination required');l=cls(a.output,m.initial,m);head=token(l.genesis())
    else:
        need(a.output.is_file(),'resume DB missing');head=tuple(json.loads(a.resume));need(head[2]==head[0]*DT and head[0]<=a.steps,'resume clock');l=cls(a.output,m.initial,m)
    start=time.perf_counter();failure=None;times=[]
    try:
        while head[0]<a.steps:
            # Optional external stop file requests a clean stop only at a committed batch boundary.
            if a.stop_file and a.stop_file.exists():failure='operator boundary stop';break
            count=min(a.batch,a.steps-head[0]);t=time.perf_counter()
            try:head=l.advance_many(head,count,DT)
            except (ValueError,ArithmeticError) as exc:
                failure=f'{type(exc).__name__}: {exc}';print(json.dumps(dict(factor=a.factor,rejected_count=count,head=head,failure=failure)),flush=True);break
            times.append(time.perf_counter()-t)
            print(json.dumps(dict(factor=a.factor,head=head,batch=count,seconds=times[-1]),sort_keys=True),flush=True)
    finally:l.close()
    result=verify_history(a.output,m,head,audit,stats)
    need(sha(a.source)==INPUTS[a.factor][0],'source changed')
    result.update(factor=a.factor,cells=len(m.keys),mask_parents=len(mask(a.factor)),mask_area_m2=1,native_start_ns=0,protocol='native-sea-5000-0',requested_steps=a.steps,formal_target_steps=TARGET,status='COMPLETE_DIAGNOSTIC_NOT_ADMITTED' if head[0]==TARGET else 'INCOMPLETE_NOT_ADMITTED',failure=failure,commit_seconds=sum(times),wall_seconds=time.perf_counter()-start,ledger=a.ledger,receipt_inventory_residual_exact=0)
    print(json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','source','output'):p.add_argument(k,type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('--steps',type=int,default=TARGET);p.add_argument('--batch',type=int,default=16);p.add_argument('--ledger',choices=('session','baseline'),default='session');p.add_argument('--resume',help='externally preserved exact head JSON; full opening replay required');p.add_argument('--stop-file',type=Path)
    run(p.parse_args())
