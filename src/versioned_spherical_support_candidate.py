"""M214 immutable declared spherical support; diagnostic only, no authority."""
from dataclasses import dataclass
import json
from src.m0 import canonical, digest
from src.deep_frame_reference import Stamp, EPOCH
from src.plate_rotation_candidate import unit
from src.curved_membership_candidate import lookup


def need(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Declaration:
    payload: str
    pin: str


def _binding(b):
    need(type(b) is dict and set(b)=={'world','frame','datum','version','tick_ns'}, 'binding')
    need(type(b['world']) is str and 0<len(b['world'])<=128 and b['frame']=='synthetic-body-fixed' and b['datum']=='nominal-sphere-6371000m', 'identity')
    need(type(b['version']) is int and 0<=b['version']<=10**30, 'version')
    Stamp(EPOCH,b['tick_ns'])


def declare(binding, args=None):
    _binding(binding)
    if args is None:
        data=dict(binding=binding, support=None)
    else:
        need(type(args) is tuple and len(args)==9 and args[0]==binding, 'source binding')
        b,rect,stocks,pin,enabled,axis,rate,start,end=args
        need(type(stocks) is dict and all(type(k) is int and type(v) is int for k,v in stocks.items()), 'stock types')
        need(type(start) is Stamp and type(end) is Stamp, 'stamps')
        need(type(rect) in (tuple,list) and len(rect)==4 and all(type(v) is int for v in rect) and type(axis) is tuple, 'geometry encoding')
        data=dict(binding=binding,support=dict(rect=rect,stocks=sorted(stocks.items()),source_pin=pin,enabled=enabled,axis=axis,rate=rate,start=start.ns,end=end.ns))
    return Declaration(canonical(data),digest(['m214-declaration-v1',data]))


def _decode(d):
    need(type(d) is Declaration and type(d.payload) is str and len(d.payload)<=2_000_000 and type(d.pin) is str,'declaration')
    data=json.loads(d.payload)
    need(type(data) is dict and set(data)=={'binding','support'} and canonical(data)==d.payload and digest(['m214-declaration-v1',data])==d.pin,'content pin')
    b,s=data['binding'],data['support'];_binding(b)
    if s is None:return b,None,None
    need(type(s) is dict and set(s)=={'rect','stocks','source_pin','enabled','axis','rate','start','end'}, 'support fields')
    need(type(s['rect']) is list and len(s['rect'])==4 and all(type(v) is int for v in s['rect']) and type(s['axis']) is list and len(s['axis'])==3, 'geometry encoding')
    pairs=s['stocks']; need(type(pairs) is list and all(type(p) is list and len(p)==2 and all(type(v) is int for v in p) for p in pairs),'stock encoding')
    stocks=dict(pairs);need(len(stocks)==len(pairs) and pairs==[list(p) for p in sorted(stocks.items())],'stock order')
    args=(b,tuple(s['rect']),stocks,s['source_pin'],s['enabled'],tuple(s['axis']),s['rate'],Stamp(EPOCH,s['start']),Stamp(EPOCH,s['end']))
    return b,args,stocks


def expected(d):
    b,_,_=_decode(d)
    return (b['world'],b['version'],b['tick_ns'],d.pin)


def report(entries, *, batched=False):
    """Entries are (declaration, independently expected identity/pin, unit points)."""
    need(type(batched) is bool and type(entries) is tuple and 1<=len(entries)<=64,'batch')
    last={};rows=[];total=0
    for row in entries:
        need(type(row) is tuple and len(row)==3,'request')
        d,want,pts=row
        b,args,stocks=_decode(d)
        key=(b['world'],b['version'],b['tick_ns'],d.pin)
        need(type(want) is tuple and len(want)==4 and type(want[0]) is str and type(want[1]) is int and type(want[2]) is int and type(want[3]) is str and want==key,'stale or wrong expectation')
        prev=last.get(key[0])
        if prev is not None:
            pk,pd=prev
            need((key==pk and d==pd) or (key[1]>pk[1] and key[2]>pk[2]),'ambiguous or reversed version')
        last[key[0]]=(key,d)
        need(type(pts) is tuple,'points')
        total+=len(pts);need(total<=16384,'query budget')
        for p in pts:unit(p)
        rows.append((d,key,args,stocks,pts))
    out=[]
    def emit(row,hits):
        d,key,args,stocks,pts=row
        if args is None:
            points=tuple(('unknown_support',None) for p in pts)
        else:
            points=tuple(('outside_declared_support',()) if not h else ('declared_hits',tuple((i,c,kind,'unknown_stock' if c not in stocks else 'known_zero' if stocks[c]==0 else 'known_positive') for i,c,kind in h)) for h in hits)
        out.append(dict(identity=key,observation_ns=None if args is None else args[-1].ns,points=points))
    # Same-source consecutive groups only, full content comparison, no persistent cache.
    i=0
    while i<len(rows):
        row=rows[i];args=row[2];j=i+1
        if batched:
            while j<len(rows) and rows[j][0]==row[0]:j+=1
        if args is None:
            for r in rows[i:j]:emit(r,None)
        else:
            hits=lookup(args,tuple(p for r in rows[i:j] for p in r[4]),indexed=True)
            k=0
            for r in rows[i:j]:
                n=len(r[4]);emit(r,hits[k:k+n]);k+=n
        i=j
    return dict(scope='DECLARED_POINT_SUPPORT_ONLY',frames=tuple(out))
