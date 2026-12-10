"""Offline G1 storage and prescribed-velocity mass exchange, not a SWE solver."""
from dataclasses import dataclass
from fractions import Fraction as F
from src.shore_geometry import rational
from src.shore_subgrid_candidate import triangle

@dataclass(frozen=True)
class Cell:
    corners: tuple
    center: F
    side: F = F(1)
    def __post_init__(self):
        z=tuple(map(rational,self.corners)); c=rational(self.center); s=rational(self.side)
        if len(z)!=4 or s<=0: raise ValueError('geometry')
        object.__setattr__(self,'corners',z); object.__setattr__(self,'center',c); object.__setattr__(self,'side',s)
    @property
    def bed(self): return self.corners+(self.center,)
    @property
    def mean(self): return (sum(self.corners)+2*self.center)/6
    def storage(self,h):
        h=rational(h); a=self.side**2/4
        return sum((triangle(a,(h-self.corners[i],h-self.corners[(i+1)%4],h-self.center))[1] for i in range(4)),F(0))


def invert(c,v,*,shortcut=True):
    v=rational(v)
    if v<0: raise ValueError('negative volume')
    lo=min(c.bed); top=max(c.bed); hi=top+v/c.side**2
    if not v:return lo,lo,0
    if shortcut and v>=c.side**2*(top-c.mean):
        h=c.mean+v/c.side**2;return h,h,0
    for i in range(1,161):
        mid=(lo+hi)/2; vm=c.storage(mid)
        if vm==v:return mid,mid,i
        if vm<v:lo=mid
        else:hi=mid
        if hi-lo<=F(1,10**9) and v-c.storage(lo)<=v/F(10**9):return lo,hi,i
    raise ArithmeticError('inversion budget')


def edge_depth(level,z0,z1,length):
    h,a,b,L=map(rational,(level,z0,z1,length)); a,b=sorted((h-a,h-b))
    if L<=0:raise ValueError('edge length')
    if b<=0:return F(0)
    if a>=0:return L*(a+b)/2
    return L*b*b/(2*(b-a))


def exchange(cells,stocks,links,dt):
    """Cells keyed by (row,col), corners NW,NE,SE,SW; links (a,b,velocity), positive a->b.
    Uses donor lower stage; exact shared mass transfer; no pressure/momentum model.
    """
    dt=rational(dt)
    if dt<=0 or set(cells)!=set(stocks) or not cells:raise ValueError('state/dt')
    v={k:rational(x) for k,x in stocks.items()}
    stages={k:invert(c,v[k])[0] for k,c in cells.items()}
    seen=set(); raw=[]; outgoing={k:F(0) for k in v}
    for a,b,u in links:
        u=rational(u)
        if a not in cells or b not in cells:raise ValueError('unknown cell')
        d=(b[0]-a[0],b[1]-a[1]); sides={(0,1):(1,3),(1,0):(2,0),(0,-1):(3,1),(-1,0):(0,2)}
        if d not in sides or frozenset((a,b)) in seen:raise ValueError('adjacency/duplicate')
        seen.add(frozenset((a,b))); i,j=sides[d];ca,cb=cells[a],cells[b]
        za=(ca.corners[i],ca.corners[(i+1)%4]);zb=(cb.corners[(j+1)%4],cb.corners[j])
        if ca.side!=cb.side or za!=zb:raise ValueError('edge mismatch')
        donor,recv=(a,b) if u>=0 else (b,a)
        q=abs(u)*dt*edge_depth(stages[donor],*za,ca.side);outgoing[donor]+=q;raw.append((donor,recv,q))
    scale={k:min(F(1),v[k]/q) if q else F(1) for k,q in outgoing.items()}
    new=v.copy(); transfers=[]
    for a,b,q in raw:
        w=q*scale[a];new[a]-=w;new[b]+=w;transfers.append((a,b,w))
    if min(new.values())<0 or sum(new.values())!=sum(v.values()):raise ArithmeticError('ledger')
    return new,transfers,scale
