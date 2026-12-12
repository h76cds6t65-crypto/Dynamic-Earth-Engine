"""M161 offline synthetic energy transfer; no soil or runtime authority."""
from copy import deepcopy
from math import fsum
from src.m0 import digest, MAX
from src.natural import need, bounded, NS
from src.local_domain_candidate import Contract, packet
from src.radiation_candidate import Column, Prepared
from src.radiation_thermal_candidate import Support, State, Forcing, step as radiation
from src.moisture_water_interface import step as moisture
from src.moisture_condensation_candidate import T0, L, NG
from src.solar_thermal_candidate import real
from src.solute_candidate import LAND


def step(c,s,f,optics):
    need(type(c) is Contract and c.domain.area_mm2==10**6,'exact common 1 m2 support')
    p=packet(c,s); d=c.domain; v,t=s['version'],s['tick']; bounded(v+2);bounded(t+2*NS)
    need(type(f) is dict and set(f)=={'domain','pin','version','start','radiation_end','end','capacity','incident','evap_rate','latent_limit_nj'},'forcing schema')
    need(type(f['domain']) is list and f['domain']==d.identity and type(f['domain'][-1]) is int and f['pin']==p['state_pin'] and type(f['version']) is int and f['version']==v and type(f['start']) is int and f['start']==t and t%NS==0 and type(f['radiation_end']) is int and f['radiation_end']==t+NS and type(f['end']) is int and f['end']==t+2*NS,'domain/time/pin')
    need(type(optics) in (Column,Prepared),'optics')
    a=p['views']['M151']; heat=real(a['surface'][1],0,1e12,'land sensible'); cap=real(f['capacity'],1e6,1e7,'areal capacity');temp=real(T0+heat/cap,T0,320,'effective temperature')
    need(heat<=cap*(320-T0),'effective heat range')
    need(type(a['tracer']) is list and len(a['tracer'])==2 and all(type(x) is int and x==0 for x in a['tracer']),'unsupported tracer')
    nu=s['biomass']['nutrient'];need(type(nu) is dict and set(nu)=={'N','P'},'nutrient identity')
    for pools in nu.values():
        need(type(pools) is dict and set(pools)==set(LAND)|{'sorbed','amendment'},'nutrient pools')
        need(all(type(pools[k]) is list and len(pools[k])==2 and all(type(x) is int and x==0 for x in pools[k]) for k in LAND),'unsupported nutrient transport')
    limit=bounded(f['latent_limit_nj']);rate=bounded(f['evap_rate'])
    # Native M150 seconds are an exact projection of canonical ns within the same epoch.
    support=Support(d.world,d.frame,d.cell,d.epoch+':seconds',1)
    rs=State(support,v,t//NS,temp,cap);rf=Forcing(support,v,t//NS,t//NS+1,f['incident'])
    rn,rr=radiation(rs,rf,optics)
    mid=deepcopy(s);mid.update(version=v+1,tick=t+NS)
    h=real(fsum((heat,rr['thermal']['stored_change_j_m2'])),0,cap*(320-T0),'post radiation heat')
    mid['land']['heat']=h
    # Exact floor for the represented binary64 stock, not a rounded J->nJ multiply.
    num,den=h.as_integer_ratio();budget=min(limit,MAX,num*10**9//den)
    b=packet(c,mid);a=b['views']['M151'];af=dict(support=a['support'],version=v+1,start=t+NS,end=t+2*NS,state_pin=b['pins']['M151'],evap_rate=rate,energy_nj=budget,donor_k=T0)
    ar=moisture(a,af);an=ar['state'];used=ar['external_latent_used_nj'];need(used<=budget and used*den<=num*10**9,'finite heat donor')
    final_heat=real(fsum((an['surface'][1],-used/1e9)),0,cap*(320-T0),'post moisture heat')
    out=deepcopy(mid);out.update(version=v+2,tick=t+2*NS,air=an['parcel'][2:]);out['water'].update(vapor=an['parcel'][0],cloud=an['parcel'][1],surface=an['surface'][0]);out['land'].update(heat=final_heat,tracer=list(an['tracer']))
    w=sum(out['water'].values())-sum(s['water'].values());need(w==0 and ar['water_residual_ng']==0,'water closure')
    res=fsum((final_heat-heat,s['air'][3]*(out['air'][1]-s['air'][1]),L*(out['water']['vapor']-s['water']['vapor'])/NG,rr['atmosphere_j_m2'],rr['escaped_j_m2'],rr['thermal']['outgoing_j_m2'],-rr['incident_j_m2']))
    need(abs(res)<=1e-4,'open energy closure')
    return dict(state=out,intermediate=mid,start_pin=p['state_pin'],mid_pin=b['state_pin'],end_pin=digest(out),radiation=rr,moisture=ar,moisture_forcing=af,latent_debit_nj=used,water_residual_ng=w,energy_residual_j=res,reference={'area_m2':1,'capacity_j_m2_k':cap,'reference_k':T0,'start_effective_k':temp,'post_radiation_effective_k':rn.temperature_k,'final_effective_k':T0+final_heat/cap,'source':'prescribed_shortwave','sink':'external_OLR_escape_atmosphere','latent':'internal_land_to_vapor'},scope='SYNTHETIC_STAGED_ENERGY_NOT_ACTIVATED')
