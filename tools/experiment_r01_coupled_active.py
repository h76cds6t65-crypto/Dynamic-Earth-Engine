"""Integrated synthetic cap and native mixed/all-interior support controls."""
import json
from fractions import Fraction as F
from src.r01_coupled_window import coupled,aggregate_fused
from src.r01_matched_flux import prepare,Run
from src.e018_subcycle import extensive,subcycle_exact,hydro
from tools.experiment_m0r267_e018 import MASKS,init


def manufactured():
    s=prepare(2,3,500,MASKS[0]);m=s.mesh;k=s.strips[0][3]
    x=tuple((F(10),F(0),F(0),F(20)) for _ in m.keys)
    def run(values):
        state=x;log=[]
        for w in map(F,values):
            rs=[];y=[list(v) for v in state]
            for n,(i,j,_,_) in enumerate(m.faces):
                z=(w,w/3,-w/7,2*w) if n==k else (F(0),)*4
                if z[0]:assert abs(w)<=state[i if w>0 else j][0]
                rs.append((i,j,z))
                for d,v in enumerate(z):
                    y[i][d]-=v
                    if j is not None:y[j][d]+=v
            y=tuple(map(tuple,y));assert all(v[0]>0 and v[3]==2*v[0] for v in y)
            log.append((state,y,tuple(rs),hydro(m,y),0.));state=y
        return Run(s.topology,1,0,500000//len(values),x,tuple(log))
    low=run([1,1]);ref=run([6,-6,6,0]);zero=run([5,-5,5,-5]);high=run([6,-6,6,-6,0,0,0,0]);bad=run([6,-6,6,-6])
    rows=[]
    for a,b,want in ((low,ref,F(4,5)),(zero,high,F(0))):
        y,rs,alpha,n=coupled(s,a,b,500000);assert alpha==want and n==1
        assert all(v[3]==2*v[0] and v[0]>0 for v in y)
        assert tuple(map(sum,zip(*y)))==tuple(map(sum,zip(*x)))
        target_gross=aggregate_fused(m,b)[k][1]
        debt=tuple(t-v for t,v in zip(target_gross,rs[k][3]))
        assert any(debt)
        rows.append(dict(alpha=str(alpha),selected=n,unresolved=[str(v) for v in rs[k][-1]],unresolved_gross=[str(v) for v in debt]))
    try:coupled(s,bad,high,500000)
    except ValueError as e:assert 'infeasible baseline' in str(e)
    else:raise AssertionError('bad gross accepted')
    return rows


def energy(m,x):
    return sum((a[1]**2+a[2]**2)/(2*a[0])+F(981,100)*a[0]**2/(2*F(area)) for a,area in zip(x,m.areas))


def science():
    controls=manufactured();rows=[];steps=checks=0
    for mask in MASKS:
        s=prepare(2,3,500,mask);m=s.mesh
        for kind in ('moving','strong'):
            if kind=='moving':u,z=init(m,kind);n=4
            else:
                u=tuple((.2+.02*(i%3),.08,.03*(-1)**i) for i in range(len(m.keys)))
                z=tuple(2*F(v[0])*F(a) for v,a in zip(u,m.areas));n=8
            genesis=extensive(m,u,z);dt=F(1,4000);fine=dt/4
            base,bl=subcycle_exact(m,genesis,dt,2*n);ref,rl=subcycle_exact(m,genesis,fine,8*n);steps+=10*n
            l1=lambda q:[float(sum(abs(v[d]-w[d]) for v,w in zip(q,ref))) for d in range(4)]
            row=dict(mask=sorted(mask),kind=kind,windows=n,baseline_l1=l1(base),energy_initial=float(energy(m,genesis)),energy_baseline=float(energy(m,base)),energy_reference=float(energy(m,ref)),baseline_wall=[float(sum(v[d] for _,_,rs,_,_ in bl for i,j,v in rs if j is None)) for d in (1,2)],reference_wall=[float(sum(v[d] for _,_,rs,_,_ in rl for i,j,v in rs if j is None)) for d in (1,2)])
            for mode in ('mixed','interior'):
                x=genesis;walls=[F(0)]*4;alphas=[];cfl=0.;up=0;selected=0
                for k in range(n):
                    _,al=subcycle_exact(m,x,dt,2);_,hl=subcycle_exact(m,x,fine,8);steps+=10
                    a=Run(s.topology,1,k*500000,250000,x,al);b=Run(s.topology,1,k*500000,62500,x,hl)
                    y,rs,alpha,count=coupled(s,a,b,500000,all_interior=mode=='interior');selected+=count
                    assert all(v[3]==2*v[0] and v[0]>0 for v in y)
                    for d in range(4):
                        walls[d]+=sum(v[d] for i,j,v,_,_ in rs if j is None)
                        assert sum(v[d] for v in y)-sum(v[d] for v in genesis)+walls[d]==0;checks+=1
                    alphas.append(str(alpha));cfl=max(cfl,max(q[-1] for q in al+hl));up+=energy(m,y)>energy(m,x);x=y
                row[mode]=dict(l1=l1(x),alphas=alphas,selected=selected,wall=[float(walls[d]) for d in (1,2)],energy=float(energy(m,x)),energy_increase_windows=up,max_cfl=cfl)
            rows.append(row)
    return dict(scope='NATIVE_SUPPORT_DIAGNOSTIC_AND_MANUFACTURED_ACTIVE_CAP',manufactured=controls,manufactured_rejects=1,cases=rows,physical_steps=steps,exact_global_checks=checks,formal='NOT_RUN',r02='NOT_ACTIVATED')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
