"""Offline single-column and closed surface basin; prescribed split, not weather."""
from math import fsum
from src.natural import need, bounded, NS
from src.m0 import digest
from src.regional_moisture_candidate import step as regional, CPV
from src.moisture_condensation_candidate import NG, T0, L
from src.solute_candidate import step as solute, LAND
from src.water_cycle_candidate import STORES, LINKS, LATENT_NJ_PER_NG
from src.solar_thermal_candidate import real


def step(s, f, *, integer=False):
    need(type(s) is dict and set(s)=={'support','version','tick','parcel','surface','tracer','cap'},'state schema')
    support=s['support'];need(type(support) is list and len(support)==5 and all(type(x) is str and x for x in support[:4]) and type(support[4]) is int and support[4]>0,'support')
    v=bounded(s['version']);t=bounded(s['tick']);bounded(v+1)
    need(type(f) is dict and set(f)=={'support','version','start','end','state_pin','evap_rate','energy_nj','donor_k'},'forcing schema')
    need(type(f['support']) is list and len(f['support'])==5 and type(f['support'][4]) is int and f['support']==support and type(f['version']) is int and f['version']==v and type(f['start']) is int and f['start']==t and f['state_pin']==digest(s),'binding')
    end=bounded(f['end']);dt=end-t;need(0<dt<=NS and NS%dt==0,'exact rain rate domain')
    p=s['parcel'];land=s['surface'];need(type(p) is list and len(p)==7 and type(land) is list and len(land)==2,'parcel/surface')
    vapor,cloud,dry,temp,pressure,c,tau=p;mass,heat=land
    rate=bounded(f['evap_rate']);budget=bounded(f['energy_nj']);donor=real(f['donor_k'],T0,320,'donor temperature')
    a=regional({'air':(*p[:6],'land',tau)},{'land':land},[],t,end)
    rain=a['land']['land'][0]-mass
    stocks=dict.fromkeys(STORES,0);stocks.update(vapor=vapor,cloud=cloud,surface=mass)
    rates=dict.fromkeys((k for k,_,_ in LINKS),0);rates.update(rain=bounded(rain*(NS//dt)),evaporation=rate)
    tracer={k:[0,0] for k in LAND};tracer['surface']=s['tracer'];caps=dict.fromkeys(LAND,0);caps['surface']=s['cap']
    b=solute(stocks,rates,0,budget,t,end,tracer,caps,fraction=not integer)
    w=b['water'];after=w['exchange']['after_ng'];evap=w['accepted_ng']['evaporation']
    need(w['accepted_ng']['rain']==rain and after['cloud']==a['exchange']['after_ng']['c:air'] and after['surface']==mass+rain-evap,'rain projection mismatch')
    moved=CPV*(donor-T0)*(evap/NG);need(moved<=heat,'start land sensible donor')
    adj=a['adjustment']['air'];final_v=bounded(adj['vapor_after_ng']+evap);final_c=adj['cloud_after_ng'];need(final_v*25<=dry,'final vapor domain')
    final_t=real(adj['end_k']+moved/c,T0,320,'final temperature')
    final_heat=real(a['land']['land'][1]-moved,0,1e12,'land sensible')
    residual=fsum((c*(final_t-temp),L*((final_v-vapor)/NG),final_heat-heat,-w['energy']['used_nj']/1e9))
    water_res=final_v+final_c+after['surface']-vapor-cloud-mass
    need(water_res==0 and abs(residual)<=1e-4 and b['tracer_residual_pmol']==0,'interface closure')
    new=dict(s,version=v+1,tick=end,parcel=[final_v,final_c,dry,final_t,pressure,c,tau],surface=[after['surface'],final_heat],tracer=list(b['after_pmol']['surface']))
    return dict(state=new,regional=a,land_projection=b,rain_ng=rain,evap_ng=evap,evap_sensible_j=moved,external_latent_used_nj=w['energy']['used_nj'],water_residual_ng=water_res,energy_residual_j=residual,scope='SYNTHETIC_SPLIT_NOT_ACTIVATED')
