"""M213 isolated numerical salt exchange; no authority or physical cancellation."""
from dataclasses import dataclass
from fractions import Fraction
from src.natural import bounded, need
from src.ocean_remainder_candidate import Pair, initialize

@dataclass(frozen=True, slots=True)
class State:
    owner: str
    a: int
    b: int
    u: int
    l: int
    seq: int = 0
    r: int = 0
    direction: int = 0
    def __post_init__(self):
        Pair(self.owner,self.a,self.b,0)
        need(bounded(self.u)<=self.a and bounded(self.l)<=self.b,'salt bounds')
        bounded(self.seq)
        need(type(self.r) is int and 2*abs(self.r)<=self.a*self.b,'carry')
        need(type(self.direction) is int and self.direction in (-1,0,1),'direction')
        need(self.seq>0 or (self.r==0 and self.direction==0),'initial state')

def from_rows(owner,rows,basis,convention):
    s=initialize(owner,rows,0,basis,convention)
    return State(owner,s.pair.upper_ng,s.pair.lower_ng,s.upper,s.lower)

def sign(x): return (x>0)-(x<0)

def step(s,owner,seq,m,*,integer=False,guard=True):
    need(type(s) is State and type(owner) is str and owner==s.owner and bounded(seq)==s.seq,'identity')
    need(bounded(m)<=min(s.a,s.b) and type(integer) is bool and type(guard) is bool,'exchange')
    a,b,u,l=s.a,s.b,s.u,s.l; d=a*b; req=m*(u*b-l*a); direction=sign(req); cancel=0; old=s.r
    if m==0:
        k=0; r=old
    else:
        if guard and direction and s.direction and direction!=s.direction:
            cancel=old; old=0
        x=req+old
        if integer:
            k=sign(x)*((2*abs(x)+d)//(2*d)) if guard else (2*x+d)//(2*d)
        else:
            q=Fraction(x,d)
            k=sign(q)*int(abs(q)+Fraction(1,2)) if guard else (q+Fraction(1,2)).__floor__()
        if guard and m*(a+b)<=d:
            # ceil(|u-equilibrium| - 1/2), clipped to zero: symmetric half-tie freeze.
            gap=abs(u*b-l*a); den=2*(a+b)
            cap=max(0,(2*gap-(a+b)+den-1)//den) if integer else max(0,(Fraction(gap,a+b)-Fraction(1,2)).__ceil__())
            allowed=direction*min(cap,max(0,direction*k))
            if allowed!=k or cap==0:
                k=allowed; cancel+=x-k*d; x=k*d
        if guard:
            low=max(0,m-(a-u))-min(m,l)
            high=min(m,u)-max(0,m-(b-l))
            clipped=min(high,max(low,k))
            if clipped!=k:
                k=clipped; cancel+=x-k*d; x=k*d
        r=x-k*d
    lo=max(0,m-(a-u),k,k+m-(b-l)); hi=min(m,u,k+m,k+l)
    need(lo<=hi,'finite simultaneous parcels')
    up=min(hi,max(lo,m*u//a)); down=up-k
    need(0<=up<=u and 0<=down<=l and 0<=m-up<=a-u and 0<=m-down<=b-l,'donor')
    out=State(s.owner,a,b,u-k,l+k,s.seq+1,r,direction or s.direction)
    need(req+s.r==k*d+r+cancel,'numerical closure')
    return out,up,down,cancel
