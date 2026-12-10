"""Isolated integer solid ledger, fixed water receipts; no authority."""
from fractions import Fraction as F


def floor(x):
    return x.numerator // x.denominator


def apportion(stock, demands):
    """demands: (stable face id, nonnegative exact demand in units)."""
    if type(stock) is not int or stock < 0 or len({k for k,_ in demands}) != len(demands):
        raise ValueError('stock/face identity')
    if any(type(v) is not F or v < 0 for _,v in demands):
        raise ValueError('demand')
    total=sum((v for _,v in demands),F(0))
    if total>stock: raise ValueError('donor budget')
    units={k:floor(v) for k,v in demands}
    extra=floor(total)-sum(units.values())
    if extra:
        for k,v in sorted(demands,key=lambda kv:(-(kv[1]-floor(kv[1])),kv[0]))[:extra]:
            units[k]+=1
    assert sum(units.values())==floor(total)
    return units


def transport(stock, oldvol, newvol, geometry, receipts):
    n=len(stock)
    if n==0 or len(oldvol)!=n or len(newvol)!=n or len(geometry)!=len(receipts):raise ValueError('shape')
    if any(type(s) is not int or s<0 or v<0 or (not v and s) for s,v in zip(stock,oldvol)) or any(v<0 for v in newvol):raise ValueError('stock/volume')
    incoming=[F(0)]*n; outgoing=[F(0)]*n; groups={}; signed={}; ideal=[F(0)]*len(geometry)
    for k,(g,r) in enumerate(zip(geometry,receipts)):
        i,j=g[:2]; a,b,vec=r
        if (i,j)!=(a,b) or type(i) is not int or not 0<=i<n or (j is not None and (type(j) is not int or not 0<=j<n or j==i)) or len(vec)!=3:raise ValueError('topology')
        q=F(vec[0]);
        if j is None:
            if q:raise ValueError('wall')
            continue
        if not q:continue
        d,t,sgn=(i,j,1) if q>0 else (j,i,-1); q=abs(q)
        outgoing[d]+=q; incoming[t]+=q
        if not oldvol[d]:raise ValueError('dry donor')
        v=stock[d]*q/oldvol[d]
        groups.setdefault(d,[]).append((k,v)); signed[k]=d,t,sgn; ideal[k]=sgn*v
    if any(o>v for o,v in zip(outgoing,oldvol)):raise ValueError('water budget')
    if max(abs(y-x-i+o) for x,y,i,o in zip(oldvol,newvol,incoming,outgoing))>F(1,10**12):raise ValueError('water mismatch')
    out=list(stock); faces=[0]*len(geometry)
    for d,demands in groups.items():
        for k,a in apportion(stock[d],demands).items():
            _,t,sgn=signed[k];out[d]-=a;out[t]+=a;faces[k]=sgn*a
    if any(s<0 or (not v and s) for s,v in zip(out,newvol)) or sum(out)!=sum(stock):raise ArithmeticError('solid/dry')
    errors=tuple(F(a)-v for a,v in zip(faces,ideal));assert all(abs(e)<1 for e in errors)
    return tuple(out),tuple(faces),errors


def local(b,s,demand,settle,*,dry=False):
    if type(b) is not int or type(s) is not int or min(b,s)<0 or demand<0 or not 0<=settle<=1:raise ValueError('source')
    if dry and (demand or settle!=1):raise ValueError('dry coefficient')
    e=min(F(b),demand); d=s*settle
    ei,di=floor(e),floor(d)
    return b-ei+di,s+ei-di,ei,di,F(ei)-e,F(di)-d
