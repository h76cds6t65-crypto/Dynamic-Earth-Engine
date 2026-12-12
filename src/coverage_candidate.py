"""Read-only evidence coverage, not physical remapping or observation assimilation."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Field:
    source: str
    pin: str
    case: int
    layer: str
    quantity: str
    unit: str
    operator: str
    time: tuple | None
    support: tuple | None
    value: int | float | None

    def __post_init__(self):
        if not all(type(x) is str and x for x in (self.source,self.layer,self.quantity,self.unit,self.operator)):
            raise ValueError('identity')
        if len(self.pin)!=64 or any(c not in '0123456789abcdef' for c in self.pin) or type(self.case) is not int or self.case<0:
            raise ValueError('source identity')
        if self.time is not None and (type(self.time) is not tuple or len(self.time)!=2 or any(type(x) is not int for x in self.time) or not 0<=self.time[0]<=self.time[1]):
            raise ValueError('time')
        if self.support is not None and (type(self.support) is not tuple or len(self.support)!=4 or not all(type(x) is str and x for x in self.support)):
            raise ValueError('world/frame/datum/support')
        if self.value is not None and (type(self.value) not in (int,float) or not isfinite(self.value)):
            raise ValueError('value')

    @property
    def key(self): return self.source,self.pin,self.case,self.layer,self.quantity


def compatible(a,b):
    return (a.support is not None and a.time is not None and a.value is not None and b.value is not None
            and a.support==b.support and a.time==b.time and a.layer==b.layer
            and (a.quantity,a.unit,a.operator)==(b.quantity,b.unit,b.operator)
            and (a.source,a.pin,a.case)==(b.source,b.pin,b.case))


def query(rows,keys,*,indexed=True):
    ids=[r.key for r in rows]
    if len(set(ids))!=len(ids): raise ValueError('duplicate field')
    idx=dict(zip(ids,rows)) if indexed else None
    return tuple(idx.get(k) if indexed else next((r for r in rows if r.key==k),None) for k in keys)


def project(rad,rpin,marine,mpin):
    out=[]
    for i,r in enumerate(rad['rows']):
        d,u,s,e,_=r['got']
        for j,(a,b) in enumerate(zip(d,u)):
            for q,v in [('down_absorbed',a),('up_absorbed',b)]:
                out.append(Field('M139',rpin,i,str(j),q,'J/m2','interval-total',None,None,v))
        for l,q,v in [('surface','absorbed',s),('space','escaped',e)]:
            out.append(Field('M139',rpin,i,l,q,'J/m2','interval-total',None,None,v))
    for i,r in enumerate(marine['rows']):
        c=r['result']['carrier']; t=c['end_ns']
        for l,stock in r['result']['after'].items():
            for q,v in sorted(stock.items()):
                unit='peq' if q=='alkalinity_peq' else 'pmol C' if q=='dic_pmol_c' else 'pmol'
                out.append(Field('M140',mpin,i,l,q,unit,'end-stock',(t,t),None,v))
    return tuple(out)
