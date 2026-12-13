"""Read-only exact frame candidate anchored to a replay-verified native head."""
from dataclasses import dataclass
from fractions import Fraction as F
from src.m0 import canonical,digest
from src.m0_v2 import tx
from src.m0_v19 import replay,FRAME
from src.deep_frame_reference import Snapshot,Frame,Stamp,EPOCH,JULIAN_YEAR_NS
from src.spacetime import Z,vec,add,sub

OFFSET=13_800_000_000*JULIAN_YEAR_NS
ROT=((F(3,5),F(-4,5),0),(F(4,5),F(3,5),0),(0,0,1))
E=((1,0,0),(0,1,0),(0,0,1))

@dataclass(frozen=True)
class Bound:
    pin: str
    stamp: Stamp
    graph: Snapshot
    version: int


def _head(world):
    with tx(world.db):
        s,h=replay(world.db,world.profile,partition=world.partition)
        raw,chain,ident=world._row()
        if (raw,chain)!=(canonical(s),h): raise ValueError('native head mismatch')
        return s,chain,ident


def bind(world):
    # Native project opens its own transaction. Bracket with verified head reads.
    before=_head(world)
    tick,o,v=world.project(FRAME,'root',Z,Z)
    if _head(world)!=before: raise ValueError('head changed during projection')
    s,chain,ident=before
    if tick!=s['tick'] or v!=Z: raise ValueError('native projection contract')
    stamp=Stamp(EPOCH,OFFSET+tick)
    graph=Snapshot(stamp,{'root':Frame(None),FRAME:Frame('root',o),
         'room':Frame(FRAME,(F(10)+F(tick,10**9),20,30),(1,2,3),ROT,(0,0,F(1,2))),
         'desk':Frame('room',(2,3,4))})
    pin=digest([ident,chain,digest(s),stamp.encode(),'e284-fixed-room-v1'])
    return Bound(pin,stamp,graph,s['version'])


def verify(world,bound):
    current=bind(world)
    if type(bound) is not Bound or (current.pin,current.stamp,current.version)!=(bound.pin,bound.stamp,bound.version):
        raise ValueError('stale or foreign frame head')
    # Never trust a caller-supplied graph merely because its metadata matches.
    return current

@dataclass(frozen=True)
class Affine:
    stamp: Stamp
    base: tuple
    columns: tuple
    def apply(self,p,v,stamp):
        if type(stamp) is not Stamp or stamp!=self.stamp: raise ValueError('snapshot mismatch')
        q=vec(p)+vec(v)
        out=tuple(x+sum(a*c[i] for a,c in zip(q,self.columns)) for i,x in enumerate(self.base))
        return out[:3],out[3:]


def compile_route(graph,source,target,stamp):
    def flat(p,v):
        a,b=graph.transform(source,target,p,v,stamp);return a+b
    base=flat(Z,Z)
    cols=tuple(tuple(a-b for a,b in zip(flat(p,v),base)) for p,v in [(e,Z) for e in E]+[(Z,e) for e in E])
    return Affine(stamp,base,cols)
