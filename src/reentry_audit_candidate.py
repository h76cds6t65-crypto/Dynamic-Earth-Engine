"""M170 read-only arithmetic and terminal-state diagnostic; never authorizes a transition."""
from fractions import Fraction
from src.m0 import digest
from src.natural import need
from src.solute_candidate import LAND,partition
from src.local_domain_candidate import project
from src.nutrient_biomass_candidate import PACK

SCOPE='TERMINAL_READ_ONLY_DIAGNOSTIC_NOT_REENTRY'
def deficit_range(area,depth,porosity,soil,*,integer=True):
    need(all(type(x) is int for x in (area,depth,porosity,soil)) and area>0 and depth>0 and 0<=porosity<=10**6,'deficit inputs')
    p=area*depth; cap=p*porosity//10**6;need(0<=soil<=cap,'soil capacity')
    d=cap-soil
    if integer:
        lo=(d*10**6+p-1)//p;hi=((d+1)*10**6+p-1)//p-1
    else:
        from math import ceil
        lo=ceil(Fraction(d*10**6,p));hi=ceil(Fraction((d+1)*10**6,p))-1
    lo=max(0,lo);hi=min(porosity,hi)
    return [lo,hi] if lo<=hi else None

def inspect(c,s,receipt,command):
    """Inputs must be independently verified by M166; this is not a receipt verifier."""
    l=s['state']['land'];project(c.runoff.land,l)
    need(receipt['terminal'] is True and receipt['after']==digest(s) and receipt['command_pin']==digest(command) and command['kind']=='biomass','terminal receipt binding')
    need((receipt['end_version'],receipt['end_tick'])==(l['version'],l['tick']),'clock mismatch')
    caps=command['forcing']['caps'];b=l['biomass'];w=l['water'];col=l['column'];area,depth,p=col['config'][:3];cap=area*depth*p//10**6
    phase_ok=True;land_np={};
    for el in ('N','P'):
        land_np[el]=sum(sum(b['nutrient'][el][k]) for k in LAND)
        for k in LAND:
            row=b['nutrient'][el][k];phase_ok &= tuple(row)==partition(sum(row),w.get(k,0),caps[el][k])
    event=col['event'];rng=deficit_range(area,depth,p,w['soil']);valid_event=event is not None and event[0]+event[1]==w['soil'] and event[0]+area*depth*event[2]//10**6==cap and event[1]<=col['cumulative']
    need(event is None or valid_event,'event identity')
    return dict(scope=SCOPE,authority=False,terminal=True,pin=digest(s),version=l['version'],tick=l['tick'],land_np_pmol=land_np,phase_matches_last_declared_caps=bool(phase_ok),future_cap_authority=False,plant_bound_water_ng=sum(b['cohorts'].values())*PACK['water'],cumulative_ng=col['cumulative'],event=event,event_deficit=event[2] if valid_event else None,new_event_deficit_range=rng if event is None else None,unknown_aquifer_river_ocean_np=True,second_cycle='BLOCKED')
