"""Offline finite prescribed terrestrial exchange; no authority or calibrated rates."""
from fractions import Fraction
from src.natural import need, bounded, NS
from src.catchment_exchange import exchange
from src.moisture_condensation_candidate import L

STORES=('cloud','surface','soil','lake','groundwater','vapor')
LINKS=(('rain','cloud','surface'),('infiltration','surface','soil'),('evaporation','surface','vapor'),('runoff','surface','lake'),('recharge','soil','groundwater'))
LATENT_NJ_PER_NG=int(L/1000) # kg=1e12 ng, J=1e9 nJ
assert LATENT_NJ_PER_NG==2500

def step(stocks,rates,soil_capacity_ng,energy_nj,start,end,*,fraction=False):
    need(type(stocks) is dict and set(stocks)==set(STORES),'store schema')
    need(type(rates) is dict and set(rates)=={k for k,_,_ in LINKS},'rate schema')
    for x in (*stocks.values(),*rates.values(),soil_capacity_ng,energy_nj):bounded(x)
    need(stocks['soil']<=soil_capacity_ng,'soil capacity')
    need(type(start) is int and type(end) is int and 0<=start<end,'interval')
    dt=end-start; edges=[]; requested={}; amount={}
    for k,a,b in LINKS:
        q=int(Fraction(rates[k]*dt,NS)) if fraction else rates[k]*dt//NS
        requested[k]=q; m=min(q,stocks[a])
        if k=='infiltration':m=min(m,soil_capacity_ng-stocks['soil'])
        if k=='evaporation':m=min(m,energy_nj//LATENT_NJ_PER_NG)
        edges.append((k,a,b,m));amount[k]=m
    r=exchange(stocks,edges,start,end)
    used=amount['evaporation']*LATENT_NJ_PER_NG; latent=(r['after_ng']['vapor']-stocks['vapor'])*LATENT_NJ_PER_NG
    need(r['after_ng']['soil']<=soil_capacity_ng and used<=energy_nj and used==latent,'capacity or energy')
    return dict(exchange=r,requested_ng=requested,accepted_ng=amount,energy=dict(supplied_nj=energy_nj,used_nj=used,unused_nj=energy_nj-used,vapor_latent_increment_nj=latent,residual_nj=used-latent))
