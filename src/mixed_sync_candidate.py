"""T05 isolated synchronous topology transition around T03 flat-bed solver."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import isfinite
from hashlib import sha256
from src.mixed_mesh_candidate import cells, _area2
from src.mixed_flux_candidate import _state
from src.mixed_exchange_candidate import geometry, rates, advance
from src.mixed_remap_candidate import Stock, State, split, merge

RHO=1000
NG=10**12

def token(*v):
    return sha256(repr(v).encode()).hexdigest()

@dataclass(frozen=True)
class Snapshot:
    mask: frozenset
    tick: int
    time: float
    history: str
    u: tuple

class Bridge:
    """Local geometry cache only; snapshots immutable, no persistent authority."""
    def __init__(self,rows,cols,side_mm,*,cached=True):
        self.rows=rows;self.cols=cols;self.side=side_mm;self.cached=cached
        self.cache={};self.builds=0
        cells(rows,cols,side_mm,set())
    def geom(self,mask):
        if type(mask) is not frozenset: raise ValueError('mask must be immutable')
        if self.cached and mask in self.cache: return self.cache[mask]
        p=cells(self.rows,self.cols,self.side,mask)
        m=geometry(self.rows,self.cols,self.side,mask)
        if tuple(p)!=m.keys: raise ArithmeticError('geometry keys')
        aa=tuple(F(_area2(p[k][1]),8_000_000) for k in m.keys)
        if tuple(map(float,aa))!=m.areas: raise ArithmeticError('geometry areas')
        groups={}
        for i,k in enumerate(m.keys): groups.setdefault(p[k][0],[]).append(i)
        result=(m,aa,{k:tuple(v) for k,v in groups.items()})
        self.builds+=1
        if self.cached:self.cache[mask]=result
        return result
    def start(self,mask,u):
        m,_,_=self.geom(mask);u=tuple(tuple(float(x) for x in _state(v)) for v in u)
        if len(u)!=len(m.keys):raise ValueError('state length')
        return Snapshot(mask,0,0.,token('start',sorted(mask),u),u)
    def validate(self,s):
        if type(s) is not Snapshot or type(s.tick) is not int or s.tick<0 or not isfinite(s.time) or s.time<0 or not isinstance(s.history,str) or len(s.history)!=64 or type(s.u) is not tuple:raise ValueError('snapshot')
        m,aa,groups=self.geom(s.mask)
        if len(s.u)!=len(m.keys) or any(type(v) is not tuple or any(type(x) is not float for x in v) for v in s.u):raise ValueError('state shape')
        for v in s.u:_state(v)
        return m,aa,groups
    @staticmethod
    def totals(u,aa):
        return tuple(sum((F.from_float(v[k])*a*RHO for v,a in zip(u,aa)),F(0)) for k in range(3))
    def step(self,s):
        m,aa,_=self.validate(s);rate,flux=rates(m,s.u,9.81)
        dt=min(.01,.35/rate) if rate else .01
        if s.time+dt==s.time:raise ArithmeticError('time resolution')
        u,tr=advance(m,s.u,dt,rate,flux)
        before=self.totals(s.u,aa);after=self.totals(u,aa)
        wall=tuple(sum((F.from_float(v[k])*RHO for i,j,v in tr if j is None),F(0)) for k in range(3))
        res=tuple(a-b+w for a,b,w in zip(after,before,wall))
        out=Snapshot(s.mask,s.tick+1,s.time+dt,token(s.history,'step',dt,u),u)
        return out,dict(dt=dt,cfl=dt*rate,wall=wall,residual=res,faces=len(tr))
    def transition(self,s,target,budget,*,expected_tick,expected_history):
        if expected_tick!=s.tick or expected_history!=s.history:raise ValueError('stale snapshot')
        if type(budget) is not F or budget<0:raise ValueError('budget')
        old,aa,groups=self.validate(s);new,bb,ngroups=self.geom(target)
        data={};receipts=[]
        for owner,idx in groups.items():
            ni=ngroups[owner]
            if len(idx)==len(ni):
                for i,j in zip(idx,ni):
                    if old.keys[i]!=new.keys[j] or aa[i]!=bb[j]:raise ArithmeticError('held geometry')
                    data[j]=s.u[i]
                continue
            payload=to_payload(s,old,aa,idx)
            if len(idx)==1: mapped,r=split(payload[0],self.side,budget)
            else: p,r=merge(payload,self.side,budget);mapped=(p,)
            if tuple(x.key for x in mapped)!=tuple(new.keys[j] for j in ni):raise ArithmeticError('mapped keys')
            converted=tuple(to_float(x) for x in mapped)
            a=self.totals(tuple(s.u[i] for i in idx),tuple(aa[i] for i in idx));b=self.totals(converted,tuple(bb[j] for j in ni))
            err=tuple(y-x for x,y in zip(a,b))
            if max(map(abs,err))>F(1,10**9):raise ArithmeticError('float conversion budget')
            r=dict(r,owner=owner,float_residual=err,aggregate_debt_ng=sum(x.water.debt for x in payload),max_debt_ng=max(abs(x.water.debt) for x in payload),before_stock_ng=sum(x.water.ng for x in payload),after_stock_ng=sum(x.water.ng for x in mapped))
            receipts.append(r)
            data.update(zip(ni,converted))
        u=tuple(data[i] for i in range(len(new.keys)))
        err=tuple(y-x for x,y in zip(self.totals(s.u,aa),self.totals(u,bb)))
        if max(map(abs,err))>F(1,10**9):raise ArithmeticError('snapshot conversion budget')
        out=Snapshot(target,s.tick,s.time,token(s.history,'remap',sorted(target),u,receipts) if target!=s.mask else s.history,u)
        return out,dict(receipts=tuple(receipts),float_residual=err,old_cells=len(old.keys),new_cells=len(new.keys))

def to_payload(s,m,aa,idx):
    exact=[F.from_float(s.u[i][0])*aa[i]*RHO*NG for i in idx]
    ints=[int(x) for x in exact];left=round(sum(exact))-sum(ints)
    if not 0<=left<=len(idx):raise ArithmeticError('quantization')
    order=sorted(range(len(idx)),key=lambda i:(-(exact[i]-ints[i]),i))
    for i in order[:left]:ints[i]+=1
    out=tuple(State(m.keys[i],aa[i],s.tick,s.history,Stock(n,x-n),Stock(0),Stock(0),F.from_float(s.u[i][1])*aa[i]*RHO,F.from_float(s.u[i][2])*aa[i]*RHO) for i,n,x in zip(idx,ints,exact))
    if abs(sum(x.water.debt for x in out))>F(1,2):raise ArithmeticError('aggregate debt')
    return out

def to_float(s):
    a=s.area*RHO
    return tuple(_state((float(s.water.exact/(NG*a)),float(s.px/a),float(s.py/a))))
