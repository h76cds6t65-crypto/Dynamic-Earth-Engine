"""Read-only matched temporal fluxes on shared T01 strips; no correction."""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from src.mixed_mesh_candidate import multistrip_cells, edge_index, coarse_fine_strips
from src.mixed_exchange_candidate import geometry_from_cells
from src.r01_e018_bridge import stock, NG
from src.r01_topology_continuation import audit_scan


@dataclass(frozen=True)
class Support:
    topology: str
    mesh: object
    strips: tuple


def prepare(rows, cols, side, mask, *, indexed=True):
    p = multistrip_cells(rows, cols, side, mask)
    m = geometry_from_cells(p)
    edges = tuple(edge_index(p))
    lookup = {e:k for k,e in enumerate(edges)} if indexed else None
    strips = []
    for group, parts in coarse_fine_strips(p):
        for e, fine, _, _ in parts:
            k = lookup[e] if indexed else edges.index(e)
            i,j,_,_ = m.faces[k]
            coarse = group[0]
            if j is None or {m.keys[i],m.keys[j]} != {coarse,fine}:
                raise ValueError('owner')
            strips.append((group,e,fine,k,1 if m.keys[i]==coarse else -1))
    if not strips:
        raise ValueError('mixed support required')
    topology = sha256(repr(('fan8-v1',tuple(p.items()),edges)).encode()).hexdigest()
    return Support(topology,m,tuple(strips))


@dataclass(frozen=True)
class Run:
    topology: str
    epoch: int
    start: int
    dt_ns: int
    initial: tuple
    log: tuple


def register(support, run, window_ns):
    if (run.topology!=support.topology or any(type(x) is not int for x in (run.epoch,run.start,run.dt_ns,window_ns))
        or min(run.epoch,run.start)<0 or run.dt_ns<=0 or window_ns<=0 or window_ns%run.dt_ns
        or not run.log or len(run.log)%(window_ns//run.dt_ns)):
        raise ValueError('support or clock')
    m=support.mesh; prior=run.initial
    for a,b,rs,_,_ in run.log:
        if a!=prior or len(a)!=len(m.keys) or len(b)!=len(m.keys) or len(rs)!=len(m.faces):
            raise ValueError('history shape')
        if any(len(x)!=4 or any(type(v) is not F for v in x) or x[0]<0 or x[3]<0 for x in a+b):
            raise ValueError('state')
        for (i,j,v),face in zip(rs,m.faces,strict=True):
            if (i,j)!=face[:2] or len(v)!=4 or any(type(x) is not F for x in v) or (j is None and (v[0] or v[3])):
                raise ValueError('receipt identity')
        prior=b
    audit_scan(run.log)
    width=window_ns//run.dt_ns; out={}
    for t in range(0,len(run.log),width):
        lo=run.start+t*run.dt_ns; hi=lo+window_ns
        for group,e,fine,k,sign in support.strips:
            gross=[]
            for d in (0,3):
                v=[row[2][k][2][d]*sign for row in run.log[t:t+width]]
                gross.extend((sum(max(x,0) for x in v),sum(max(-x,0) for x in v)))
            out[(support.topology,run.epoch,lo,hi,group,e,fine)]=tuple(gross)
    return out


def compare(support, low, ref, window_ns):
    if low.initial!=ref.initial or low.epoch!=ref.epoch or low.start!=ref.start or low.dt_ns<=ref.dt_ns:
        raise ValueError('comparison identity')
    a,b=register(support,low,window_ns),register(support,ref,window_ns)
    if a.keys()!=b.keys():
        raise ValueError('comparison support')
    rows=[]
    for k in a:
        l,r=a[k],b[k]; ln=l[2]-l[3]; rn=r[2]-r[3]
        # Existing T05 stock for gross mass; signed net debt is diagnostic only.
        gross=tuple(stock(F(x)*NG) for x in (l[2],l[3],r[2],r[3]))
        delta=(rn-ln)*NG; integer=int(delta); debt=delta-integer
        assert integer+debt==delta
        rows.append((k,l,r,gross,integer,debt))
    return tuple(rows)
