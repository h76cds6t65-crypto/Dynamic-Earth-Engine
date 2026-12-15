"""Fan8 mask transition at a verified synchronous boundary; not durable authority."""
from fractions import Fraction as F
from src.mixed_mesh_candidate import _area2
from src.r02_independent_support import stitch
from src.r02_joint_checkpoint import context, genesis, wire
from src.m0 import digest, canonical


def groups(polys, indexed):
    owners = sorted({owner for owner, _ in polys.values()})
    if not indexed:
        return {o: tuple(k for k, (p, _) in polys.items() if p == o) for o in owners}
    out = {o: [] for o in owners}
    for k, (o, _) in polys.items():
        out[o].append(k)
    return {o: tuple(ks) for o, ks in out.items()}


def energy(row, area):
    h, px, py, _ = row
    return ((px*px+py*py)/(2*h) if h else F(0), F(981,100)*h*h/(2*area))


def transition(old, new, journal, expected, budget, *, indexed=True):
    """Return new context, stocks and auditable bridge, leaving source untouched.

    Energy units per density; bed must be constant within every changed parent.
    Caller retains trusted external head; new Journal clock is epoch-relative.
    """
    if type(budget) is not F or budget < 0 or type(indexed) is not bool:
        raise ValueError('budget/flag')
    spec = lambda p: (p.name,p.rows,p.cols,p.side,p.origin)
    if tuple(map(spec,old)) != tuple(map(spec,new)) or all(a.mask==b.mask for a,b in zip(old,new,strict=True)):
        raise ValueError('mask-only transition required')
    p, _, _ = stitch(*old)
    q, _, _ = stitch(*new)
    c = journal.c
    if context(*old,c.bed,c.epoch) != c:
        raise ValueError('old context')
    _, head, stocks = journal.verify()
    if type(expected) is not tuple or canonical(head) != canonical(expected):
        raise ValueError('stale external head')
    if tuple(p) != c.mesh.keys:
        raise ValueError('old ownership')
    area = lambda poly: F(_area2(poly),8000000)
    before = dict(zip(p,stocks,strict=True)); bed = dict(zip(p,c.bed,strict=True))
    g0,g1 = groups(p,indexed),groups(q,indexed)
    if g0.keys()!=g1.keys():
        raise ValueError('parent support')
    out={}; z={}; receipts=[]; loss=F(0)
    for owner, keys in g0.items():
        dest=g1[owner]
        a0={k:area(p[k][1]) for k in keys}; a1={k:area(q[k][1]) for k in dest}
        total=sum(a0.values())
        if total!=sum(a1.values()) or min(*a0.values(),*a1.values())<=0:
            raise ValueError('area closure')
        if keys==dest:
            if a0!=a1:raise ValueError('unchanged cell area')
            for k in keys:out[k]=before[k];z[k]=bed[k]
            continue
        if {len(keys),len(dest)}!={1,8} or len({bed[k] for k in keys})!=1:
            raise ValueError('unsupported remap/heterogeneous bed')
        stock=tuple(map(sum,zip(*(before[k] for k in keys))))
        for k in dest:
            out[k]=tuple(v*a1[k]/total for v in stock);z[k]=bed[keys[0]]
        if tuple(map(sum,zip(*(out[k] for k in dest))))!=stock:
            raise ArithmeticError('local stock closure')
        e0=tuple(map(sum,zip(*(energy(before[k],a0[k]) for k in keys))))
        e1=tuple(map(sum,zip(*(energy(out[k],a1[k]) for k in dest))))
        delta=tuple(b-a for a,b in zip(e0,e1))
        if any(v>0 for v in delta):raise ArithmeticError('energy creation')
        loss-=sum(delta)
        receipts.append((owner,keys,dest,stock,delta))
    if loss>budget:raise ValueError('energy budget')
    x=tuple(out[k] for k in q)
    if tuple(map(sum,zip(*x)))!=tuple(map(sum,zip(*stocks))):raise ArithmeticError('global stock closure')
    nxt=context(*new,tuple(z[k] for k in q),c.epoch+1)
    if not any('/t' in k for k in q) or all('/t' in k for k in q):raise ValueError('mixed mesh required')
    pin=digest(genesis(nxt,x))
    bridge=wire((head,nxt.identity,nxt.epoch,pin,head[3],budget,loss,receipts))
    return nxt,x,bridge
