"""Offline pure-water phase bookkeeping at the melting point, not a climate solver."""
from fractions import Fraction
from math import gcd
from src.natural import need, bounded
from src.catchment_exchange import exchange

PAIRS=(('land','land_ice','land_liquid'),('snow','snow','snow_liquid'),
       ('permafrost','permafrost_ice','soil_liquid'),('floating','floating_ice','ocean_liquid'))
STORES=tuple(s for _,i,l in PAIRS for s in (i,l))
LATENT_NJ_PER_NG=334


def step(stocks, heat_nj, drain_ng, area_mm2, start, end, *, gcd_depth=False):
    need(type(stocks) is dict and set(stocks)==set(STORES),'stock schema')
    need(type(heat_nj) is dict and set(heat_nj)=={k for k,_,_ in PAIRS},'heat schema')
    for v in stocks.values(): bounded(v)
    for q in heat_nj.values():
        need(type(q) is int,'heat type'); bounded(abs(q))
    bounded(drain_ng)
    need(type(area_mm2) is int and 1<=area_mm2<=10**15,'fixed ocean area')
    edges=[]; heat={}
    for k,i,l in PAIRS:
        q=heat_nj[k]; src,dst=(i,l) if q>=0 else (l,i)
        m=min(stocks[src],abs(q)//LATENT_NJ_PER_NG)
        used=m*LATENT_NJ_PER_NG*(1 if q>=0 else -1)
        edges.append((k+'-phase',src,dst,m))
        heat[k]=dict(supplied_nj=q,used_nj=used,unused_nj=q-used)
    edges.append(('land-drain','land_liquid','ocean_liquid',drain_ng))
    r=exchange(stocks,edges,start,end)
    after=r['after_ng']; delta=sum(after[l]-stocks[l] for _,_,l in PAIRS)*LATENT_NJ_PER_NG
    used=sum(x['used_nj'] for x in heat.values())
    need(delta==used,'latent accounting')
    ocean_delta=after['ocean_liquid']+after['floating_ice']-stocks['ocean_liquid']-stocks['floating_ice']
    if gcd_depth:
        g=gcd(ocean_delta,area_mm2); depth=[ocean_delta//g,area_mm2//g]
    else:
        d=Fraction(ocean_delta,area_mm2); depth=[d.numerator,d.denominator]
    return dict(exchange=r,heat=heat,latent_change_nj=delta,heat_residual_nj=used-delta,
                ocean_equivalent_change_ng=ocean_delta,ideal_depth_change_nm=depth,
                ocean_area_mm2=area_mm2,scope='fixed-area equal-density freely floating pure-water ideal')
