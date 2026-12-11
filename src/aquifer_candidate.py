"""Offline lumped saturated Darcy exchange; not authoritative groundwater."""
from fractions import Fraction as F
from src.natural import need, bounded, NS
from src.catchment_exchange import exchange

STORES=('A','B','surface','pumped')

def ratio(x):
    return [x.numerator,x.denominator]

def step(stocks, storage, datum, geometry, recharge, pump, start, end, *, integer=False):
    need(type(stocks) is dict and set(stocks)==set(STORES),'stocks')
    need(type(storage) in (list,tuple) and len(storage)==2,'storage')
    need(type(datum) in (list,tuple) and len(datum)==2,'datum')
    need(type(geometry) in (list,tuple) and len(geometry)==3,'geometry')
    for v in (*stocks.values(),*storage,*geometry,recharge,pump):
        bounded(v)
    sa,sb=storage
    k,area,length=geometry
    need(sa>0 and sb>0 and area>0 and length>0,'positive geometry/storage')
    need(all(type(d) is int and abs(d)<=2**63-1 for d in datum),'head datum')
    need(type(start) is int and type(end) is int and 0<=start<end,'interval')
    dt=end-start
    gn=k*area
    alpha=F(gn*dt*(sa+sb),length*NS*sa*sb)
    need(alpha<=1,'exchange time step')
    hA=F(datum[0])+F(stocks['A'],sa)
    hB=F(datum[1])+F(stocks['B'],sb)
    if integer:
        hd=(datum[0]-datum[1])*sa*sb+stocks['A']*sb-stocks['B']*sa
        numerator=gn*dt*hd
        denominator=length*NS*sa*sb
        amount=abs(numerator)//denominator
        exact=F(numerator,denominator)
    else:
        exact=F(gn,length)*(hA-hB)*F(dt,NS)
        amount=int(abs(exact))
    a,b=('A','B') if exact>=0 else ('B','A')
    r=exchange(stocks,[('darcy',a,b,amount),('recharge','surface','A',recharge),('pump','A','pumped',pump)],start,end)
    out=r['after_ng']
    ah=F(datum[0])+F(out['A'],sa)
    bh=F(datum[1])+F(out['B'],sb)
    return dict(exchange=r,head_before_mm=[ratio(hA),ratio(hB)],head_after_mm=[ratio(ah),ratio(bh)],alpha=ratio(alpha),signed_exact_ng=ratio(exact),accepted_darcy_ng=amount)
