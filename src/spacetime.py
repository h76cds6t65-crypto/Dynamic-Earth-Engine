"""Exact snapshot frame fixture; no real-world coordinate/time conversion."""
from dataclasses import dataclass
from fractions import Fraction as F
MAX_NS = 10**30
I = ((1,0,0),(0,1,0),(0,0,1))
Z = (0,0,0)

def ns(value):
    if type(value) is not int or not 0 <= value <= MAX_NS:
        raise ValueError('clock range/type')
    return value

def decode_tick(raw):
    if type(raw) is not str or not raw or len(raw)>31 or not raw.isascii() or not raw.isdigit():
        raise ValueError('clock encoding')
    value = ns(int(raw))
    if str(value) != raw: raise ValueError('noncanonical tick')
    return value

def vec(x):
    if not isinstance(x,(list,tuple)) or len(x)!=3 or any(type(v) not in (int,F) for v in x):
        raise ValueError('exact vector required')
    return tuple(F(v) for v in x)

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(R,a): return tuple(sum(x*y for x,y in zip(row,a)) for row in R)
def transpose(R): return tuple(zip(*R))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def rotation(R):
    if len(R)!=3 or any(len(row)!=3 or any(type(x) is not int or x not in (-1,0,1) for x in row) for row in R):
        raise ValueError('rotation entries')
    R=tuple(tuple(row) for row in R)
    if any(sum(x*x for x in row)!=1 for row in R) or cross(R[0],R[1])!=R[2]:
        raise ValueError('proper orthogonal rotation required')
    return R

@dataclass(frozen=True)
class Frame:
    parent: str | None
    offset: tuple = Z
    velocity: tuple = Z
    rotation: tuple = I
    omega: tuple = Z

class Frames:
    def __init__(self,tick,frames):
        self.tick=ns(tick)
        self.frames={k:Frame(f.parent,vec(f.offset),vec(f.velocity),rotation(f.rotation),vec(f.omega)) for k,f in frames.items()}
        if any(type(k) is not str or not k for k in self.frames): raise ValueError('frame id')
        roots=[k for k,f in self.frames.items() if f.parent is None]
        if len(roots)!=1: raise ValueError('one root required')
        self.root=roots[0]
        if self.frames[self.root]!=Frame(None): raise ValueError('root must be identity')
        for k in self.frames: self.path(k)
    def path(self,k):
        out=[]; seen=set()
        while k is not None:
            if k in seen or k not in self.frames: raise ValueError('cycle or unknown frame')
            seen.add(k); out.append(k); k=self.frames[k].parent
        return out
    def transform(self,source,target,p,v,tick):
        if source not in self.frames or target not in self.frames: raise ValueError("unknown frame")
        if ns(tick)!=self.tick: raise ValueError('snapshot mismatch')
        p,v=vec(p),vec(v)
        a,b=self.path(source),self.path(target)
        while a and b and a[-1]==b[-1]: a.pop(); b.pop()
        for k in a:
            f=self.frames[k]; r=mul(f.rotation,p)
            p=add(r,f.offset); v=add(add(mul(f.rotation,v),f.velocity),cross(f.omega,r))
        for k in reversed(b):
            f=self.frames[k]; r=sub(p,f.offset); rt=transpose(f.rotation)
            v=mul(rt,sub(sub(v,f.velocity),cross(f.omega,r))); p=mul(rt,r)
        return p,v
