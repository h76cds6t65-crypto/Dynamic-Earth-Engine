"""Offline synthetic G0/G2 selection. No camera or world authority dependency."""
from dataclasses import dataclass
from fractions import Fraction as F
from collections import deque
from src.mixed_remap_candidate import State, split, merge, geometry

@dataclass(frozen=True)
class Observation:
    wet: F
    min_depth: F
    depth_gradient: F
    speed_gradient: F
    activity: F
    retreat: bool = False
    def __post_init__(self):
        vals=(self.wet,self.min_depth,self.depth_gradient,self.speed_gradient,self.activity)
        if any(type(x) is not F or x<0 for x in vals) or self.wet>1 or type(self.retreat) is not bool or (self.wet<1 and self.min_depth!=0) or (self.wet==1 and self.min_depth==0):
            raise ValueError('observation')
    def active(self):
        return (0<self.wet<1 or self.retreat or self.depth_gradient>=F(1,10) or self.speed_gradient>=F(1,5) or self.activity>=F(1,10))
    def quiet(self):
        return (self.wet==1 and self.min_depth>=F(1,20) and self.depth_gradient<=F(3,100) and self.speed_gradient<=F(3,50) and self.activity<=F(3,100) and not self.retreat)

@dataclass(frozen=True)
class Memory:
    fine: bool=False
    quiet_ticks: int=0
    def __post_init__(self):
        if type(self.fine) is not bool or type(self.quiet_ticks) is not int or not 0<=self.quiet_ticks<3 or (not self.fine and self.quiet_ticks): raise ValueError('memory')

@dataclass(frozen=True)
class PolicyState:
    tick: int
    memory: tuple

def keys(rows,cols):
    if type(rows) is not int or type(cols) is not int or min(rows,cols)<=0: raise ValueError('shape')
    return tuple((r,c) for r in range(rows) for c in range(cols))

def buffer(rows,cols,seeds,radius=2):
    domain=set(keys(rows,cols)); seeds=set(seeds)
    if not seeds<=domain or type(radius) is not int or radius<0: raise ValueError('buffer')
    q=deque((p,0) for p in sorted(seeds)); reached=set(seeds); visits=0
    while q:
        (r,c),d=q.popleft(); visits+=1
        if d==radius: continue
        for p in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if p in domain and p not in reached: reached.add(p);q.append((p,d+1))
    return frozenset(reached),visits

def initial(rows,cols): return PolicyState(-1,tuple((k,Memory()) for k in keys(rows,cols)))

def decide(rows,cols,previous,tick,obs,predicted):
    domain=keys(rows,cols); old=dict(previous.memory)
    if type(tick) is not int or type(previous.tick) is not int or tick!=previous.tick+1 or tick<0 or tuple(old)!=domain or len(previous.memory)!=len(domain) or set(obs)!=set(domain) or any(type(x) is not Observation for x in obs.values()) or any(type(x) is not Memory for x in old.values()): raise ValueError('snapshot')
    seeds=set(predicted)|{k for k in domain if obs[k].active()}; buf,visits=buffer(rows,cols,seeds)
    actions=[]; nxt=[]
    for k in domain:
        m=old[k];o=obs[k];reason='coarse'; action='hold'; count=0
        if k in buf:
            reason='buffer'; action='hold' if m.fine else 'split'; fine=True
        elif m.fine:
            fine=True;reason='not_quiet'
            if o.quiet():
                count=m.quiet_ticks+1;reason='dwell'
                if count==3: action='merge';fine=False;count=0;reason='eligible'
        else: fine=False
        nxt.append((k,Memory(fine,count)));actions.append((k,action,reason))
    return PolicyState(tick,tuple(nxt)),tuple(actions),buf,visits

def apply(rows,cols,previous,tick,obs,predicted,payload,side_mm,budget=F(1),*,reuse_geometry=True):
    """Pure offline mapping; return new snapshots only, no storage mutation."""
    planned,actions,buf,visits=decide(rows,cols,previous,tick,obs,predicted)
    if set(payload)!=set(keys(rows,cols)) or type(budget) is not F or budget<0: raise ValueError('payload/budget')
    old=dict(previous.memory); mem=dict(planned.memory); out={}; receipts=[]; actual=[]
    fixed_geometry=geometry(side_mm) if reuse_geometry else None
    for k,action,reason in actions:
        data=payload[k]; owner=f'r{k[0]}c{k[1]}'
        expected=tuple(owner+f'/t{i}' for i in range(4)) if old[k].fine else (owner,)
        if type(data) is not tuple or any(type(x) is not State for x in data) or tuple(x.key for x in data)!=expected or any(x.tick!=tick for x in data) or len({x.history for x in data})!=1: raise ValueError('payload identity/tick')
        # Require geometry even for held states.
        a,aa=fixed_geometry if reuse_geometry else geometry(side_mm)
        if tuple(x.area for x in data)!=(aa if old[k].fine else (a,)): raise ValueError('payload area')
        try:
            if action=='split': new,r=split(data[0],side_mm,budget)
            elif action=='merge': p,r=merge(data,side_mm,budget);new=(p,)
            else: new=data;r=None
        except ValueError as e:
            if str(e)!='energy budget': raise
            new=data;r=None;mem[k]=Memory(old[k].fine,0);action='deny';reason='energy_budget'
        out[k]=new;actual.append((k,action,reason))
        if r is not None: receipts.append((k,r))
    return PolicyState(tick,tuple(mem.items())),out,tuple(actual),tuple(receipts),buf,visits
