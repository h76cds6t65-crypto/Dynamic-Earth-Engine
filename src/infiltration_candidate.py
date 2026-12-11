"""Offline ponded Green-Ampt column, no authority or unsaturated recovery."""
from decimal import Decimal as D, localcontext
from math import isqrt
from src.natural import need, bounded, NS
from src.catchment_exchange import exchange

def step(stocks, area, depth, deficit, suction, conductivity, start, end, *, bracket=False):
    need(type(stocks) is dict and set(stocks)=={'surface','soil'},'stocks')
    for v in stocks.values(): bounded(v)
    for v,lo,hi in ((area,1,10**6),(depth,1,10**9),(deficit,0,10**6),(suction,0,10**9),(conductivity,0,10**6)):
        need(type(v) is int and lo<=v<=hi,'column domain')
    need(type(start) is int and type(end) is int and 0<end-start<=10**12 and start>=0,'interval')
    cap=area*depth*deficit//10**6
    f=stocks['soil']; need(f<=cap,'incremental pore capacity')
    limit=min(stocks['surface'],cap-f); dt=end-start
    an=area*suction*deficit; tn=area*conductivity*dt
    with localcontext() as c:
        c.prec=60; a=D(an)/10**6; t=D(tn)/NS
        def elapsed(x):
            if a==0:return D(x)
            return D(x)-a*(1+D(x)/(f+a)).ln()
        if tn==0:q=0
        elif elapsed(limit)<=t:q=limit
        else:
            hi=limit
            if bracket:
                tc=(tn+NS-1)//NS; ac=(an+10**6-1)//10**6
                z=tc*tc+2*tc*(f+ac); root=isqrt(z)
                hi=min(hi,tc+root+(root*root!=z))
            lo=0
            while lo<hi:
                mid=(lo+hi+1)//2
                if elapsed(mid)<=t:lo=mid
                else:hi=mid-1
            q=lo
    r=exchange(stocks,[('infiltration','surface','soil',q)],start,end)
    return dict(exchange=r,pore_capacity_ng=cap,accepted_ng=q,capillary_numerator_ng=an,capillary_denominator=10**6,drive_numerator_ng=tn,drive_denominator=NS)
