"""Manufactured moving front for nonlinear diffusion, not a hydrodynamic solver."""
from math import fsum, isfinite
from src.natural import need
A=.25; D=1.; X0=1.; LENGTH=4.; END=4.

def exact_front(t):
    need(type(t) in (int,float) and isfinite(t) and 0<=t<=END,'reference time')
    return X0+D*A*t

def exact_volumes(n,t):
    need(type(n) is int and 1<=n<=4096,'reference cells')
    front=exact_front(t); dx=LENGTH/n
    return [A/2*(max(0.,front-i*dx)**2-max(0.,front-(i+1)*dx)**2) for i in range(n)]

def exact_mass(t):return A*exact_front(t)**2/2

def inflow(t,dt):
    return D*A*A*dt*(exact_front(t)+D*A*dt/2)

def step(v,t,dt,*,reuse=True):
    n=len(v);need(n>0 and all(type(x) in (int,float) and isfinite(x) and x>=0 for x in v),'valid nonnegative volumes')
    need(type(dt) in (int,float) and isfinite(dt) and dt>0 and t+dt<=END,'step interval')
    dx=LENGTH/n; h=[x/dx for x in v]
    need(dt*D*max(h)/dx**2<=.5,'diffusion stability bound')
    if reuse:
        sq=[x*x for x in h]; q=[dt*D*(a-b)/(2*dx) for a,b in zip(sq,sq[1:])]
    else:q=[dt*D*(h[i]*h[i]-h[i+1]*h[i+1])/(2*dx) for i in range(n-1)]
    boundary=inflow(t,dt); f=[boundary,*q,0.]; out=[x+a-b for x,a,b in zip(v,f,f[1:])]
    need(all(x>=0 and isfinite(x) for x in out),'negative depth')
    need(abs(fsum(out)-fsum(v)-boundary)<=1e-11,'step volume balance')
    return out,boundary

def run(n,divisor=4,*,reuse=True):
    need(type(n) is int and n in (16,32,64,128) and type(divisor) is int and divisor in (4,8),'fixture mesh')
    dx=LENGTH/n;dt=dx**2/divisor; count=round(END/dt);v=exact_volumes(n,0);initial=fsum(v); imports=0.; maxres=0.; minimum=min(v)
    for k in range(count):
        v,q=step(v,k*dt,dt,reuse=reuse); imports+=q;res=abs(fsum(v)-initial-imports);maxres=max(maxres,res);minimum=min(minimum,min(v));need(res<=1e-11,'cumulative balance')
    ref=exact_volumes(n,END);threshold=.01
    wet=[(i+.5)*dx for i,x in enumerate(v) if x/dx>=threshold]
    front=max(wet) if wet else 0.;true=exact_front(END)-threshold/A
    return dict(n=n,dx_m=dx,dt_s=dt,steps=count,l1_m3=fsum(abs(a-b) for a,b in zip(v,ref)),mass_m3=fsum(v),exact_mass_m3=exact_mass(END),inflow_m3=imports,max_residual_m3=maxres,min_volume_m3=minimum,threshold_front_m=front,exact_threshold_front_m=true,front_error_m=abs(front-true),final_volumes=v)
