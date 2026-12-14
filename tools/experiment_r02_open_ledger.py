"""Isolated prescribed-stage boundary experiment on original mixed geometry."""
import json
from fractions import Fraction as F
from src.e018_subcycle import extensive,hydro,subcycle_bed,subcycle_open
from src.mixed_exchange_candidate import multistrip_geometry
from src.r02_nonflat_feedback import audit_sided
from tools.experiment_m0r267_e018 import MASKS

DT=F(1,4000)


def fixtures():
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask)
        east=tuple(k for k,(i,j,L,f) in enumerate(m.faces) if j is None and f.nx==1 and f.ny==0)
        assert east and sum(F(m.faces[k][2]) for k in east)==1
        z=tuple(F(i%4,128) for i in range(len(m.keys)))
        for kind in ('equilibrium','out','in','reverse','dry'):
            u=tuple((0. if kind=='dry' else float(F(1,4)-v),0.,0.) for v in z)
            x=extensive(m,u,tuple(F(h)*F(a)*2 for (h,_,_),a in zip(u,m.areas)))
            stages={'equilibrium':(F(1,4),)*2,'out':(F(1,8),)*2,'in':(F(3,8),)*2,'reverse':(F(3,8),F(1,8)),'dry':(F(1,8),)*2}[kind]
            maps=tuple({k:(stage,F(2) if kind=='equilibrium' else F(3)) for k in east} for stage in stages)
            yield mask,kind,m,x,z,maps


def controls(m,x,z,boundary,log):
    bad=[{}, {len(m.faces):(F(1),F(0))}, {next(k for k,v in enumerate(m.faces) if v[1] is not None):(F(1),F(0))}, {next(iter(boundary)):(F(1),F(-1))}, {next(iter(boundary)):(.5,F(1))}]
    rejects=0
    for b in bad:
        try:subcycle_open(m,x,DT,2,z,b)
        except ValueError:rejects+=1
        else:raise AssertionError('bad boundary accepted')
    a,b,rs,p,cfl=log[0];rs=list(rs);k=next(k for k in boundary if rs[k][2][0]<0)
    i,j,l,r=rs[k];l=l[:3]+(l[3]-1,);r=r[:3]+(r[3]-1,);rs[k]=(i,j,l,r)
    for audit,badlog in ((lambda q:audit_sided(m,q,boundary=boundary),((a,b,tuple(rs),p,cfl),)+log[1:]),(lambda q:audit_sided(m,q),log)):
        try:audit(badlog)
        except ValueError:rejects+=1
        else:raise AssertionError('bad audit accepted')
    return rejects


def science():
    cases=[];checks=windows=rejects=0;controls_done=False
    for mask,kind,m,x,z,maps in fixtures():
        start=x;total=[F(0)]*4;wall=[F(0)]*2;force=[F(0)]*2;gross=[F(0)]*4;directions=[];cfl=0.;equiv=0
        for b in maps:
            y,log=subcycle_open(m,x,DT,2,z,b)
            assert (y,log)==subcycle_open(m,x,DT,2,z,b,cached_boundary=True);equiv+=1
            w,f,c,net,g=audit_sided(m,log,boundary=b);checks+=c;windows+=1;cfl=max(cfl,max(r[-1] for r in log))
            directions.append([float(q) for q in g])
            for d in range(4):total[d]+=net[d];gross[d]+=g[d]
            for d in range(2):wall[d]+=w[d];force[d]+=f[d]
            assert gross[0]-gross[1]==total[0] and gross[2]-gross[3]==total[3]
            for d in range(4):assert sum(v[d] for v in y)-sum(v[d] for v in start)==total[d]+(wall[d-1]+force[d-1] if d in (1,2) else 0)
            if kind=='in' and not controls_done:rejects=controls(m,x,z,b,log);controls_done=True
            x=y
        if kind=='out':assert gross[1]>0 and gross[0]==0 and gross[3]==2*gross[1]
        if kind in ('in','dry'):assert gross[0]>0 and gross[1]==0 and gross[2]==3*gross[0]
        if kind=='reverse':assert directions[0][0]>0 and directions[0][1]==0 and directions[1][1]>0 and directions[1][0]==0
        if kind=='dry':assert any(v[0]>0 for v in x) and all(v[3]==3*v[0] for v in x)
        drift=None
        if kind=='equilibrium':
            drift=max(abs(v-w) for a,b in zip(hydro(m,x),hydro(m,start)) for v,w in zip(a,b));assert drift<=1e-12
            assert all(v[3]==2*v[0] for v in x)
        cases.append(dict(mask=sorted(mask),kind=kind,gross=[float(q) for q in gross],net=[float(q) for q in total],wall=[float(q) for q in wall],bed=[float(q) for q in force],windows_gross=directions,wet_cells=sum(v[0]>0 for v in x),max_cfl=cfl,rest_drift=drift,cache_equivalence=equiv))
    return dict(scope='fixed bed synchronous prescribed-stage open boundary',cases=cases,windows=windows,microsteps=2*windows,local_checks=checks,global_checks=4*windows,rejections=rejects,formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
