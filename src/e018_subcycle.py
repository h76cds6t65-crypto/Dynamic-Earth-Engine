"""Isolated T03 flux subcycling with exact pending conservative stocks.
Coarse hydro frozen for two or more microsteps. No persistent authority.
"""
from fractions import Fraction as F
from src.mixed_exchange_candidate import rates
from src.mixed_hydrostatic_candidate import rates as bed_rates
from src.mixed_flux_candidate import _state
from src.m1_quantized_payments import face as quantize_face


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


def subcycle_bed(mesh,x,dt,steps,bed,*,ratio=2,quantization=None):
    """Fixed nonflat bed during a sync window; sided momentum receipts."""
    if len(bed)!=len(mesh.keys) or any(type(v) is not F for v in bed):
        raise ValueError('bed shape/units')
    return _subcycle(mesh,x,dt,steps,ratio,tuple(map(float,bed)),quantization=quantization)


def uniform_bed_diagnostic(mesh,x,dt,steps,bed):
    """R03 uniform all-coarse control; original mixed API remains unchanged."""
    if any('/t' in k for k in mesh.keys) or len(bed)!=len(mesh.keys) or any(type(v) is not F for v in bed):
        raise ValueError('uniform diagnostic geometry/bed')
    return _subcycle(mesh,x,dt,steps,1,tuple(map(float,bed)),uniform=True)


def validate_boundary(mesh,boundary):
    if type(boundary) is not dict or not boundary:
        raise ValueError('explicit open boundary required')
    for k,v in boundary.items():
        if type(k) is not int or not 0<=k<len(mesh.faces) or mesh.faces[k][1] is not None:
            raise ValueError('open face identity')
        if type(v) is not tuple or len(v)!=2 or any(type(q) is not F for q in v) or v[1]<0:
            raise ValueError('stage/concentration units')


def ghost_states(mesh,bed,boundary):
    return {k:(float(max(F(0),stage-bed[mesh.faces[k][0]])),0.,0.) for k,(stage,_) in boundary.items()}


def subcycle_open(mesh,x,dt,steps,bed,boundary,*,cached_boundary=False,quantization=None):
    """Prescribed stage, zero exterior velocity, synchronous mixed-grid diagnostic."""
    if len(bed)!=len(mesh.keys) or any(type(v) is not F for v in bed) or type(cached_boundary) is not bool:
        raise ValueError('bed shape/units')
    validate_boundary(mesh,boundary)
    return _subcycle(mesh,x,dt,steps,1,tuple(map(float,bed)),boundary=dict(boundary),bed_exact=tuple(bed),cached_boundary=cached_boundary,quantization=quantization)


def exact_receipt(x,i,j,L,left,right,dt,incoming=None):
    """One canonical physical receipt, shared by global and regional updates."""
    w=tuple(dt*F(L)*F(v) for v in left);s=F(0);donor=None
    if j is None:
        if incoming is not None:
            if w[0]<0:s=w[0]*incoming
            elif w[0]>0:donor=i
        elif w[0]:raise ArithmeticError('wall mass')
    elif w[0]:donor=i if w[0]>0 else j
    if donor is not None:
        if not x[donor][0]:raise ValueError('dry donor')
        s=w[0]*x[donor][3]/x[donor][0]
    z=w+(s,)
    if right is None:return z,z,donor
    r=tuple(dt*F(L)*F(v) for v in right)
    if r[0]!=w[0]:raise ArithmeticError('sided water mismatch')
    return z,r+(s,),donor


def finish_exact(x,delta,outgoing):
    if any(o>a[0] for o,a in zip(outgoing,x,strict=True)):raise ValueError('donor budget')
    new=tuple(tuple(a+b for a,b in zip(row,d,strict=True)) for row,d in zip(x,delta,strict=True))
    if any(a[0]<0 or a[3]<0 or (not a[0] and any(a[1:])) for a in new):raise ArithmeticError('positivity')
    return new


def _subcycle(mesh,x,dt,steps,ratio,bed,*,uniform=False,boundary=None,bed_exact=None,cached_boundary=True,bed_rate_fn=bed_rates,quantization=None):
    """Resume exact extensive state at a completed sync boundary."""
    x=tuple(tuple(row) for row in x)
    if len(x)!=len(mesh.keys) or any(len(a)!=4 or any(type(v) is not F for v in a) or a[0]<0 or a[3]<0 or (not a[0] and any(a[1:])) for a in x):
        raise ValueError('exact extensive stock')
    if type(dt) is not F or dt<=0 or type(steps) is not int or steps<=0 or type(ratio) is not int or ratio<=0 or steps%ratio:raise ValueError('time')
    fine=tuple('/t' in k for k in mesh.keys)
    if not uniform and (not any(fine) or all(fine)):raise ValueError('mixed mesh required')
    p=hydro(mesh,x);log=[]
    ghosts=ghost_states(mesh,bed_exact,boundary) if boundary and cached_boundary else None
    for k in range(steps):
        if boundary and not cached_boundary:ghosts=ghost_states(mesh,bed_exact,boundary)
        rate,flux=rates(mesh,p,9.81) if bed is None else bed_rate_fn(mesh,p,bed,9.81,ghosts=ghosts)
        if float(dt)*rate>.4:raise ValueError('CFL')
        delta=[[F(0)]*4 for _ in x];outgoing=[F(0)]*len(x);receipts=[];corrections=[]
        for face_id,(row,face) in enumerate(zip(flux,mesh.faces,strict=True)):
            i,j,L,f,*right=row
            if (i,j)!=face[:2]:raise ArithmeticError('face identity')
            z,zr,donor=exact_receipt(x,i,j,L,f,right[0] if bed is not None else None,dt,boundary[face_id][1] if boundary and face_id in boundary else None)
            if quantization is not None:
                z,zr,correction=quantize_face(i,j,z,zr);corrections.append(correction)
            if donor is not None:outgoing[donor]+=abs(z[0])
            receipts.append((i,j,z) if bed is None else (i,j,z,zr))
            for d,v in enumerate(z):
                delta[i][d]-=v
                if j is not None:delta[j][d]+=zr[d]
        if quantization is not None:quantization.append(tuple(corrections))
        new=finish_exact(x,delta,outgoing)
        q=hydro(mesh,new);p=tuple(v if f or (k+1)%ratio==0 else old for f,v,old in zip(fine,q,p))
        log.append((x,new,tuple(receipts),p,float(dt)*rate));x=new
    return x,tuple(log)
