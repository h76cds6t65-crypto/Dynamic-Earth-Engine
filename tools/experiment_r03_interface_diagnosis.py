"""Matched column-support controls; no physical solver retuning."""
import json,sys
from fractions import Fraction as F
from math import fsum,hypot
from src.mixed_exchange_candidate import multistrip_geometry
from src.e018_subcycle import extensive,hydro,subcycle_bed,uniform_bed_diagnostic
from src.mixed_hydrostatic_candidate import rates,advance
from src.swe_2d_candidate import step
from src.r02_nonflat_feedback import audit_sided
from src.swe_reference_candidate import Case,ritter_cell_averages
from tools.experiment_r03_ritter_mixed import H,membership,project

DT=F(1,256)

def prepared(m,n):
    return tuple((g,sum(F(m.areas[i]) for i in g)) for g in membership(m,n))

def projection(x,groups):
    return tuple(tuple(float(sum(x[i][d] for i in g)/a) for d in range(3)) for g,a in groups)

def metrics(a,local_transverse,t):
    n=len(a);dx=10/n;h,q=ritter_cell_averages(Case(n,10.,H,t));den=fsum(abs(v) for v in q)
    err=[abs(v[1]-w) for v,w in zip(a,q)];near=range(n//2-1,n//2+1)
    return dict(t=t,depth_l1=fsum(abs(v[0]-w) for v,w in zip(a,h))/fsum(h),axial_l1=fsum(err)/den,vector_l1=fsum(hypot(v[1]-w,v[2]) for v,w in zip(a,q))/den,transverse_column=fsum(abs(v[2]) for v in a)/den,transverse_local=local_transverse/(den*dx),axial_near=fsum(err[i] for i in near)/den,axial_outside=fsum(v for i,v in enumerate(err) if i not in near)/den,tail_volume=fsum(v[0]*dx for v,w in zip(a,h) if not w),threshold_mismatch_m=dx*sum((v[0]>=.01*H)!=(w>=.01*H) for v,w in zip(a,h)))

def trial(side,mode):
    n=10000//side;ny=1000//side;dx=side/1000
    if mode=='rk2':
        # Reflect the closed 10m domain about its right wall and use periodic seam at x=0.
        nx=2*n;u=tuple((H if i%n<n//2 and i<n or i>=n+n//2 else 0.,0.,0.) for j in range(ny) for i in range(nx));z=(0.,)*len(u);initial=fsum(v[0] for v in u)*dx*dx;rows=[];stages=0
        for k in range(256):
            v,_=step(nx,ny,z,u,dx,dx,float(DT),9.81,muscl=True,strict=True,terrain=True,adaptive=True)
            w,_=step(nx,ny,z,v,dx,dx,float(DT),9.81,muscl=True,strict=True,terrain=True,adaptive=True)
            u=tuple(tuple(.5*(a+b) for a,b in zip(p,q)) for p,q in zip(u,w));stages+=2
            if k in (127,255):
                a=tuple(tuple(fsum(u[j*nx+i][d] for j in range(ny))/ny for d in range(3)) for i in range(n));local=fsum(abs(u[j*nx+i][2])*dx*dx for j in range(ny) for i in range(n));row=metrics(a,local,(k+1)/256);row['volume_residual_doubled']=fsum(v[0] for v in u)*dx*dx-initial;row['mirror_error']=max(abs(u[j*nx+i][d]-(-1 if d==1 else 1)*u[j*nx+nx-1-i][d]) for j in range(ny) for i in range(n) for d in range(3));rows.append(row)
        return dict(side=side,mode=mode,cells=len(u),steps=256,stages=stages,rows=rows),None
    mask={(r,c) for r in range(ny) for c in (n//2-1,n//2)} if mode.startswith('fan') else set();m=multistrip_geometry(ny,n,side,mask);groups=membership(m,n);pg=prepared(m,n);wet={i for g in groups[:n//2] for i in g};u=tuple((H if i in wet else 0.,0.,0.) for i in range(len(m.keys)));x=extensive(m,u,(F(0),)*len(u));start=x;z=(F(0),)*len(u);rows=[];checks=0;wall=[F(0)]*2;force=[F(0)]*2
    for t in (.5,1.):
        if mode.endswith('exact'):
            x,log=(subcycle_bed(m,x,DT,128,z,ratio=1) if mask else uniform_bed_diagnostic(m,x,DT,128,z));w,b,c=audit_sided(m,log);checks+=c
            for d in range(2):wall[d]+=w[d];force[d]+=b[d]
            assert sum(v[0] for v in x)==sum(v[0] for v in start) and all(v[3]==0 for v in x)
            assert all(sum(v[d+1] for v in x)==wall[d]+force[d] for d in range(2))
        else:
            for k in range(128):
                rate,f=rates(m,u,z,9.81);u,_,_,_=advance(m,u,float(DT),rate,f)
            x=extensive(m,u,(F(0),)*len(u))
        a=projection(x,pg);assert a==project(m,x,n,groups=groups);row=metrics(a,float(sum(abs(v[2]) for v in x)),t);row['volume_residual']=float(sum(v[0] for v in x)-sum(v[0] for v in start));rows.append(row)
    return dict(side=side,mode=mode,cells=len(x),steps=256,exact_checks=checks,rows=rows),(m,x,n,pg)

if __name__=='__main__':
    try:print(json.dumps(trial(int(sys.argv[1]),sys.argv[2])[0],sort_keys=True))
    except (ValueError,ArithmeticError) as e:print(json.dumps(dict(side=int(sys.argv[1]),mode=sys.argv[2],error=str(e))))
