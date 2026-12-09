"""Offline M2 preparation: synthetic equal-area land slots, never authoritative AMR."""
from dataclasses import dataclass, asdict
from src.land_cover_candidate import Cell, World, totals


def allocate(total, weights):
    """Deterministic largest remainder with exact integers; sum weights may be zero."""
    if type(total) is not int or total < 0 or any(type(v) is not int or v < 0 for v in weights):
        raise ValueError('allocation input')
    den=sum(weights)
    if not den:
        if total: raise ValueError('no allocation support')
        return (0,)*len(weights)
    q=[total*v//den for v in weights]
    order=sorted(range(len(weights)),key=lambda i:(-(total*weights[i]%den),i))
    for i in order[:total-sum(q)]: q[i]+=1
    return tuple(q)


def partition(parent):
    if type(parent) is not Cell or parent.area_m2%4 or len(parent.id)>78:
        raise ValueError('equal-area split unsupported')
    a=parent.area_m2//4
    f=allocate(parent.forest_m2,(a,)*4)
    c=allocate(parent.crop_m2,tuple(a-x for x in f))
    s=allocate(parent.standing_g,f)
    return tuple(Cell(f'{parent.id}/{i}',a,f[i],c[i],a-f[i]-c[i],s[i]) for i in range(4))


@dataclass(frozen=True)
class Lineage:
    parent: Cell
    children: tuple
    def __post_init__(self):
        if type(self.children) is not tuple or self.children!=partition(self.parent):
            raise ValueError('invalid synthetic lineage')


def check_namespace(w):
    ids={c.id for c in w.cells}
    for name in ids:
        parts=name.split('/')
        if not parts[0] or any(p not in ('0','1','2','3') for p in parts[1:]):
            raise ValueError('reserved lineage namespace')
        if any('/'.join(parts[:i]) in ids for i in range(1,len(parts))):
            raise ValueError('ancestor and descendant active')


def transition(w, cells):
    n=World(tuple(sorted(cells,key=lambda c:c.id)),w.wood_g,w.slash_g,w.work_left,w.version+1)
    check_namespace(n)
    if totals(w)!=totals(n) or w.work_left!=n.work_left: raise ArithmeticError('refinement ledger')
    return n


def split(w, parent_id):
    check_namespace(w)
    p=next((c for c in w.cells if c.id==parent_id),None)
    if p is None: raise ValueError('missing parent')
    children=partition(p); record=Lineage(p,children)
    return transition(w,tuple(c for c in w.cells if c.id!=parent_id)+children),record


def merge(w, record, *, acknowledge_loss=False):
    check_namespace(w)
    if type(record) is not Lineage or type(acknowledge_loss) is not bool: raise ValueError('lineage or acknowledgement')
    ids={c.id for c in record.children}
    current=tuple(c for c in w.cells if c.id in ids)
    if len(current)!=4 or any(c.area_m2!=record.parent.area_m2//4 for c in current): raise ValueError('direct siblings required')
    modified=current!=record.children
    if modified and not acknowledge_loss: raise ValueError('spatial detail loss requires acknowledgement')
    p=Cell(record.parent.id,*(sum(getattr(c,k) for c in current) for k in ('area_m2','forest_m2','crop_m2','fallow_m2','standing_g')))
    n=transition(w,tuple(c for c in w.cells if c.id not in ids)+(p,))
    return n,{'parent_before':asdict(record.parent),'children_before_merge':[asdict(c) for c in current], 'parent_after':asdict(p),'modified':modified,'allocation':'synthetic; not observed geometry','version_before':w.version,'version_after':n.version}
