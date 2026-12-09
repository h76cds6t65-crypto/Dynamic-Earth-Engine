"""Bounded reference mappings; no runtime authority, no actual UTC/TDB/TT."""
from bisect import bisect_right
from dataclasses import dataclass, field
import hashlib
import json
import math
from src.deep_frame_reference import Stamp, EPOCH, MAX_NS

EXTERNAL = 'synthetic-external-v1'


def _integer(n, lo=0, hi=MAX_NS):
    if type(n) is not int or not lo <= n <= hi:
        raise ValueError('integer range/type')
    return n


@dataclass(frozen=True, slots=True)
class ExternalStamp:
    scale: str
    ns: int
    mapping_id: str
    def __post_init__(self):
        if type(self.scale) is not str or self.scale != EXTERNAL:
            raise ValueError('unsupported external scale')
        _integer(self.ns)
        if type(self.mapping_id) is not str or len(self.mapping_id)!=64 or any(c not in "0123456789abcdef" for c in self.mapping_id):
            raise ValueError("mapping identity")


@dataclass(frozen=True, slots=True)
class Segment:
    start: int
    end: int
    external_start: int
    numerator: int = 1
    denominator: int = 1
    def __post_init__(self):
        _integer(self.start)
        _integer(self.end, 1, MAX_NS+1)
        _integer(self.external_start)
        _integer(self.numerator, 1)
        _integer(self.denominator, 1)
        if self.start >= self.end or math.gcd(self.numerator,self.denominator)!=1:
            raise ValueError('empty window or noncanonical slope')
        _integer(self.external_end, 1, MAX_NS+1)
    @property
    def external_end(self):
        return self.external_start + self._exact(self.end-self.start,self.numerator,self.denominator)
    @staticmethod
    def _exact(delta, n, d):
        q,r=divmod(delta*n,d)
        if r: raise ValueError('fractional nanosecond')
        return q
    def map(self, tick, inverse=False):
        start,end=(self.external_start,self.external_end) if inverse else (self.start,self.end)
        if not start <= tick < end: raise ValueError('outside validity window')
        a,b=(self.denominator,self.numerator) if inverse else (self.numerator,self.denominator)
        return (self.start if inverse else self.external_start)+self._exact(tick-start,a,b)


@dataclass(frozen=True, slots=True)
class ClockMapping:
    version: str
    segments: tuple
    mapping_id: str = field(init=False)
    _world: tuple = field(init=False,repr=False)
    _external: tuple = field(init=False,repr=False)
    def __post_init__(self):
        if type(self.version) is not str or not self.version or not self.version.isascii():
            raise ValueError('mapping version')
        s=tuple(self.segments)
        if not s or any(type(x) is not Segment for x in s): raise ValueError('segments')
        if any(a.end>b.start or a.external_end>b.external_start for a,b in zip(s,s[1:])):
            raise ValueError('overlap or reversal')
        object.__setattr__(self,'segments',s)
        manifest=[EPOCH,EXTERNAL,self.version,[[x.start,x.end,x.external_start,x.numerator,x.denominator] for x in s]]
        identity=hashlib.sha256(json.dumps(manifest,separators=(',',':'),ensure_ascii=True).encode('ascii')).hexdigest()
        object.__setattr__(self,'mapping_id',identity)
        object.__setattr__(self,'_world',tuple(x.start for x in s))
        object.__setattr__(self,'_external',tuple(x.external_start for x in s))
    def _lookup(self,tick,inverse,indexed):
        starts=self._external if inverse else self._world
        if indexed:
            i=bisect_right(starts,tick)-1
        else:
            i=-1
            for j,start in enumerate(starts):
                if start>tick: break
                i=j
        if i<0: raise ValueError('outside validity window')
        return self.segments[i].map(tick,inverse)
    def to_external(self, stamp, *, indexed=True):
        if type(stamp) is not Stamp: raise ValueError('world stamp required')
        return ExternalStamp(EXTERNAL,self._lookup(stamp.ns,False,indexed),self.mapping_id)
    def to_world(self, stamp, *, indexed=True):
        if type(stamp) is not ExternalStamp or stamp.mapping_id!=self.mapping_id: raise ValueError('external stamp/mapping mismatch')
        return Stamp(EPOCH,self._lookup(stamp.ns,True,indexed))


# Nominal WGS84 candidate parameters, no datum/realization/epoch conversion.
A=6378137.0
F=1/298.257223563
E2=F*(2-F)
LOCAL_LIMIT=100000.0


def _finite(x):
    if type(x) not in (int,float): raise ValueError('numeric value required')
    try: y=float(x)
    except OverflowError as exc: raise ValueError('numeric overflow') from exc
    if not math.isfinite(y): raise ValueError('finite value required')
    return y


def _vector(x):
    if type(x) not in (tuple,list) or len(x)!=3: raise ValueError('vector shape')
    return tuple(_finite(v) for v in x)


def _angles(lat,lon):
    lat,lon=_finite(lat),_finite(lon)
    if not -90<=lat<=90 or not -180<=lon<=180: raise ValueError('angle range')
    lon=-180.0 if lon==180 else lon
    def trig(d):
        if d in (-180,-90,0,90): return { -180:(0.0,-1.0),-90:(-1.0,0.0),0:(0.0,1.0),90:(1.0,0.0)}[d]
        r=math.radians(d);return math.sin(r),math.cos(r)
    return *trig(lat),*trig(lon)


@dataclass(frozen=True, slots=True)
class EarthLocal:
    stamp: Stamp
    lat_deg: float
    lon_deg: float
    ellipsoid_height_m: float
    origin: tuple = field(init=False)
    basis: tuple = field(init=False)
    def __post_init__(self):
        if type(self.stamp) is not Stamp: raise ValueError('snapshot stamp')
        sp,cp,sl,cl=_angles(self.lat_deg,self.lon_deg)
        h=_finite(self.ellipsoid_height_m)
        if not -12000<=h<=100000: raise ValueError('height range')
        n=A/math.sqrt(1-E2*sp*sp)
        object.__setattr__(self,'origin',((n+h)*cp*cl,(n+h)*cp*sl,(n*(1-E2)+h)*sp))
        object.__setattr__(self,'basis',((-sl,cl,0.0),(-sp*cl,-sp*sl,cp),(cp*cl,cp*sl,sp)))
    def _check(self,stamp):
        if type(stamp) is not Stamp or stamp!=self.stamp: raise ValueError('snapshot mismatch')
    def to_ecef(self,enu,stamp):
        self._check(stamp);v=_vector(enu)
        if math.hypot(*v)>LOCAL_LIMIT: raise ValueError('local support')
        return tuple(o+math.fsum(r[i]*x for r,x in zip(self.basis,v)) for i,o in enumerate(self.origin))
    def to_enu(self,ecef,stamp):
        self._check(stamp);p=_vector(ecef)
        d=tuple(x-o for x,o in zip(p,self.origin))
        if math.hypot(*d)>LOCAL_LIMIT+1e-7: raise ValueError('local support')
        return tuple(math.fsum(x*y for x,y in zip(row,d)) for row in self.basis)
