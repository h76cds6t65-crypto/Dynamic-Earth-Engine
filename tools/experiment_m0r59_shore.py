"""Thacker-type translating parabola, strip in the existing 2D solver."""
import json
from math import sqrt,cos,sin,pi,fsum,hypot
from src.swe_2d_candidate import run
G,H,A,B=9.81,.1,.25,.1
OMEGA=sqrt(2*G*B); PERIOD=2*pi/OMEGA


def reference(n,t):
    dx=4/n; X=A*cos(OMEGA*t); v=-A*OMEGA*sin(OMEGA*t); R=sqrt(H/B)
    z=[]; u=[]; wet=[]
    for i in range(n):
        l=-2+i*dx; r=l+dx
        z.append(B*(l*l+l*r+r*r)/3)
        p=max(l-X,-R); q=min(r-X,R)
        h=(H*(q-p)-B*(q**3-p**3)/3)/dx if q>p else 0.
        u.append((h,h*v,0.)); wet.append(max(0.,q-p)/dx)
    return tuple(z)*2,tuple(u)*2,tuple(wet)*2


def trial(n):
    dx=4/n; z,u,wet=reference(n,0.); rows=[]; initial=u
    for k in range(1,5):
        audit=[]; log=[]; r=run(n,2,z,u,dx,.5,PERIOD/4,cfl=.2,scheme='adaptive_rk2',audit=audit,retry_log=log)
        _,ref,f=reference(n,k*PERIOD/4); u=r.states
        vol=fsum(v[0] for v in ref)
        rows.append(dict(quarter=k,steps=r.steps,depth_l1=fsum(abs(a[0]-b[0]) for a,b in zip(u,ref))/vol,
            vector_l1=fsum(hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(u,ref))/(vol*A*OMEGA),
            front_m=sum((a[0]>=.01*H)!=(b[0]>=.01*H) for a,b in zip(u,ref))*dx/4,
            exact_wet_area=fsum(f)*dx*.5,threshold_wet_area=sum(a[0]>=.01*H for a in u)*dx*.5,
            newly_wet=sum(a[0]<.01*H<=b[0] for a,b in zip(initial,u)),newly_dry=sum(b[0]<.01*H<=a[0] for a,b in zip(initial,u)),
            min_h=r.min_h,residual=r.residual,max_c=max(max(v[2]) for v in log if v[0]=='accept'),rejected=sum(v[0]=='reject' for v in log),limited_faces=sum(v[1] for v in audit)))
        initial=u
    return dict(n=n,rows=rows,max_depth=max(v['depth_l1'] for v in rows),max_vector=max(v['vector_l1'] for v in rows))


def experiment():
    cases=[trial(n) for n in (32,64,128)]
    ok=all(all(a[k]>b[k] for a,b in zip(cases,cases[1:])) and cases[-1][k]<=.15 for k in ('max_depth','max_vector')) and all(v['front_m']<=8/128 for v in cases[-1]['rows']) and all(v['min_h']>=0 and max(map(abs,v['residual']))<=1e-10 and v['max_c']<=.5 for c in cases for v in c['rows'])
    return dict(period_s=PERIOD,cases=cases,screen='PASS_BOUNDED' if ok else 'FAIL_BOUNDED')

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
