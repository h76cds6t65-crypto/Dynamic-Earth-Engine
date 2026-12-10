import json
from math import sin,pi,sqrt,fsum,hypot
from src.swe_2d_candidate import run

G=9.81


def lake(eta):
    nx,ny=8,6
    z=tuple(((7*i+3*j)%17)/32 for j in range(ny) for i in range(nx))
    u=tuple((eta-v,0.,0.) for v in z)
    r=run(nx,ny,z,u,.25,.5,2.,scheme='terrain_rk2')
    return dict(eta=eta,steps=r.steps,min_h=r.min_h,depth_drift=max(abs(a[0]-b[0]) for a,b in zip(u,r.states)),max_q=max(hypot(v[1],v[2]) for v in r.states),residual=r.residual,bed_impulse=r.bed_impulse)


def fixture(n,m):
    q=.4/sqrt(2); scale=(sin(pi/n)/(pi/n))**2
    h=tuple(1+.15*scale*sin(2*pi*(i+j+1)/n) for j in range(n) for i in range(n))
    def bed(s):
        d=1+.15*sin(2*pi*s/n)
        return 2-d-.4**2/(2*G*d*d)
    # Periodic diagonal symmetry: cache n distinct cell averages.
    z=tuple(fsum(bed(k+(a+b+1)/m) for a in range(m) for b in range(m))/(m*m) for k in range(n))
    return tuple(z[(i+j)%n] for j in range(n) for i in range(n)),tuple((v,q,q) for v in h)


def trial(n):
    z,u=fixture(n,8); fine,_=fixture(n,16)
    r=run(n,n,z,u,10/n,10/n,.2,scheme='terrain_rk2')
    return dict(n=n,steps=r.steps,min_h=r.min_h,depth_l1=fsum(abs(a[0]-b[0]) for a,b in zip(u,r.states))/fsum(v[0] for v in u),vector_l1=fsum(hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(u,r.states))/fsum(hypot(v[1],v[2]) for v in u),quadrature_max_m=max(abs(a-b) for a,b in zip(z,fine)),residual=r.residual,bed_impulse=r.bed_impulse)


def experiment():
    lakes=[lake(e) for e in (1.,513/1024)]
    moving=[trial(n) for n in (16,32,64)]
    ledger=lambda r:r['min_h']>0 and max(map(abs,r['residual']))<=1e-10
    a=all(ledger(r) and max(r['depth_drift'],r['max_q'])<=1e-12 for r in lakes)
    b=all(ledger(r) and r['quadrature_max_m']<1e-4 for r in moving) and all(all(x[k]>y[k] for x,y in zip(moving,moving[1:])) and moving[-1][k]<=.02 for k in ('depth_l1','vector_l1'))
    return dict(lakes=lakes,moving=moving,lake_pass=a,moving_pass=b,screen='PASS_BOUNDED' if a and b else 'FAIL_BOUNDED')

if __name__=='__main__':
    print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
