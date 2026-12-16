"""Same-grid fully wet 1D comparison of existing face law and actual Clawpack.
Analytic finite-volume cell averages for flat-bed wet dam break, no calibration.
"""
import argparse,tempfile,json
from pathlib import Path
from time import perf_counter
import numpy as np
from src.m1_clawpack_reference import load,fluctuations
from src.mixed_hydrostatic_candidate import face_flux
from src.mixed_flux_candidate import Frame
G=9.81
FRAME=Frame(1.,0.)

def emit(**x):print(json.dumps(x,sort_keys=True),flush=True)

def exact(x,t):
    # Wet dam break hL=2,hR=1,uL=uR=0, left rarefaction/right shock.
    def phi(h,H):
        return 2*(np.sqrt(G*h)-np.sqrt(G*H)) if h<=H else (h-H)*np.sqrt(.5*G*(1/h+1/H))
    lo,hi=1.,2.
    for _ in range(80):
        h=(lo+hi)/2
        if phi(h,2)+phi(h,1)>0:hi=h
        else:lo=h
    hs=(lo+hi)/2;us=-phi(hs,2)
    cL=np.sqrt(2*G);cs=np.sqrt(G*hs);shock=hs*us/(hs-1)
    xi=x/t
    fan=(xi>=-cL)&(xi<us-cs)
    cf=(2*cL-xi)/3;uf=2*(cL+xi)/3
    h=np.where(xi<-cL,2.,np.where(fan,cf*cf/G,np.where(xi<shock,hs,1.)))
    u=np.where(xi<-cL,0.,np.where(fan,uf,np.where(xi<shock,us,0.)))
    return np.array([h,h*u])

def current(q,z,dt,dx):
    n=q.shape[1];fl=np.empty((2,n+1));fr=fl.copy();maxspeed=0.
    for i in range(n+1):
        j=max(0,i-1);k=min(n-1,i)
        a=(float(q[0,j]),float(q[1,j])*(-1 if i==0 else 1),0.)
        b=(float(q[0,k]),float(q[1,k])*(-1 if i==n else 1),0.)
        l,r,s=face_flux(a,b,float(z[j]),float(z[k]),FRAME,G)
        fl[:,i]=l[:2];fr[:,i]=r[:2];maxspeed=max(maxspeed,s)
    assert np.array_equal(fl[0],fr[0]) and fl[0,0]==fl[0,-1]==0.
    return q+dt/dx*(fr[:,:-1]-fl[:,1:]),maxspeed

def run(module,mode,n,rest):
    dx=8/n;x=-4+(np.arange(n)+.5)*dx
    z=.25*np.sin(x) if rest else np.zeros(n)
    q=np.vstack((2-z if rest else np.where(x<0,2.,1.),np.zeros(n)))
    initial=q.copy();T=.2;steps=n//2;dt=T/steps;t0=perf_counter();low=float(np.min(q[0]));maxcfl=0.;res=0.
    for _ in range(steps):
        if mode=='current':
            q,s=current(q,z,dt,dx)
        else:
            am,ap,speeds,fl,fr=fluctuations(module,q,z,G)
            q=q-dt/dx*(ap[:,:-1]+am[:,1:])
            s=float(np.max(np.abs(speeds)))
        maxcfl=max(maxcfl,dt/dx*s)
        res=max(res,abs(float(np.sum(q[0]-initial[0])*dx)))
        low=min(low,float(np.min(q[0])))
        assert maxcfl<=.4 and low>0 and np.isfinite(q).all() and res<=1e-10
    wall=perf_counter()-t0
    if rest:
        err=float(np.max(abs(q-initial)));assert err<=1e-11
        return dict(mode=mode,case='lake_rest',n=n,steps=steps,max_error=err,mass_residual=res,cfl=maxcfl,min_depth=low,seconds=wall)
    samples=x[:,None]+dx*((np.arange(128)+.5)/128-.5)
    truth=exact(samples,T).mean(axis=2)
    e=np.mean(abs(q-truth),axis=1)
    return dict(mode=mode,case='wet_dam_break',n=n,steps=steps,l1_h=float(e[0]),l1_q=float(e[1]),mass_residual=res,cfl=maxcfl,min_depth=low,seconds=wall)

def main():
    p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');p.add_argument('--archive',type=Path);p.add_argument('--current-only',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        module=None
        if not a.current_only:
            module,pin=load(tmp,archive=a.archive,download=a.download);emit(phase='external_pin',**pin,numpy=np.__version__)
        for mode in ['current'] if a.current_only else ['current','clawpack']:
            emit(phase='rest',**run(module,mode,80,True))
            rows=[]
            for n in (40,80,160):
                r=run(module,mode,n,False);rows.append(r);emit(phase='transient',**r)
            e=[r['l1_h'] for r in rows];q=[r['l1_q'] for r in rows]
            assert e[0]>e[1]>e[2] and q[0]>q[1]>q[2] and e[2]<.08 and q[2]<.3
            emit(phase='convergence',mode=mode,depth_l1=e,momentum_l1=q)
if __name__=='__main__':main()
