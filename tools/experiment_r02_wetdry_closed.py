import json
from fractions import Fraction as F
from src.mixed_exchange_candidate import multistrip_geometry
from src.e018_subcycle import extensive,subcycle_bed,hydro
from src.r02_nonflat_feedback import advance_wetdry,bed_geometry,audit_sided,pore_transfer
from src.r02_exner_volume import PHI
from tools.experiment_m0r267_e018 import MASKS

DT=F(1,4000)


def fixtures():
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask);areas=tuple(map(F,m.areas));n=len(areas)
        for kind in ('film','front','mixed'):
            # One coarse cell selected through the actual geometry.
            target=next(i for i,k in enumerate(m.keys) if '/t' not in k)
            h=tuple(F(1,2**20) if kind=='film' or (kind=='mixed' and i==target) else F(0) if kind=='front' and i==target else F(1,8) for i in range(n))
            z=tuple(F(1,4)-v if kind!='front' else F(0) for v in h)
            b=tuple(F(1600)*a*v/PHI if kind=='mixed' and i==target else 2*a for i,(a,v) in enumerate(zip(areas,h)))
            datum=tuple(v-mass/(1600*a) for v,mass,a in zip(z,b,areas))
            x=extensive(m,tuple((float(v),0.,0.) for v in h),tuple(F(2)*v*a if kind!='mixed' else F(0) for v,a in zip(h,areas)))
            p=tuple(F(0) if kind=='film' or (kind=='mixed' and i==target) else g[1] for i,g in enumerate(bed_geometry(m,b,datum)))
            yield mask,kind,m,x,b,p,datum,target


def controls():
    v=(F(2),F(4),F(-2),F(3))
    y,p,r=pore_transfer(v,F(0),F(0),F(3),wetdry=True)
    assert y==(F(0),F(0),F(0),F(3)) and p==2 and r==(F(0),F(2),F(4),F(-2))
    y,p,r=pore_transfer((F(0),)*4,F(1),F(1),F(1,2),wetdry=True)
    assert y==(F(1,2),F(0),F(0),F(0)) and p==F(1,2)
    rejects=0
    for a in ((v,F(1),F(0),F(1)),((F(0),F(1),F(0),F(0)),F(0),F(0),F(1)),((F(0),F(0),F(0),F(1)),F(0),F(0),F(1))):
        try:pore_transfer(*a,wetdry=True)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid accepted')
    return rejects


def science():
    rows=[];rest=[];checks=windows=steps=0
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask);z=tuple(F(1,2) if i%4==0 else F(i%3,32) for i in range(len(m.keys)))
        u=tuple((float(max(F(0),F(1,4)-v)),0.,0.) for v in z);x=extensive(m,u,tuple(F(0) for _ in u))
        y,log=subcycle_bed(m,x,DT,8,z,ratio=1);audit_sided(m,log)
        err=max(abs(v-w) for a,b in zip(hydro(m,y),u) for v,w in zip(a,b));assert err<=1e-12
        assert all(not any(v) for a,v in zip(x,y) if not a[0]);rest.append(err)
    for mask,kind,m,x,b,p,datum,target in fixtures():
        start=x,b,p;wall=[F(0)]*2;force=[F(0)]*2;removed=[F(0)]*2;counts=dict(dried=0,rewet=0,dry_deposits=0,shallow_sources=0,dry_sources=0,unsaturated=0);dry_mass=F(0);states=[];error=None
        for k in range(2):
            try:r=advance_wetdry(m,x,b,p,datum,DT)
            except (ValueError,ArithmeticError) as exc:
                error=f'{type(exc).__name__}: {exc}';break
            y,bnew,pnew,log,rec,prs,z0,z1,w,f,c,dry,status=r
            assert r==advance_wetdry(m,x,b,p,datum,DT,cached=False)
            for a,v in zip(x,y):
                counts['dried']+=bool(a[0] and not v[0]);counts['rewet']+=bool(not a[0] and v[0]);assert v[0] or not any(v[1:])
            for q,cap in zip(pnew,bed_geometry(m,bnew,datum)):counts['unsaturated']+=q<cap[1]
            counts['dry_deposits']+=sum(q>0 for q in dry);dry_mass+=sum(dry)
            counts['shallow_sources']+=status.count('UNSUPPORTED_SHALLOW');counts['dry_sources']+=status.count('DRY')
            for d in range(2):wall[d]+=w[d];force[d]+=f[d];removed[d]+=sum(q[d+2] for q in prs)
            assert sum(v[0] for v in y)+sum(pnew)==sum(v[0] for v in start[0])+sum(start[2])
            assert sum(v[3] for v in y)+sum(bnew)==sum(v[3] for v in start[0])+sum(start[1])
            for d in range(2):assert sum(v[d+1] for v in y)-sum(v[d+1] for v in start[0])==wall[d]+force[d]-removed[d]
            states.append(dict(target_wet=bool(y[target][0]),target_depth_m=float(y[target][0]/F(m.areas[target])),dry_cells=sum(not v[0] for v in y)))
            x,b,p=y,bnew,pnew;checks+=c;windows+=1;steps+=2
        if kind=='film':assert len(states)==2 and counts['dried']==len(x) and counts['dry_deposits']==len(x)
        if kind=='front':assert len(states)==2 and counts['rewet']>=1
        rows.append(dict(mask=sorted(mask),kind=kind,windows=len(states),error=error,states=states,dry_mass_kg=float(dry_mass),**counts))
    return dict(scope='closed synchronous isolated wetdry',cases=rows,windows=windows,microsteps=steps,local_hydro_checks=checks,global_checks=windows*4,static_dry_barrier_max_error=max(rest),pore_controls=2,rejections=controls(),formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
