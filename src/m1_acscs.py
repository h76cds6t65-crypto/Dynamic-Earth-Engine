"""ACSCS v0: research-only bounded conservative correction of oriented face masses."""
from dataclasses import dataclass
from fractions import Fraction

@dataclass(frozen=True)
class Face:
    id: str
    left: str
    right: str
    low: int | Fraction
    reference: int | Fraction

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def correct(stock, faces, upper=None, threshold=1):
    """All masses are integer ng over identical face support/time. No flux reversal."""
    return _correct(stock, faces, upper, threshold, int)


def correct_exact(stock, faces, upper=None, threshold=Fraction(1)):
    """Exact Fraction ng; each directed gross channel has its own budget.

    Reverse flow is represented by another Face with swapped endpoints.
    The common kernel never spends incoming credit in the same window.
    """
    return _correct(stock, faces, upper, threshold, Fraction)


def _correct(stock, faces, upper, threshold, mass_type):
    require(type(threshold) is mass_type and threshold >= 1, "threshold")
    require(all(isinstance(k,str) and type(v) is mass_type and v>=0 for k,v in stock.items()), "stock")
    if upper is not None:
        require(set(upper)==set(stock) and all(type(v) is mass_type and v>=stock[k] for k,v in upper.items()), "upper")
    faces=sorted(faces,key=lambda f:f.id)
    require(len({f.id for f in faces})==len(faces), "duplicate face")
    low_state=dict(stock)
    gross=dict.fromkeys(stock,0)
    for f in faces:
        require(isinstance(f.id,str) and f.left in stock and f.right in stock and f.left!=f.right, "face")
        require(all(type(v) is mass_type and v>=0 for v in (f.low,f.reference)), "oriented mass")
        gross[f.left]+=f.low
        low_state[f.left]-=f.low
        low_state[f.right]+=f.low
    require(all(gross[k]<=stock[k] for k in stock), "low donor budget")
    require(upper is None or all(low_state[k]<=upper[k] for k in stock), "low upper")
    requested=[f.reference-f.low if abs(f.reference-f.low)>=threshold else 0 for f in faces]
    out=dict.fromkeys(stock,0); inc=out.copy(); extra=out.copy()
    for f,d in zip(faces,requested):
        a,b=(f.left,f.right) if d>=0 else (f.right,f.left)
        out[a]+=abs(d); inc[b]+=abs(d)
        if d>0: extra[f.left]+=d
    def cap(n,d): return min(Fraction(1),Fraction(n,d)) if d else Fraction(1)
    ro={k:cap(low_state[k],out[k]) for k in stock}
    ri={k:cap(upper[k]-low_state[k],inc[k]) if upper is not None else Fraction(1) for k in stock}
    re={k:cap(stock[k]-gross[k],extra[k]) for k in stock}
    final=dict(stock); paid=dict.fromkeys(stock,0); receipts=[]
    for f,d in zip(faces,requested):
        a,b=(f.left,f.right) if d>=0 else (f.right,f.left)
        limiter=min(ro[a],ri[b],re[f.left] if d>0 else Fraction(1))
        magnitude=mass_type(abs(d)*limiter)
        delta=magnitude if d>=0 else -magnitude
        flux=f.low+delta
        paid[f.left]+=flux
        final[f.left]-=flux; final[f.right]+=flux
        receipts.append(dict(id=f.id,left=f.left,right=f.right,low=f.low,reference=f.reference,requested=d,applied=delta,flux=flux))
    require(sum(final.values())==sum(stock.values()), "mass residual")
    require(all(0<=final[k] and paid[k]<=stock[k] for k in stock), "final budget")
    require(upper is None or all(final[k]<=upper[k] for k in stock), "final upper")
    return final,receipts
