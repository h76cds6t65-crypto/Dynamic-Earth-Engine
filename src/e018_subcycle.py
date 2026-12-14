"""Isolated T03 flux subcycling with exact pending conservative stocks.
Coarse hydro frozen for two or more microsteps. No persistent authority.
"""
from fractions import Fraction as F
from src.mixed_exchange_candidate import rates
from src.mixed_hydrostatic_candidate import rates as bed_rates
from src.mixed_flux_candidate import _state


def extensive(mesh,u,stock):
    if len(u)!=len(mesh.keys) or len(stock)!=len(u):raise ValueError('shape')
    if any(type(s) is not F or s<0 for s in stock):raise ValueError('stock')
    x=tuple(tuple(F(v)*F(a) for v in _state(w))+(s,) for w,a,s in zip(u,mesh.areas,stock))
    if any(not a[0] and a[3] for a in x):raise ValueError('dry stock')
    return x


def hydro(mesh,x):
    return tuple(tuple(_state(tuple(float(v/F(a)) for v in row[:3]))) for row,a in zip(x,mesh.areas))


def subcycle(mesh,u,stock,dt,steps,*,ratio=2):
    return subcycle_exact(mesh,extensive(mesh,u,stock),dt,steps,ratio=ratio)


def subcycle_exact(mesh,x,dt,steps,*,ratio=2):
    return _subcycle(mesh,x,dt,steps,ratio,None)


def subcycle_bed(mesh,x,dt,steps,bed,*,ratio=2):
    """Fixed nonflat bed during a sync window; sided momentum receipts."""
    if len(bed)!=len(mesh.keys) or any(type(v) is not F for v in bed):
        raise ValueError('bed shape/units')
    return _subcycle(mesh,x,dt,steps,ratio,tuple(map(float,bed)))


def uniform_bed_diagnostic(mesh,x,dt,steps,bed):
    """R03 uniform all-coarse control; original mixed API remains unchanged."""
    if any('/t' in k for k in mesh.keys) or len(bed)!=len(mesh.keys) or any(type(v) is not F for v in bed):
        raise ValueError('uniform diagnostic geometry/bed')
    return _subcycle(mesh,x,dt,steps,1,tuple(map(float,bed)),uniform=True)


def _subcycle(mesh,x,dt,steps,ratio,bed,*,uniform=False):
    """Resume exact extensive state at a completed sync boundary."""
    x=tuple(tuple(row) for row in x)
    if len(x)!=len(mesh.keys) or any(len(a)!=4 or any(type(v) is not F for v in a) or a[0]<0 or a[3]<0 or (not a[0] and any(a[1:])) for a in x):
        raise ValueError('exact extensive stock')
    if type(dt) is not F or dt<=0 or type(steps) is not int or steps<=0 or type(ratio) is not int or ratio<=0 or steps%ratio:raise ValueError('time')
    fine=tuple('/t' in k for k in mesh.keys)
    if not uniform and (not any(fine) or all(fine)):raise ValueError('mixed mesh required')
    p=hydro(mesh,x);log=[]
    for k in range(steps):
        rate,flux=rates(mesh,p,9.81) if bed is None else bed_rates(mesh,p,bed,9.81)
        if float(dt)*rate>.4:raise ValueError('CFL')
        delta=[[F(0)]*4 for _ in x];outgoing=[F(0)]*len(x);receipts=[]
        for row,face in zip(flux,mesh.faces,strict=True):
            i,j,L,f,*right=row
            if (i,j)!=face[:2]:raise ArithmeticError('face identity')
            w=tuple(dt*F(L)*F(v) for v in f)
            s=F(0)
            if j is None:
                if w[0]:raise ArithmeticError('wall mass')
            elif w[0]:
                donor=i if w[0]>0 else j
                outgoing[donor]+=abs(w[0])
                if not x[donor][0]:raise ValueError('dry donor')
                s=w[0]*x[donor][3]/x[donor][0]
            z=w+(s,)
            if bed is None:
                zr=z
                receipts.append((i,j,z))
            else:
                r=tuple(dt*F(L)*F(v) for v in right[0])
                if r[0]!=w[0]:raise ArithmeticError('sided water mismatch')
                zr=r+(s,)
                receipts.append((i,j,z,zr))
            for d,v in enumerate(z):
                delta[i][d]-=v
                if j is not None:delta[j][d]+=zr[d]
        if any(o>a[0] for o,a in zip(outgoing,x)):raise ValueError('donor budget')
        new=tuple(tuple(a+b for a,b in zip(row,d)) for row,d in zip(x,delta))
        if any(a[0]<0 or a[3]<0 or (not a[0] and any(a[1:])) for a in new):raise ArithmeticError('positivity')
        q=hydro(mesh,new);p=tuple(v if f or (k+1)%ratio==0 else old for f,v,old in zip(fine,q,p))
        log.append((x,new,tuple(receipts),p,float(dt)*rate));x=new
    return x,tuple(log)
