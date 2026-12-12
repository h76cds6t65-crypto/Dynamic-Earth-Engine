"""M164: explicit synthetic soil nutrient/biomass stages after M163, not a closed ecological cycle."""
from copy import deepcopy
from src.m0 import digest
from src.natural import need, bounded
from src.aquifer_river_interface import Contact, step as water_step
from src.local_domain_candidate import packet
from src.nutrient_biomass_candidate import step as bio_step, PACK, total as bio_total
from src.solute_candidate import LAND
from src.water_cycle_candidate import LINKS

BASIS='DECLARED_ZERO_EXCESS_SOIL_AND_BOUND_WATER_HEAT_NO_GENERIC_TRACER'

def totals(c,s):
    land=s['land']; native=packet(c.runoff.land,land)['views']['M156']; r=bio_total(native)
    r['water']+=sum(land['water'][k] for k in ('A','B','pumped'))+sum(s['river'].values())+sum(x['water_ng'] for x in s['ocean'].values())
    return r

def step(c,s,f,*,indexed=False):
    need(type(c) is Contact and type(s) is dict and set(s)=={'contact','state'},'state schema')
    need(type(f) is dict and set(f)=={'pin','basis','water','release_end','end','caps','local','growth'},'forcing schema')
    need(f['pin']==digest(s) and f['basis']==BASIS,'pin/basis')
    need(type(f['water']) is dict and 'end' in f['water'],'prior forcing')
    t,m,e=map(bounded,(f['water']['end'],f['release_end'],f['end']));need(t<m<e and max(m-t,e-m)<=10**12,'stage intervals')
    prior=water_step(c,s,f['water']); current=deepcopy(prior['state']['state']); land=current['land']; v=bounded(land['version']);bounded(v+2)
    need(land['tick']==t and land['land']['heat']==0,'unsupported heat or clock')
    area,depth,porosity=land['column']['config'][:3]; cap=area*depth*porosity//10**6
    need(type(f['growth']) is dict and set(f['growth'])==set(land['biomass']['cohorts']),'growth keys')
    need(type(f['local']) is dict and set(f['local'])=={'N','P'},'local keys')
    release_growth={k:dict(request=0,capacity=n) for k,n in land['biomass']['cohorts'].items()}
    zero_local={el:dict(adsorb=0,desorb=0,amend=0) for el in ('N','P')}
    stages=[]; terminated=False
    for start,end,local,growth in ((t,m,f['local'],release_growth),(m,e,zero_local,f['growth'])):
        p=packet(c.runoff.land,land); native=p['views']['M156']; old=deepcopy(land); nv=land['version']
        force=dict(world=native['world'],support=native['support'],version=nv,start=start,end=end,pin=p['pins']['M156'],rates=dict.fromkeys((k for k,_,_ in LINKS),0),soil_capacity=cap,energy=0,caps=deepcopy(f['caps']),local=deepcopy(local),growth=deepcopy(growth))
        r=bio_step(native,force,indexed=indexed); a=r['state']; q=sum(r['allocation'].values())*PACK['water']
        need(all(a['water'][k]==native['water'][k] for k in native['water'] if k!='soil') and a['water']['soil']==old['water']['soil']-q,'native water boundary')
        need(not any(r['residual'].values()),'native closure')
        land['water']['soil']=a['water']['soil'];land['biomass']={k:deepcopy(a[k]) for k in ('nutrient','carbon_pmol','other_ng','cohorts')};land.update(version=nv+1,tick=end)
        if q and land['column']['event'] is not None:
            land['column']['event']=None;terminated=True
        stages.append(dict(interval=(start,end,nv,nv+1),native_pin=p['pins']['M156'],forcing=force,receipt=r,after_pin=digest(land)))
    before=totals(c,s['state']);after=totals(c,current);residual={k:after[k]-before[k] for k in before};need(not any(residual.values()),'combined elemental and water closure')
    need(current['river']==prior['state']['state']['river'] and current['ocean']==prior['state']['state']['ocean'],'external stock mutation')
    blocked=any(any(x) for p in land['biomass']['nutrient'].values() for k,x in p.items() if k in LAND)
    final=dict(contact=deepcopy(c.identity),state=current)
    return dict(state=final,start_pin=digest(s),end_pin=digest(final),water_receipt=prior,biomass_stages=stages,stages=prior['stages']+[z['interval'] for z in stages],totals_before=before,totals_after=after,residual=residual,ponding_event_terminated=terminated,m160_land_np_reentry_blocked=blocked,scope='DECLARED_SYNTHETIC_STAGED_BIOMASS_NOT_ACTIVATED')
