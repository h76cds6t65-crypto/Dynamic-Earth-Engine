"""Short prescribed-stage moving-bed and pore experiment, not calibrated coast."""
import json
from fractions import Fraction as F
from src.e018_subcycle import extensive,subcycle_open
from src.mixed_exchange_candidate import multistrip_geometry
from src.r02_nonflat_feedback import advance_open,bed_geometry
from tools.experiment_m0r267_e018 import MASKS

DT=F(1,4000)


def fixtures():
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask);a=tuple(map(F,m.areas))
        east=tuple(k for k,(i,j,L,f) in enumerate(m.faces) if j is None and f.nx==1 and f.ny==0)
        for kind in ('reverse','erosive','film','dry'):
            z=tuple(F(1,4)-F(1,2**20) if kind=='film' else F(i%4,128) for i in range(len(a)))
            h=tuple(F(0) if kind=='dry' else F(1,4)-v for v in z)
            b=tuple(2*v for v in a);d=tuple(v-mass/(1600*area) for v,mass,area in zip(z,b,a))
            u=tuple((float(v),.08 if kind=='erosive' else 0.,0.) for v in h)
            x=extensive(m,u,tuple(F(0) if kind=='erosive' else 2*v*area for v,area in zip(h,a)))
            p=tuple(F(0) if kind=='film' else g[1] for g in bed_geometry(m,b,d))
            stages={'reverse':(F(3,8),F(1,8)),'erosive':(F(1,8),)*2,'film':(F(1,4),F(3,8)),'dry':(F(1,8),)*2}[kind]
            maps=tuple({k:(s,F(0) if kind=='erosive' else F(3)) for k in east} for s in stages)
            yield mask,kind,m,x,b,p,d,z,maps


def science():
    cases=[];windows=checks=0
    for mask,kind,m,x,b,p,d,z,maps in fixtures():
        start=x,b,p;net=[F(0)]*4;gross=[F(0)]*4;wall=[F(0)]*2;force=[F(0)]*2;removed=[F(0)]*2
        rows=[];error=None;changed=None
        for k,bd in enumerate(maps):
            try:r=advance_open(m,x,b,p,d,DT,bd)
            except (ValueError,ArithmeticError) as e:
                error=f'{type(e).__name__}: {e}';break
            y,bnew,pnew,log,rec,prs,z0,z1,w,f,c,dry,status,n,g=r
            if k:
                try:_,old=subcycle_open(m,x,DT,2,z,bd);changed=tuple(q[2] for q in old)!=tuple(q[2] for q in log)
                except (ValueError,ArithmeticError) as e:changed=f'rejected old-bed control: {e}'
            for j in range(4):net[j]+=n[j];gross[j]+=g[j]
            for j in range(2):wall[j]+=w[j];force[j]+=f[j];removed[j]+=sum(q[j+2] for q in prs)
            assert sum(v[0] for v in y)+sum(pnew)==sum(v[0] for v in start[0])+sum(start[2])+net[0]
            assert sum(v[3] for v in y)+sum(bnew)==sum(v[3] for v in start[0])+sum(start[1])+net[3]
            assert all(sum(v[j+1] for v in y)-sum(v[j+1] for v in start[0])==wall[j]+force[j]+net[j+1]-removed[j] for j in range(2))
            assert gross[0]-gross[1]==net[0] and gross[2]-gross[3]==net[3]
            assert all(v[0] or not any(v[1:]) for v in y)
            rows.append(dict(gross=list(map(float,g)),rise=sum(t>s for s,t in zip(z0,z1)),fall=sum(t<s for s,t in zip(z0,z1)),fill=sum(q[1]>0 for q in prs),release=sum(q[0]>0 for q in prs),dried=sum(bool(a[0] and not v[0]) for a,v in zip(x,y)),rewet=sum(bool(not a[0] and v[0]) for a,v in zip(x,y)),dry_deposit=sum(q>0 for q in dry),dry_deposit_kg=float(sum(dry)),max_rise_m=float(max(t-s for s,t in zip(z0,z1))),min_change_m=float(min(t-s for s,t in zip(z0,z1))),unsupported_shallow=status.count('UNSUPPORTED_SHALLOW'),dry_source=status.count('DRY')))
            x,b,p=y,bnew,pnew;windows+=1;checks+=c
        cases.append(dict(mask=sorted(mask),kind=kind,rows=rows,error=error,old_bed_receipts_changed=changed,net=list(map(float,net)),gross=list(map(float,gross))))
    return dict(scope='isolated prescribed-stage moving bed and pore feedback',cases=cases,windows=windows,microsteps=2*windows,local_hydro_checks=checks,global_checks=4*windows,formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
