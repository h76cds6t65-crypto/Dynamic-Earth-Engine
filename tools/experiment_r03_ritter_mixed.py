"""R03 common-support Ritter diagnostic; original solver and reference unchanged."""
import json,sys
from fractions import Fraction as F
from math import fsum,hypot,sqrt
from src.mixed_exchange_candidate import multistrip_geometry
from src.e018_subcycle import extensive,subcycle_bed
from src.r02_nonflat_feedback import audit_sided
from src.swe_reference_candidate import Case,ritter_cell_averages

H=.05

def membership(m,n):
    out=[[] for _ in range(n)]
    for i,k in enumerate(m.keys):out[int(k.split('/')[0].split('c')[1])].append(i)
    return tuple(tuple(v) for v in out)

def project(m,x,n,*,indexed=True,groups=None):
    if groups is None:groups=membership(m,n) if indexed else tuple(tuple(i for i,k in enumerate(m.keys) if int(k.split('/')[0].split('c')[1])==c) for c in range(n))
    return tuple(tuple(float(sum(x[i][d] for i in g)/sum(F(m.areas[i]) for i in g)) for d in range(3)) for g in groups)

def trial(side,count):
    n=10000//side; rows=1000//side
    mask={(r,c) for r in range(rows) for c in (n//2-1,n//2)}
    m=multistrip_geometry(rows,n,side,mask)
    groups=membership(m,n);wet={i for group in groups[:n//2] for i in group}
    x=extensive(m,tuple((H if i in wet else 0.,0.,0.) for i in range(len(m.keys))),tuple(F(0) for _ in m.keys));initial=x
    dt=F(1,count);z=(F(0),)*len(x);out=[];wall=[F(0)]*2;force=[F(0)]*2;checks=0;cfl=0.;done=0
    for t in (.5,1.):
        try:y,log=subcycle_bed(m,x,dt,count//2,z,ratio=1)
        except (ValueError,ArithmeticError) as e:return dict(side_mm=side,count=count,cells=len(x),completed_steps=done,error=str(e),rows=out),None
        w,b,c=audit_sided(m,log);checks+=c;done+=len(log);cfl=max(cfl,max(q[-1] for q in log));x=y
        for d in range(2):wall[d]+=w[d];force[d]+=b[d]
        assert sum(v[0] for v in x)==sum(v[0] for v in initial)
        assert all(v[3]==0 for v in x)
        assert all(sum(v[d+1] for v in x)==wall[d]+force[d] for d in range(2))
        a=project(m,x,n);assert a==project(m,x,n,indexed=False)
        h,q=ritter_cell_averages(Case(n,10.,H,t));dx=10/n
        out.append(dict(t=t,depth_l1=fsum(abs(v[0]-w) for v,w in zip(a,h))/fsum(h),vector_l1=fsum(hypot(v[1]-w,v[2]) for v,w in zip(a,q))/fsum(abs(w) for w in q),threshold_mismatch_m=sum((v[0]>=.01*H)!=(w>=.01*H) for v,w in zip(a,h))*dx,tail_columns=sum(v[0]>0 and w==0 for v,w in zip(a,h)),positive_right_edge_m=max((i+1)*dx for i,v in enumerate(a) if v[0]>0),analytic_front_m=5+2*sqrt(9.81*H)*t,tail_volume_m3=fsum(v[0]*dx for v,w in zip(a,h) if w==0)))
    return dict(side_mm=side,count=count,cells=len(x),completed_steps=done,local_checks=checks,max_cfl=cfl,rows=out), (m,x,n)

def science():
    results=[trial(s,256)[0] for s in (1000,500,250)]
    complete=all('error' not in r for r in results)
    gates= dict(complete=complete,finest_15pct=False,strict_decrease=False,front_2dx=False)
    if complete:
        gates.update(finest_15pct=all(q[k]<=.15 for q in results[-1]['rows'] for k in ('depth_l1','vector_l1')),strict_decrease=all(a['rows'][i][k]>b['rows'][i][k] for a,b in zip(results,results[1:]) for i in (0,1) for k in ('depth_l1','vector_l1')),front_2dx=all(q['threshold_mismatch_m']<=.5 for q in results[-1]['rows']))
    return dict(scope='axis-aligned closed mixed grid, parent-column support; no formal gate',cases=results,diagnostic_gates=gates,mid_finer_time=trial(500,512)[0],formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(trial(int(sys.argv[1]),int(sys.argv[2]))[0] if len(sys.argv)>1 else science(),sort_keys=True))
