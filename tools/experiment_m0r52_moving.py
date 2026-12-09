"""Independent periodic steady moving-water reference; no external solver code."""
import json
from math import sin, cos, pi, sqrt, fsum
from src.swe_topography_candidate import run

G,L,T,E=9.81,10.,2.,2.
CASES={'subcritical':(1.,.15,.4),'supercritical':(.25,.025,.7)}

def fixture(name,n,quadrature=32):
    H,A,Q=CASES[name]; dx=L/n; k=2*pi/L
    def bed(x):
        h=H+A*sin(k*x)
        return E-h-Q*Q/(2*G*h*h)
    h=tuple(H+A*(cos(k*i*dx)-cos(k*(i+1)*dx))/(k*dx) for i in range(n))
    z=tuple(fsum(bed((i+(j+.5)/quadrature)*dx) for j in range(quadrature))/quadrature for i in range(n))
    return z,h,(Q,)*n

def trial(name,n):
    z,h,q=fixture(name,n); zfine,_,_=fixture(name,n,64)
    r=run(z,h,q,L/n,T,boundary_kind='periodic')
    H,A,Q=CASES[name]
    return dict(cells=n,steps=r.steps,depth_l1=fsum(abs(x-y) for x,y in zip(r.h,h))/fsum(h),
                discharge_l1=fsum(abs(x-y) for x,y in zip(r.q,q))/fsum(q),min_h=r.min_h,
                volume_residual=r.volume_residual,momentum_residual=r.momentum_residual,
                boundary_impulse=r.boundary_impulse,bed_impulse=r.bed_impulse,
                froude_range=[Q/sqrt(G*(H+A)**3),Q/sqrt(G*(H-A)**3)],
                quadrature_max_m=max(abs(a-b) for a,b in zip(z,zfine)),bed=z,reference_h=h,reference_q=q,final_h=r.h,final_q=r.q)


def screen(rows):
    return all(all(a[k]>b[k] for a,b in zip(rows,rows[1:])) and rows[-1][k]<=.02 for k in ('depth_l1','discharge_l1')) and all(r['min_h']>0 and abs(r['volume_residual'])<=1e-10 and abs(r['momentum_residual'])<=1e-10 and r['boundary_impulse']==0 and r['quadrature_max_m']<1e-5 for r in rows)


def experiment():
    cases={name:[trial(name,n) for n in (50,100,200)] for name in CASES}
    passed={k:screen(v) for k,v in cases.items()}
    return dict(cases=cases,pass_by_case=passed,screen='PASS_BOUNDED' if all(passed.values()) else 'FAIL_BOUNDED')

if __name__=='__main__':
    print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
