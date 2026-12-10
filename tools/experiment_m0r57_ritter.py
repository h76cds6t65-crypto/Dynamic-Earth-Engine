import json,sys
from math import sqrt,fsum,hypot
from src.swe_reference_candidate import Case,ritter_cell_averages
from src.swe_2d_candidate import run

L,H,T,G=10.,.05,1.,9.81


def reference(n,k,m=24,t=T):
    norm=sqrt(1+k*k); N=n*m
    if 2*sqrt(G*H)*t>=L/(4*norm): raise ValueError('overlapping fans')
    wet=tuple(H if i<N//2 else 0. for i in range(N))
    if t:
        h,q=ritter_cell_averages(Case(N,L/norm,H,t,G))
        mirror=lambda i:(N//2-1-i)%N
        h=tuple(h[i]+h[mirror(i)]-wet[i] for i in range(N))
        q=tuple(q[i]-q[mirror(i)] for i in range(N))
    else: h,q=wet,(0.,)*N
    def average(a,i):
        if not k: return fsum(a[i*m:(i+1)*m])/m
        return fsum(a[(i*m+j)%N]*(min(j+.5,2*m-j-.5)/m**2) for j in range(2*m))
    band=tuple((average(h,i),average(q,i)/norm,k*average(q,i)/norm) for i in range(n))
    return tuple(band[(i+k*j)%n] for j in range(n) for i in range(n))


def errors(a,b):
    return (fsum(abs(x[0]-y[0]) for x,y in zip(a,b))/fsum(v[0] for v in b),fsum(hypot(x[1]-y[1],x[2]-y[2]) for x,y in zip(a,b))/fsum(hypot(v[1],v[2]) for v in b))


def trial(n,k,cfl=.2,*,retry_log=None):
    u=reference(n,k,t=0); ref=reference(n,k); coarse=reference(n,k,8)
    dx=L/n; audit=[]; r=run(n,n,(0.,)*(n*n),u,dx,dx,T,cfl=cfl,scheme='adaptive_rk2',audit=audit,retry_log=retry_log)
    if retry_log is not None and len(audit)!=2*r.steps: raise ArithmeticError("committed audit count")
    e=errors(r.states,ref); qe=errors(coarse,ref); threshold=.01*H
    front=sum((a[0]>=threshold)!=(b[0]>=threshold) for a,b in zip(r.states,ref))*dx**2/(2*L*sqrt(1+k*k))
    return dict(n=n,steps=r.steps,depth_l1=e[0],vector_l1=e[1],reference_delta=qe,front_equivalent_m=front,front_limit_m=2*dx,min_h=r.min_h,residual=r.residual,limited_faces=sum(a[1] for a in audit),max_speed=max(a[2] for a in audit),max_energy=max(a[3] for a in audit),wet_tail=sum(a[0]>0 and b[0]==0 for a,b in zip(r.states,ref)))


def screen(rows):
    return all(all(a[k]>b[k] for a,b in zip(rows,rows[1:])) and rows[-1][k]<=.15 for k in ('depth_l1','vector_l1')) and rows[-1]['front_equivalent_m']<=rows[-1]['front_limit_m'] and all(max(r['reference_delta'])<=.002 and r['min_h']>=0 and max(map(abs,r['residual']))<=1e-10 for r in rows)


def experiment(cfl=.2):
    cases={}
    for k in (0,1):
        rows=[]
        for n in (16,32,64):
            try: rows.append(trial(n,k,cfl))
            except (ArithmeticError,ValueError) as e:
                if cfl==.4: raise
                rows.append(dict(n=n,error=type(e).__name__+': '+str(e)))
        cases[str(k)]=rows
    passed={k:not any('error' in r for r in v) and screen(v) for k,v in cases.items()}
    return dict(cfl=cfl,cases=cases,pass_by_direction=passed,screen='PASS_BOUNDED' if all(passed.values()) else 'FAIL_BOUNDED')

if __name__=='__main__': print(json.dumps(experiment(.4 if "--original" in sys.argv else .2),sort_keys=True,separators=(',',':'),allow_nan=False))
