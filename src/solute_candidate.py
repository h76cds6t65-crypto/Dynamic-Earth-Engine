"""Bounded offline nonvolatile tracer; no chemical or authority model."""
from fractions import Fraction
from src.natural import need, bounded
from src.catchment_exchange import exchange
from src.water_cycle_candidate import step as water_step

LAND=('surface','soil','lake','groundwater')
ADVECTION=(('infiltration','surface','soil'),('runoff','surface','lake'),('recharge','soil','groundwater'))

def partition(total,water,cap):
    d=min(total,water*cap)
    return d,total-d

def step(stocks,rates,soil_capacity_ng,energy_nj,start,end,tracer,capacity,*,fraction=False):
    need(type(tracer) is dict and set(tracer)==set(LAND),'tracer schema')
    need(type(capacity) is dict and set(capacity)==set(LAND),'capacity schema')
    r=water_step(stocks,rates,soil_capacity_ng,energy_nj,start,end)
    totals={}
    for k in LAND:
        row=tracer[k]
        need(type(row) in (tuple,list) and len(row)==2,'tracer row')
        d,s=row
        for x in (d,s,capacity[k]):bounded(x)
        totals[k]=bounded(d+s)
        need((d,s)==partition(totals[k],stocks[k],capacity[k]),'start partition')
    edges=[]
    for k,a,b in ADVECTION:
        m=r['accepted_ng'][k]
        num=tracer[a][0]*m
        w=stocks[a]
        q=(int(Fraction(num,w)) if fraction else num//w) if w else 0
        edges.append((k,a,b,q))
    s=exchange(totals,edges,start,end)
    after={k:partition(s['after_ng'][k],r['exchange']['after_ng'][k],capacity[k]) for k in LAND}
    # All solids are immobile during transport; repartition after simultaneous water/tracer exchange.
    need(all(s['outgoing_ng'][k]<=tracer[k][0] for k in LAND),'dissolved donor')
    residual=sum(sum(v) for v in after.values())-sum(totals.values())
    need(residual==0,'tracer conservation')
    return dict(water=r,transport_pmol=s['transfers'],before_pmol={k:list(tracer[k]) for k in LAND},
                after_pmol={k:list(v) for k,v in after.items()},tracer_residual_pmol=residual)
