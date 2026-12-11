"""Bounded liquid-only isobaric saturation adjustment, not weather/rain.
Integer ng water; constant effective heat capacity and latent enthalpy.
"""
import math
from src.natural import bounded, need
from src.solar_thermal_candidate import real

NG=10**12
L=2.5e6
RV=461.5
EPS=.622
T0=273.15
E0=611.2


def saturation(t,p,dry):
    e=E0*math.exp((L/RV)*(1/T0-1/t))
    return dry*EPS*e/(p-e)


def adjust(vapor_ng,cloud_ng,dry_ng,temperature_k,pressure_pa,capacity_j_k,tick_ns,*,accelerated=False):
    for v in (vapor_ng,cloud_ng,dry_ng): bounded(v)
    need(NG<=dry_ng<=1000*NG and vapor_ng*25<=dry_ng,'parcel mass domain')
    t=real(temperature_k,T0,320,'temperature')
    p=real(pressure_pa,60000,110000,'pressure')
    c=real(capacity_j_k,1000*dry_ng/NG,4000*dry_ng/NG,'capacity')
    need(type(tick_ns) is int and tick_ns>=0,'event tick')
    k=L/(c*NG)
    def f(q): return vapor_ng-q-saturation(t+k*q,p,dry_ng)
    # Only evaluate within the liquid temperature domain.
    hi=min(vapor_ng,max(0,math.floor((320-t)/k)))
    if f(0)<=0: q=0
    else:
        need(f(hi)<=0,'no equilibrium in domain')
        lo=0
        while hi-lo>1:
            if accelerated:
                temp=t+k*lo
                e=E0*math.exp((L/RV)*(1/T0-1/temp))
                sat=dry_ng*EPS*e/(p-e)
                derivative=1+dry_ng*EPS*p*e/(p-e)**2*(L/RV)/temp**2*k
                estimate=lo+math.ceil((vapor_ng-lo-sat)/derivative)
                mid=estimate if lo<estimate<hi else (lo+hi)//2
            else: mid=(lo+hi)//2
            if f(mid)>0: lo=mid
            else: hi=mid
        q=hi
    end_t=t+k*q
    need(T0<=end_t<=320,'final temperature domain')
    after_cloud=bounded(cloud_ng+q)
    heat=L*(q/NG)
    return dict(tick_ns=tick_ns,kind='instantaneous_liquid_adjustment',unit='ng',vapor_before_ng=vapor_ng,cloud_before_ng=cloud_ng,dry_ng=dry_ng,pressure_pa=p,capacity_j_k=c,start_k=t,end_k=end_t,condensed_ng=q,vapor_after_ng=vapor_ng-q,cloud_after_ng=after_cloud,water_residual_ng=vapor_ng-q+after_cloud-vapor_ng-cloud_ng,latent_release_j=heat,sensible_change_j=c*(end_t-t),energy_residual_j=c*(end_t-t)-heat,saturation_after_ng=saturation(end_t,p,dry_ng))
