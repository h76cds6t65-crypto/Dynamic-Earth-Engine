"""Optional binary64-only exact integer specialization; not activated in I29."""
from math import isfinite
from src.m1_donor_projection_candidate import project_donor

def fast(stock, rows):
    rows=tuple(rows)
    if type(stock) is not int or stock<0 or any(type(v) is not float or not isfinite(v) or v<0 or not isinstance(k,str) for k,v in rows) or len({k for k,_ in rows})!=len(rows):
        return project_donor(stock,rows)
    pairs=[(k,*v.as_integer_ratio(),round(v)) for k,v in rows]
    # All binary64 denominators are powers of two. Use largest denominator.
    den=max((d for _,_,d,_ in pairs),default=1)
    scaled=[(k,n*(den//d),p) for k,n,d,p in pairs]
    if sum(n for _,n,_ in scaled)>stock*den:raise ValueError('raw aggregate exceeds opening stock')
    paid={k:p for k,_,p in scaled};excess=sum(paid.values())-stock
    if excess>0:
        elig=sorted((den-2*(p*den-n),k) for k,n,p in scaled if p*den>n)
        if excess>len(elig):raise ArithmeticError('projection invariant')
        for _,k in elig[:excess]:paid[k]-=1
    if sum(paid.values())>stock or any(paid[k]<0 or abs(paid[k]*den-n)>=den for k,n,_ in scaled):raise ArithmeticError('projection invariant')
    return tuple(sorted(paid.items()))
