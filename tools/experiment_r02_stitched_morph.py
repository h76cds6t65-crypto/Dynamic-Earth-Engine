"""Fixed topology stitched patch morphodynamics; real workers optional."""
import json,os,sys
from fractions import Fraction as F
from hashlib import sha256
from src.e018_subcycle import extensive
from src.r02_nonflat_feedback import advance_wetdry,bed_geometry
from src.r02_stitched_morph import advance
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import canonical
from tools.experiment_r02_epoch_physics import fixtures as base
from tools.experiment_r02_epoch_workers import pools

DT=F(1,4000)


def fixtures():
    for i,(pair,_,c,old) in enumerate(base()):
        m=c.mesh;a=tuple(map(F,m.areas));b=tuple(2*v for v in a)
        z=tuple(F(k%4,128) for k in range(len(a)))
        d=tuple(v-mass/(1600*area) for v,mass,area in zip(z,b,a))
        u=tuple((float(F(1,4)-v),.08 if i%2==0 else .012,0.) if row[0] else (0.,0.,0.) for v,row in zip(z,old))
        x=extensive(m,u,tuple(F(h)*area*2 if i%2 else F(0) for (h,_,_),area in zip(u,a)))
        p=tuple(g[1] for g in bed_geometry(m,b,d))
        yield pair,m,x,b,p,d


def run_case(fixture,workers=None,reuse=False):
    pair,m,x,b,p,d=fixture;rows=[];counts=dict(checks=0,seams=0,nonzero=0,rise=0,fall=0,fill=0,release=0,rewet=0)
    for k in range(2):
        r,audit,pids=advance(pair,m,x,b,p,d,DT,tick=k*500000,workers=workers,reuse_geometry=reuse)
        assert r==advance_wetdry(m,x,b,p,d,DT,reuse_geometry=reuse)
        if workers is not None:assert len(pids)==2 and os.getpid() not in pids
        y,bn,pn,log,rec,prs,z0,z1,*_=r
        for key,v in audit.items():counts[key]+=v
        counts['rise']+=sum(v>u for u,v in zip(z0,z1));counts['fall']+=sum(v<u for u,v in zip(z0,z1))
        counts['fill']+=sum(v[1]>0 for v in prs);counts['release']+=sum(v[0]>0 for v in prs)
        counts['rewet']+=sum(not u[0] and bool(v[0]) for u,v in zip(x,y))
        rows.append(sha256(canonical(wire((y,bn,pn,log,prs,z0,z1))).encode()).hexdigest())
        x,b,p=y,bn,pn
    return dict(counts=counts,pins=rows)


def science(processes=False):
    cases=[]
    if processes:
        with pools() as workers:
            for f in fixtures():cases.append(run_case(f,workers))
    else:
        for f in fixtures():cases.append(run_case(f))
    totals={k:sum(r['counts'][k] for r in cases) for k in cases[0]['counts']}
    assert totals['rise'] and totals['fall'] and totals['fill'] and totals['release'] and totals['rewet'] and totals['nonzero']
    return dict(cases=cases,totals=totals,windows=2*len(cases),microsteps=4*len(cases),scope='stitched fixed topology closed synchronous morphodynamics')

if __name__=='__main__':print(json.dumps(science('--workers' in sys.argv),sort_keys=True))
