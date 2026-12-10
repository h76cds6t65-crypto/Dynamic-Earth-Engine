"""T05 exact offline remapping; stocks ng, integrated momentum kg m/s, flat bed."""
from dataclasses import dataclass
from fractions import Fraction as F
from src.mixed_mesh_candidate import cells, _area2

@dataclass(frozen=True)
class Stock:
    ng: int
    debt: F = F(0)
    def __post_init__(self):
        if type(self.ng) is not int or self.ng < 0 or type(self.debt) is not F or abs(self.debt)>=1 or self.exact<0:
            raise ValueError('stock')
    @property
    def exact(self): return self.ng+self.debt

@dataclass(frozen=True)
class State:
    key: str
    area: F
    tick: int
    history: str
    water: Stock
    suspended: Stock
    solid: Stock
    px: F=F(0)
    py: F=F(0)
    def __post_init__(self):
        if (not isinstance(self.key,str) or not self.key or type(self.area) is not F or self.area<=0 or type(self.tick) is not int or self.tick<0 or not isinstance(self.history,str) or not self.history or any(type(v) is not Stock for v in (self.water,self.suspended,self.solid)) or any(type(v) is not F for v in (self.px,self.py))): raise ValueError('state')
        if self.water.exact==0 and (self.px or self.py or self.suspended.exact): raise ValueError('dry state')

def geometry(side_mm):
    parent=cells(1,1,side_mm,set()); children=cells(1,1,side_mm,{(0,0)})
    area=lambda poly:F(_area2(poly),8_000_000)
    return area(parent['r0c0'][1]),tuple(area(p) for _,p in children.values())

def partition(s,weights,*,fast=True):
    if len(weights)!=4 or any(type(w) is not F or w<0 for w in weights) or sum(weights)!=1: raise ValueError('weights')
    exact=tuple(s.exact*w for w in weights)
    if fast and weights==(F(1,4),)*4:
        q,r=divmod(s.ng,4); ints=[q+(i<r) for i in range(4)]
    else:
        ints=[int(x) for x in exact]; left=s.ng-sum(ints)
        if not 0<=left<=4: raise ValueError('allocation')
        order=sorted(range(4),key=lambda i:(-(exact[i]-ints[i]),i))
        for i in order[:left]: ints[i]+=1
    return tuple(Stock(n,x-n) for n,x in zip(ints,exact))

def sum_stock(ss): return Stock(sum(s.ng for s in ss),sum((s.debt for s in ss),F(0)))

def energy(s):
    m=s.water.exact/F(10**12)
    return ((s.px*s.px+s.py*s.py)/(2*m) if m else F(0), F(981,100)*m*m/(2000*s.area))

def receipt(before,after,budget):
    if type(budget) is not F or budget<0: raise ValueError('budget')
    for field in ('water','suspended','solid'):
        for attr in ('ng','debt','exact'):
            if sum(getattr(getattr(x,field),attr) for x in before)!=sum(getattr(getattr(x,field),attr) for x in after): raise ValueError('stock mismatch')
    for field in ('area','px','py'):
        if sum(getattr(x,field) for x in before)!=sum(getattr(x,field) for x in after): raise ValueError('conservation')
    b=tuple(sum(energy(s)[i] for s in before) for i in range(2)); a=tuple(sum(energy(s)[i] for s in after) for i in range(2)); delta=tuple(y-x for x,y in zip(b,a))
    if sum(map(abs,delta))>budget: raise ValueError('energy budget')
    return dict(before_ids=tuple(s.key for s in before),after_ids=tuple(s.key for s in after),tick=before[0].tick,history=before[0].history,kinetic_delta_J=delta[0],potential_delta_J=delta[1],total_delta_J=sum(delta),energy_budget_J=budget)

def split(parent,side_mm,budget,weights=None,*,fast=True):
    a,aa=geometry(side_mm)
    if parent.area!=a or '/t' in parent.key: raise ValueError('parent geometry')
    area_weights=tuple(x/a for x in aa)
    w=area_weights if weights is None else tuple(weights)
    water=partition(parent.water,w,fast=fast); suspended=partition(parent.suspended,w,fast=fast); solid=partition(parent.solid,area_weights,fast=fast)
    children=tuple(State(parent.key+f'/t{i}',aa[i],parent.tick,parent.history,water[i],suspended[i],solid[i],parent.px*w[i],parent.py*w[i]) for i in range(4))
    return children,receipt((parent,),children,budget)

def merge(children,side_mm,budget):
    a,aa=geometry(side_mm); ch=tuple(children)
    if len(ch)!=4: raise ValueError('child count')
    ch=tuple(sorted(ch,key=lambda s:s.key)); owner=ch[0].key.rsplit('/',1)[0]
    if not owner or '/t' in owner or tuple(s.key for s in ch)!=tuple(owner+f'/t{i}' for i in range(4)) or tuple(s.area for s in ch)!=aa or len({(s.tick,s.history) for s in ch})!=1: raise ValueError('child identity/geometry/time/history')
    parent=State(owner,a,ch[0].tick,ch[0].history,*(sum_stock([getattr(s,k) for s in ch]) for k in ('water','suspended','solid')),sum(s.px for s in ch),sum(s.py for s in ch))
    r=receipt(ch,(parent,),budget)
    if r['kinetic_delta_J']>0 or r['potential_delta_J']>0: raise ValueError('energy sign')
    return parent,r
