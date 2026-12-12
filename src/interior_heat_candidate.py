"""Isolated radial spherical-shell conduction with explicit heat ledger."""
from math import pi, fsum
from src.solar_thermal_candidate import real


def plan(r,k,cv,source,bc):
    mid=[(a+b)/2 for a,b in zip(r,r[1:])]
    vol=[4*pi/3*(b-a)*(a*a+a*b+b*b) for a,b in zip(r,r[1:])]
    cap=[v*c for v,c in zip(vol,cv)]
    def resistance(a,b,c):return (b-a)/(4*pi*c*a*b)
    g=[0.0 if bc[0] is None else 1/resistance(r[0],mid[0],k[0])]
    for i in range(len(mid)-1):
        g.append(1/(resistance(mid[i],r[i+1],k[i])+resistance(r[i+1],mid[i+1],k[i+1])))
    g.append(0.0 if bc[1] is None else 1/resistance(mid[-1],r[-1],k[-1]))
    return cap,g,[v*q for v,q in zip(vol,source)]


def evolve(edges,k,cv,temperature,source,bc,dt,steps,*,cached=True):
    if type(edges) not in (list,tuple) or not 2<=len(edges)<=257:raise ValueError('edges')
    r=[real(x,1,1e8,'radius') for x in edges]; n=len(r)-1
    if any(b-a<1e-3 for a,b in zip(r,r[1:])):raise ValueError('width')
    def row(a,lo,hi):
        if type(a) not in (list,tuple) or len(a)!=n:raise ValueError('shape')
        return [real(x,lo,hi,'material/state') for x in a]
    k=row(k,.01,1000);cv=row(cv,1e3,1e8);t=row(temperature,0,10000);source=row(source,0,1e6)
    if type(bc) not in (list,tuple) or len(bc)!=2:raise ValueError('boundary')
    bc=[None if x is None else real(x,0,10000,'boundary temperature') for x in bc]
    dt=real(dt,1e-12,1e15,'dt')
    if type(steps) is not int or not 1<=steps<=10000:raise ValueError('steps')
    p=plan(r,k,cv,source,bc);cap,g,q=p
    if any(dt*(g[i]+g[i+1])/cap[i]>.9 for i in range(n)):raise ValueError('stability')
    initial=fsum(c*x for c,x in zip(cap,t)); receipts=[]
    for _ in range(steps):
        cap,g,q=p if cached else plan(r,k,cv,source,bc)
        flux=[0.0 if bc[0] is None else g[0]*(bc[0]-t[0])]
        flux.extend(g[i+1]*(t[i]-t[i+1]) for i in range(n-1))
        flux.append(0.0 if bc[1] is None else g[-1]*(t[-1]-bc[1]))
        old=t;t=[x+dt*(flux[i]-flux[i+1]+q[i])/cap[i] for i,x in enumerate(old)]
        if any(not 0<=x<=10000 for x in t):raise ValueError('temperature domain')
        boundary=dt*(flux[0]-flux[-1]);heat=dt*fsum(q)
        change=fsum(c*(b-a) for c,a,b in zip(cap,old,t))
        receipts.append(dict(temperature_k=t,flux_w=flux,boundary_j=boundary,source_j=heat,residual_j=change-boundary-heat))
    final=fsum(c*x for c,x in zip(cap,t))
    return dict(edges_m=r,dt_s=dt,initial_j=initial,final_j=final,steps=receipts,residual_j=final-initial-fsum(s['boundary_j']+s['source_j'] for s in receipts),scope='IDEAL_RADIAL_CONDUCTION_NOT_ACTIVATED')
