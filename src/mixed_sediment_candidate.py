"""T06 passive suspension on actual fixed T03 face receipts; no bed process."""
from fractions import Fraction as Q
from src.mixed_flux_candidate import _state


def volumes(mesh, state):
    if len(state)!=len(mesh.keys): raise ValueError('state shape')
    return tuple(Q(_state(u)[0])*Q(a) for u,a in zip(state,mesh.areas))


def transport(mesh, before, after, transfers, stock, *, shortcut=True):
    """Return immutable kg inventory, signed face kg, division count, water residual.

    Only validated T03 transfers are accepted as inputs; this checks topology and
    balance, not authentication or recomputation of the hydrodynamic flux.
    """
    a,b=volumes(mesh,before),volumes(mesh,after); n=len(a)
    if len(stock)!=n or any(not isinstance(s,Q) or s<0 for s in stock): raise ValueError('stock')
    if any(not v and s for v,s in zip(a,stock)): raise ValueError('dry initial stock')
    if len(transfers)!=len(mesh.faces): raise ValueError('face count')
    incoming=[Q(0)]*n; outgoing=[Q(0)]*n; directed=[]
    for (i,j,_,_), (k,l,vec) in zip(mesh.faces,transfers):
        if (i,j)!=(k,l) or len(vec)!=3: raise ValueError('face identity')
        q=Q(vec[0])
        if j is None:
            if q: raise ValueError('wall water')
            directed.append((None,None,Q(0),0)); continue
        d,r,sign=(i,j,1) if q>=0 else (j,i,-1)
        q=abs(q); outgoing[d]+=q; incoming[r]+=q
        directed.append((d,r,q,sign))
    if any(o>v for o,v in zip(outgoing,a)): raise ValueError('donor budget')
    residual=max(abs(y-x-i+o) for x,y,i,o in zip(a,b,incoming,outgoing))
    if residual>Q(1,10**12): raise ValueError('water mismatch')
    # Cached pre-step donor concentration (one division per active donor).
    c={}; divisions=0; ds=[Q(0)]*n; face=[]
    for d,r,q,sign in directed:
        if not q: face.append(Q(0)); continue
        if shortcut and not stock[d]: amount=Q(0)
        elif shortcut:
            if d not in c: c[d]=stock[d]/a[d]; divisions+=1
            amount=c[d]*q
        else:
            amount=stock[d]*q/a[d]; divisions+=1
        ds[d]-=amount; ds[r]+=amount; face.append(sign*amount)
    out=tuple(s+d for s,d in zip(stock,ds))
    if any(s<0 or (not v and s) for s,v in zip(out,b)) or sum(out)!=sum(stock):
        raise ArithmeticError('solid ledger/dry final')
    return out,tuple(face),divisions,residual
