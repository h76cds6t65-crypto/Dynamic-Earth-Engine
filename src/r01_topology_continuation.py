"""Research-only closed-window E018/E017 continuation; no durable authority."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from src.mixed_exchange_candidate import geometry
from src.e018_subcycle import extensive, subcycle_exact
from src.r01_e018_bridge import bridge, refine_after_window, NG

@dataclass(frozen=True)
class Checkpoint:
    rows: int
    cols: int
    side: int
    mask: frozenset
    epoch: int
    tick: int
    x: tuple

    @property
    def token(self):
        return (self.rows,self.cols,self.side,self.mask,self.epoch,self.tick)


def genesis(rows,cols,side,mask,u,s):
    m=geometry(rows,cols,side,mask)
    return Checkpoint(rows,cols,side,frozenset(mask),0,0,extensive(m,u,s))



def audit_scan(log):
    # Exact local audit including both momenta and wall impulse.
    for a,b,receipts,_,_ in log:
        for d in range(4):
            delta=[F(0)]*len(a)
            for i,j,v in receipts:
                delta[i]-=v[d]
                if j is not None:delta[j]+=v[d]
            if any(y[d]-x[d]!=z for x,y,z in zip(a,b,delta,strict=True)):
                raise ValueError('local extensive closure')
    return True

def audit_index(log):
    for a,b,receipts,_,_ in log:
        delta=[[F(0)]*4 for _ in a]
        for i,j,v in receipts:
            for d in range(4):
                delta[i][d]-=v[d]
                if j is not None:delta[j][d]+=v[d]
        if any(y[d]-x[d]!=z[d] for x,y,z in zip(a,b,delta,strict=True) for d in range(4)):
            raise ValueError('local extensive closure')
    return True

def advance(cp,expected,dt,n,ratio=2,*,target=None):
    if cp.token!=expected:
        raise ValueError('stale topology/epoch/clock')
    if type(cp.epoch) is not int or cp.epoch<0 or type(cp.tick) is not int or cp.tick<0 or type(dt) is not F or (dt*10**9).denominator!=1:
        raise ValueError('clock')
    m=geometry(cp.rows,cp.cols,cp.side,cp.mask)
    final,log=subcycle_exact(m,cp.x,dt,n,ratio=ratio)
    audit_scan(log)
    states,windows=bridge(cp.rows,cp.cols,cp.side,cp.mask,cp.epoch,dt,ratio,log)
    tick=cp.tick+int(dt*10**9)*n
    states=tuple(replace(s,tick=tick) for s in states)
    windows=tuple(w[:5]+(w[5]+cp.tick,w[6]+cp.tick)+w[7:] for w in windows)
    out=replace(cp,tick=tick,x=final)
    remaps=()
    if target is not None:
        target=frozenset(target)
        if not cp.mask<target or len(target)==cp.rows*cp.cols:
            raise ValueError('strict mixed refinement required')
        states,remaps=refine_after_window(cp.rows,cp.cols,cp.side,states,target)
        newmesh=geometry(cp.rows,cp.cols,cp.side,target)
        if tuple(s.key for s in states)!=newmesh.keys:
            raise ValueError('remap ownership')
        x=tuple((s.water.exact/(1000*NG),s.px/1000,s.py/1000,s.suspended.exact/NG) for s in states)
        if tuple(map(sum,zip(*x)))!=tuple(map(sum,zip(*final))):
            raise ValueError('remap closure')
        out=replace(out,mask=target,epoch=cp.epoch+1,x=x)
    return out,windows,remaps,log
