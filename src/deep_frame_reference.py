"""Bounded exact synthetic clock and immutable rational frame snapshot candidate."""
from dataclasses import dataclass
from fractions import Fraction as F
from types import MappingProxyType
from src.spacetime import vec, add, sub, mul, transpose, cross, I, Z

MAX_NS = 10**30
WIDTH = 31
EPOCH = 'synthetic-v1'
JULIAN_YEAR_NS = 31557600 * 10**9

@dataclass(frozen=True, order=False)
class Stamp:
    epoch: str
    ns: int
    def __post_init__(self):
        if self.epoch != EPOCH or type(self.epoch) is not str:
            raise ValueError('unsupported epoch')
        if type(self.ns) is not int or not 0 <= self.ns <= MAX_NS:
            raise ValueError('clock range/type')
    def encode(self):
        return (self.epoch, f'{self.ns:0{WIDTH}d}')
    @classmethod
    def decode(cls, epoch, text):
        if type(text) is not str or len(text)!=WIDTH or not text.isascii() or not text.isdigit():
            raise ValueError('clock encoding')
        return cls(epoch,int(text))
    def advance(self, delta):
        if type(delta) is not int: raise ValueError('delta type')
        return Stamp(self.epoch,self.ns+delta)
    def difference(self, other):
        if type(other) is not Stamp or self.epoch!=other.epoch: raise ValueError('clock mismatch')
        return self.ns-other.ns


def rational_rotation(R):
    if not isinstance(R,(tuple,list)) or len(R)!=3: raise ValueError('rotation shape')
    R=tuple(vec(row) for row in R)
    if any(sum(x*y for x,y in zip(a,b)) != int(i==j) for i,a in enumerate(R) for j,b in enumerate(R)) or cross(R[0],R[1])!=R[2]:
        raise ValueError('proper rotation required')
    return R

@dataclass(frozen=True)
class Frame:
    parent: str | None
    offset: tuple = Z
    velocity: tuple = Z
    rotation: tuple = I
    omega: tuple = Z

class Snapshot:
    """Frozen graph; cached ancestry is derived, never authoritative state."""
    __slots__ = ('_stamp','_frames','_paths')
    def __init__(self, stamp, frames):
        if type(stamp) is not Stamp: raise ValueError('snapshot stamp')
        clean={}
        for k,f in frames.items():
            if type(k) is not str or not k or type(f) is not Frame or (f.parent is not None and type(f.parent) is not str):
                raise ValueError('frame identity')
            clean[k]=Frame(f.parent,vec(f.offset),vec(f.velocity),rational_rotation(f.rotation),vec(f.omega))
        roots=[k for k,f in clean.items() if f.parent is None]
        if len(roots)!=1 or clean[roots[0]]!=Frame(None): raise ValueError('identity root required')
        object.__setattr__(self,'_stamp',stamp)
        object.__setattr__(self,'_frames',MappingProxyType(clean))
        object.__setattr__(self,'_paths',MappingProxyType({k:self.path_uncached(k) for k in clean}))
    def __setattr__(self,k,v): raise AttributeError('immutable snapshot')
    def __delattr__(self,k): raise AttributeError('immutable snapshot')
    def path_uncached(self,k):
        if type(k) is not str or k not in self._frames: raise ValueError('unknown frame')
        out=[];seen=set()
        while k is not None:
            if k in seen or k not in self._frames: raise ValueError('cycle or missing parent')
            seen.add(k);out.append(k);k=self._frames[k].parent
        return tuple(out)
    def path(self,k):
        if type(k) is not str or k not in self._paths: raise ValueError('unknown frame')
        return self._paths[k]
    def route(self,source,target,*,cached=True):
        fn=self.path if cached else self.path_uncached
        a,b=fn(source),fn(target)
        i,j=len(a),len(b)
        while i and j and a[i-1]==b[j-1]: i-=1;j-=1
        return a[:i],tuple(reversed(b[:j]))
    def transform(self,source,target,p,v,stamp,*,cached=True):
        if type(stamp) is not Stamp or stamp!=self._stamp: raise ValueError('snapshot mismatch')
        p,v=vec(p),vec(v)
        up,down=self.route(source,target,cached=cached)
        for k in up:
            f=self._frames[k];r=mul(f.rotation,p)
            p=add(r,f.offset);v=add(add(mul(f.rotation,v),f.velocity),cross(f.omega,r))
        for k in down:
            f=self._frames[k];r=sub(p,f.offset);rt=transpose(f.rotation)
            v=mul(rt,sub(sub(v,f.velocity),cross(f.omega,r)));p=mul(rt,r)
        return p,v
