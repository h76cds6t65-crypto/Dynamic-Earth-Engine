"""Same initial fine state and same I58 physics, two half- vs four quarter-steps."""
import argparse,json,sqlite3,time
from pathlib import Path
from fractions import Fraction as F
from contextlib import closing
from run_common import preflight,source,mask,load_audit,sha,need

def run(a):
    preflight(a)
    from bounded import BoundedSurface,pin,fraction,mass,NG
    from src.r02_epoch_ledger import token
    from diagnose_cfl import rate_for
    original=sha(a.parent_db);need(original==a.parent_sha,'parent bytes')
    m=BoundedSurface(source(a.source,4),mask(4));audit,_=load_audit(a.overlay/'test_bounded.py')
    with closing(sqlite3.connect(a.parent_db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        h,raw=db.execute('SELECT hash,body FROM epoch_events ORDER BY seq DESC LIMIT 1').fetchone();b=json.loads(raw);need(pin(b)==h and token(b)==tuple(json.loads(a.head)),'parent head');s=b['state']
    for _ in range(3):
        n,r=m(s,'advance',dict(opening=pin(s),dt_ns=1000000));audit(m,s,n,r);s=n
    need(s['tick']==99000000 and pin(s)=='d7a405f32ea9d50ebf23f6c227f5bfe1779f0701bbc0c6a94d2125be080442c5','I62 diagnostic pin')
    runs={};states={}
    for dt,count in [(500000,2),(250000,4)]:
        old=s;cf=[];t=time.perf_counter()
        for _ in range(count):
            n,r=m(old,'advance',dict(opening=pin(old),dt_ns=dt));audit(m,old,n,r);cf.append(r['cfl']);old=n
        need(old['tick']==100000000,'matched end');states[dt]=old;runs[dt]=dict(steps=count,max_cfl=max(cf),state_pin=pin(old),export_ng=str(fraction(old['solid_out'])*NG),seconds=time.perf_counter()-t)
    x,l=m.validate(states[500000]);y,k=m.validate(states[250000]);diff={}
    for label,p,q in [('surface_m3',[v[0] for v in x],[v[0] for v in y]),('pore_m3',[v[2] for v in l],[v[2] for v in k]),('suspended_kg',[v[3] for v in x],[v[3] for v in y]),('bed_kg',[mass(v[0]+v[1]) for v in l],[mass(v[0]+v[1]) for v in k]),('qx',[v[1] for v in x],[v[1] for v in y]),('qy',[v[2] for v in x],[v[2] for v in y])]:
        l1=sum(abs(u-v) for u,v in zip(p,q,strict=True));den=sum(abs(v) for v in q);diff[label]=dict(l1=float(l1),relative_l1=float(l1/den) if den else None)
    aex=fraction(states[500000]['solid_out'])-fraction(s['solid_out']);bex=fraction(states[250000]['solid_out'])-fraction(s['solid_out']);diff['window_export_kg']=dict(half=float(aex),quarter=float(bex),absolute_difference=float(abs(aex-bex)),relative_difference=float(abs(aex-bex)/bex) if bex else None)
    need(sha(a.parent_db)==original,'source changed');print(json.dumps(dict(start_ns=s['tick'],end_ns=100000000,opening_pin=pin(s),runs=runs,diff=diff,scope='short same-model temporal diagnostic, no error budget acceptance, no new commits'),indent=2,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('overlay','base','base_archive','carbon','i59','i61','source','parent_db'):p.add_argument(k,type=Path)
    p.add_argument('parent_sha');p.add_argument('head');run(p.parse_args())
