"""Offline T06 finite local bed/suspension exchange; prescribed areal source."""
from dataclasses import dataclass
from fractions import Fraction as F
from src.mixed_mesh_candidate import _area2
from src.rate_sediment import SETTLING_MM_S

W_DEFAULT=F(SETTLING_MM_S,1000)

def rational(v):
    if type(v) not in (int,F):
        raise ValueError('exact rational required')
    return F(v)

def area(poly):
    a=F(_area2(poly),8_000_000)
    if a<=0: raise ValueError('area')
    return a

@dataclass(frozen=True)
class Column:
    area: F
    depth: F
    bed: F
    suspended: F
    datum: F
    density: F
    erosion: F
    settling: F=W_DEFAULT

    def __post_init__(self):
        for name in self.__dataclass_fields__:
            object.__setattr__(self,name,rational(getattr(self,name)))
        if self.area<=0 or self.density<=0 or min(self.depth,self.bed,self.suspended,self.erosion,self.settling)<0:
            raise ValueError('column domain')

@dataclass(frozen=True)
class Receipt:
    before: Column
    after: Column
    eroded: F
    deposited: F
    height_before: F
    height_after: F


def coefficients(c,dt):
    if c.depth==0:
        return F(0),F(1),1/(c.density*c.area)
    f=c.settling*dt/c.depth
    if f>1: raise ValueError('unsafe settling step')
    return c.erosion*c.area*dt,f,1/(c.density*c.area)


def exchange(columns,dt,*,cached=True):
    dt=rational(dt)
    if dt<=0 or type(cached) is not bool or not columns: raise ValueError('step')
    if any(type(k) is not str or not k or type(c) is not Column for k,c in columns.items()): raise ValueError('columns')
    cache={}; out={}; builds=0
    for k,c in sorted(columns.items()):
        key=(c.area,c.depth,c.density,c.erosion,c.settling)
        if not cached or key not in cache:
            co=coefficients(c,dt); builds+=1
            if cached: cache[key]=co
        else: co=cache[key]
        demand,f,inv=co
        e=min(c.bed,demand); d=c.suspended*f
        b=c.bed-e+d; s=c.suspended+e-d
        if min(b,s)<0 or b+s!=c.bed+c.suspended: raise ArithmeticError('solid ledger')
        after=Column(c.area,c.depth,b,s,c.datum,c.density,c.erosion,c.settling)
        out[k]=Receipt(c,after,e,d,c.datum+c.bed*inv,c.datum+b*inv)
    return out,builds
