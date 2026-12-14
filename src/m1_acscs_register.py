"""R01: explicit fixed 2D face/time support, research only; integrated ng receipts."""
from dataclasses import dataclass
from m1_acscs import Face, correct, require

@dataclass(frozen=True)
class Strip:
    owner: str
    lo: int
    hi: int

@dataclass(frozen=True)
class Window:
    id: str
    left: str
    right: str
    quantity: str
    epoch: int
    lo: int
    hi: int
    start: int
    end: int
    low: int
    strips: tuple

@dataclass(frozen=True)
class FineReceipt:
    id: str
    face: str
    owner: str
    quantity: str
    epoch: int
    lo: int
    hi: int
    start: int
    end: int
    mass: int


def name(v):
    return isinstance(v, str) and bool(v)


def integer(*v):
    return all(type(x) is int for x in v)


def synchronize(stock, windows, receipts, upper=None, threshold=1):
    """One quantity/epoch per batch. Fine mass already integrated; no sign reversal."""
    windows, receipts = tuple(windows), tuple(receipts)
    require(bool(windows), 'empty windows')
    require(all(isinstance(w, Window) and all(map(name, (w.id,w.left,w.right,w.quantity))) and
                w.left != w.right and integer(w.epoch,w.lo,w.hi,w.start,w.end,w.low) and
                w.epoch >= 0 and w.lo < w.hi and 0 <= w.start < w.end and w.low >= 0
                for w in windows), 'window identity/support')
    require(len({w.id for w in windows}) == len(windows), 'duplicate window')
    require(len({(w.quantity,w.epoch,w.start,w.end) for w in windows}) == 1, 'batch identity/time')
    byface = {w.id:{} for w in windows}
    for w in windows:
        require(bool(w.strips) and all(isinstance(s, Strip) and name(s.owner) and
                    integer(s.lo,s.hi) and s.lo < s.hi for s in w.strips), 'strip shape')
        pos=w.lo
        for s in sorted(w.strips,key=lambda x:x.lo):
            require(s.lo == pos and s.hi <= w.hi and s.owner not in byface[w.id], 'strip coverage/owner')
            byface[w.id][s.owner]=(s,[])
            pos=s.hi
        require(pos == w.hi, 'incomplete strip coverage')
    lookup={w.id:w for w in windows}; seen=set()
    for r in receipts:
        require(isinstance(r,FineReceipt) and all(map(name,(r.id,r.face,r.owner,r.quantity))) and
                integer(r.epoch,r.lo,r.hi,r.start,r.end,r.mass), 'receipt shape')
        require(r.id not in seen, 'duplicate receipt');seen.add(r.id)
        require(r.face in lookup and r.owner in byface[r.face], 'face/owner')
        w=lookup[r.face];s,rs=byface[r.face][r.owner]
        require((r.quantity,r.epoch,r.lo,r.hi)==(w.quantity,w.epoch,s.lo,s.hi), 'receipt identity/support')
        require(w.start <= r.start < r.end <= w.end and r.mass >= 0, 'receipt time/mass')
        rs.append(r)
    faces=[]; records={}
    for w in sorted(windows,key=lambda x:x.id):
        total=0; ids=[]
        for s,rs in sorted(byface[w.id].values(),key=lambda x:x[0].lo):
            pos=w.start
            for r in sorted(rs,key=lambda x:x.start):
                require(r.start == pos, 'time gap/overlap')
                pos=r.end; total+=r.mass;ids.append(r.id)
            require(pos == w.end, 'incomplete time coverage')
        faces.append(Face(w.id,w.left,w.right,w.low,total))
        records[w.id]=dict(fine_ids=ids,reference_ng=total,support=[w.lo,w.hi,w.start,w.end],quantity=w.quantity,epoch=w.epoch)
    final, corrections=correct(stock,faces,upper=upper,threshold=threshold)
    for c in corrections:
        records[c['id']].update(c,unresolved_ng=c['reference']-c['flux'])
    return final,[records[w.id] for w in sorted(windows,key=lambda x:x.id)]
