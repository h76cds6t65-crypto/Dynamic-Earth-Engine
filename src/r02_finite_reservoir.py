"""Isolated finite well-mixed pool; pure all-or-nothing window candidate."""
from dataclasses import dataclass
from fractions import Fraction as F
from src.r02_nonflat_feedback import advance_open, audit_sided


@dataclass(frozen=True)
class Reservoir:
    water: F
    sediment: F
    area: F
    datum: F

    def __post_init__(self):
        if any(type(v) is not F for v in (self.water,self.sediment,self.area,self.datum)) or min(self.water,self.sediment)<0 or self.area<=0 or (not self.water and self.sediment):
            raise ValueError('reservoir stock/geometry')

    def boundary(self, faces):
        return {k:(self.datum+self.water/self.area,self.sediment/self.water if self.water else F(0)) for k in faces}


@dataclass(frozen=True)
class Domain:
    id: str
    mesh: object
    x: tuple
    bed: tuple
    pore: tuple
    datum: tuple
    faces: tuple


def totals(rows):
    net=tuple(sum((r[-2][i] for r in rows),F(0)) for i in range(4))
    gross=tuple(sum((r[-1][i] for r in rows),F(0)) for i in range(4))
    if gross[0]-gross[1]!=net[0] or gross[2]-gross[3]!=net[3]:
        raise ArithmeticError('gross closure')
    return net,gross


def settle(pool,net,gross):
    if len(net)!=4 or len(gross)!=4 or any(type(v) is not F for v in (*net,*gross)) or min(gross)<0 or gross[0]-gross[1]!=net[0] or gross[2]-gross[3]!=net[3]:
        raise ValueError('signed budget')
    # No opening-window credit from other domains' exports.
    if gross[0]>pool.water or gross[2]>pool.sediment:
        raise ValueError('shared reservoir opening donor budget')
    return Reservoir(pool.water-net[0],pool.sediment-net[3],pool.area,pool.datum)


def advance_pool(pool,domains,dt):
    if type(pool) is not Reservoir or not domains or any(type(d) is not Domain or type(d.id) is not str or not d.id or type(d.faces) is not tuple or len(set(d.faces))!=len(d.faces) for d in domains):
        raise ValueError('domain identity')
    if len({d.id for d in domains})!=len(domains):raise ValueError('duplicate domain')
    ordered=tuple(sorted(domains,key=lambda d:d.id))
    rows=tuple(advance_open(d.mesh,d.x,d.bed,d.pore,d.datum,dt,pool.boundary(d.faces)) for d in ordered)
    net,gross=totals(rows);new=settle(pool,net,gross)
    updated=tuple(Domain(d.id,d.mesh,*r[:3],d.datum,d.faces) for d,r in zip(ordered,rows,strict=True))
    def inventory(ds,p):
        return (p.water+sum(sum(v[0] for v in d.x)+sum(d.pore) for d in ds),p.sediment+sum(sum(v[3] for v in d.x)+sum(d.bed) for d in ds))
    if inventory(ordered,pool)!=inventory(updated,new):raise ArithmeticError('shared inventory closure')
    for i in range(2):
        change=sum(sum(v[i+1] for v in d.x)-sum(v[i+1] for v in a.x) for a,d in zip(ordered,updated))
        if change!=net[i+1]+sum(r[8][i]+r[9][i]-sum(p[i+2] for p in r[5]) for r in rows):raise ArithmeticError('shared momentum ledger')
    # Equal/opposite open impulse allocated to prescribed external support, not pool velocity.
    return new,updated,rows,net,gross,tuple(-v for v in net[1:3])


def reaudit(pool,domains,rows):
    """Accounting control: same already accepted logs, not a replacement for first audit."""
    ledgers=[]
    for d,r in zip(sorted(domains,key=lambda d:d.id),rows,strict=True):
        *_,net,gross=audit_sided(d.mesh,r[3],boundary=pool.boundary(d.faces))
        ledgers.append((net,gross))
    return totals(ledgers)
