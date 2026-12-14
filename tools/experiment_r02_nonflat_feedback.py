import json,sys
from fractions import Fraction as F
from src.mixed_exchange_candidate import multistrip_geometry
from src.e018_subcycle import subcycle_exact,subcycle_bed,extensive,hydro
from src.r02_bed_exchange import source
from src.r02_nonflat_feedback import advance,bed_geometry,pore_transfer,audit_sided
from tools.experiment_m0r267_e018 import MASKS,init

DT=F(1,4000)


def fixtures():
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask)
        for kind in ('rest','moving','thin','erosive'):
            b=tuple(F(1,10**10) if kind=='thin' else F(a)*2 for a in m.areas)
            # Dyadic nonflat initial bed, immutable datum compensates initial thickness.
            z=tuple(F(i%4,128) for i in range(len(m.keys)))
            datum=tuple(v-mass/(1600*F(a)) for v,mass,a in zip(z,b,m.areas))
            u=tuple((float(F(1,4)-v),0. if kind=='rest' else (.08 if kind=='erosive' else .012),0.) for v in z)
            s=tuple(F(0) if kind=='erosive' else F(h)*F(a)*2 for (h,_,_),a in zip(u,m.areas))
            x=extensive(m,u,s);p=tuple(v[1] for v in bed_geometry(m,b,datum))
            yield mask,kind,m,x,b,p,datum


def controls():
    v=(F(2),F(4),F(-2),F(3))
    y,p,r=pore_transfer(v,F(1),F(1),F(1,2))
    assert y==(F(5,2),F(4),F(-2),F(3)) and p==F(1,2) and r==(F(1,2),F(0),F(0),F(0))
    y,p,r=pore_transfer(v,F(0),F(1),F(1))
    assert y==(F(1),F(2),F(-1),F(3)) and p==1
    rejects=0
    for args in ((v,F(0),F(0),F(3)),(v,F(2),F(1),F(1)),(v,F(-1),F(1),F(1))):
        try:pore_transfer(*args)
        except ValueError:rejects+=1
        else:raise AssertionError('bad pore accepted')
    return rejects


def science():
    rows=[];rest=[];flat=0;steps=windows=local=receipts=global_checks=0
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask)
        for kind in ('rest','pulse','moving'):
            u,s=init(m,kind);x=extensive(m,u,s)
            a,al=subcycle_exact(m,x,DT,8);b,bl=subcycle_bed(m,x,DT,8,(F(0),)*len(x))
            assert a==b
            assert all(ar[0]==br[0] and ar[1]==br[1] and ar[3:]==br[3:] and ar[2]==tuple((i,j,l) for i,j,l,r in br[2]) and all(l==r for _,_,l,r in br[2]) for ar,br in zip(al,bl))
            flat+=1
        z=tuple(F(i%4,128) for i in range(len(m.keys)));u=tuple((float(F(1,4)-v),0.,0.) for v in z);x=extensive(m,u,tuple(F(2)*F(w[0])*F(a) for w,a in zip(u,m.areas)))
        y,log=subcycle_bed(m,x,DT,8,z);audit_sided(m,log)
        err=max(abs(v-w) for a,b in zip(hydro(m,y),u) for v,w in zip(a,b));assert err<=1e-12
        rest.append(float(err))
    for mask,kind,m,x,b,p,datum in fixtures():
        start=x,b,p;frozen_z=tuple(g[0] for g in bed_geometry(m,b,datum));frozen_x=x;frozen_b=b
        counts=[0,0,0,0]; changed=0;walls=[F(0)]*2;forces=[F(0)]*2;removed=[F(0)]*2;maxrise=F(0);maxfall=F(0)
        for n in range(2):
            if n:
                _,old_log=subcycle_bed(m,x,DT,2,frozen_z)
            y,bnew,pnew,log,rec,prs,z0,z1,wall,force,c=advance(m,x,b,p,datum,DT)
            # Fixed geometry/pores is a counterfactual, not a consistent pore trajectory.
            moved,_=subcycle_bed(m,frozen_x,DT,2,frozen_z)
            frozen_x,frozen_b,*_=source(m,moved,frozen_b,2*DT)
            if n:changed+=tuple(q[2] for q in log)!=tuple(q[2] for q in old_log)
            assert z0==tuple(g[0] for g in bed_geometry(m,b,datum))
            assert z1==tuple(g[0] for g in bed_geometry(m,bnew,datum))
            for q,z,t in zip(prs,z0,z1):
                counts[0]+=t>z;counts[1]+=t<z;counts[2]+=q[0]>0;counts[3]+=q[1]>0
                maxrise=max(maxrise,t-z);maxfall=min(maxfall,t-z)
            for d in range(2):walls[d]+=wall[d];forces[d]+=force[d];removed[d]+=sum(r[d+2] for r in prs)
            assert sum(v[0] for v in y)+sum(pnew)==sum(v[0] for v in start[0])+sum(start[2])
            assert sum(v[3] for v in y)+sum(bnew)==sum(v[3] for v in start[0])+sum(start[1])
            for d in range(2):assert sum(v[d+1] for v in y)-sum(v[d+1] for v in start[0])==walls[d]+forces[d]-removed[d]
            x,b,p=y,bnew,pnew;steps+=4;windows+=1;local+=c;receipts+=len(rec);global_checks+=4
        assert changed==1
        if kind=='erosive':assert counts[1]>0 and counts[2]>0
        rows.append(dict(mask=sorted(mask),kind=kind,rise_rows=counts[0],fall_rows=counts[1],release_rows=counts[2],fill_rows=counts[3],same_state_changed_windows=changed,max_rise_m=float(maxrise),max_fall_m=float(maxfall),fixed_control_l1=[float(sum(abs(a[d]-b[d]) for a,b in zip(x,frozen_x))) for d in range(4)]))
    return dict(scope='isolated fully wet fan8 sequential feedback',cases=rows,flat_exact_cases=flat,nonflat_rest_max_error=max(rest),microsteps=steps,feedback_windows=windows,source_receipts=receipts,exact_local_hydro_component_checks=local,exact_global_checks=global_checks,pore_controls=2,pore_rejections=controls(),formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
