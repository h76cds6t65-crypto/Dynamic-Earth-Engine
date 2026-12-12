"""Isolated M142/M126 nutrient-limited fixed composition accounting, not ecology."""
from fractions import Fraction
from types import MappingProxyType
from src.m0 import digest
from src.natural import need, bounded
from src.ecology_resource_candidate import COMPOSITION
from src.water_cycle_candidate import step as water_step
from src.soil_nutrient_candidate import component
from src.solute_candidate import LAND, ADVECTION, partition
from src.catchment_exchange import exchange

MASS=MappingProxyType({'C':12,'N':14,'P':31})
PACK=MappingProxyType({'C':26250,'N':1500,'P':1000,'water':7*COMPOSITION['water_ng'], 'other':7*COMPOSITION['other_dry_ng']-31})
assert PACK['C']*12==7*COMPOSITION['carbon_ng']*1000
assert PACK['N']*14==7*COMPOSITION['nitrogen_ng']*1000
POOL_KEYS=set(LAND)|{'sorbed','amendment'}
LOCAL_REQUEST={'adsorb','desorb','amend'}
STATE_KEYS={'world','support','version','tick','water','nutrient','carbon_pmol','other_ng','cohorts'}

def mass_projection(pmol,el):
    bounded(pmol);need(el in MASS,'element');q,r=divmod(pmol*MASS[el],1000)
    return {'whole_ng':q,'remainder_1000_ng':r}

def total(s):
    n=sum(s['cohorts'].values())
    return {'C':s['carbon_pmol']+n*PACK['C'],**{el:sum(sum(v) if k in LAND else v for k,v in s['nutrient'][el].items())+n*PACK[el] for el in ('N','P')},'water':sum(s['water'].values())+n*PACK['water'],'other':s['other_ng']+n*PACK['other']}

def step(s,forcing,*,indexed=False):
    need(type(s) is dict and set(s)==STATE_KEYS,'state schema or duplicate plant stock')
    need(type(forcing) is dict and set(forcing)=={'world','support','version','start','end','pin','rates','soil_capacity','energy','caps','local','growth'},'forcing schema')
    for k in ('world','support'):need(type(s[k]) is str and 0<len(s[k])<=128 and forcing[k]==s[k],'world/support')
    version=bounded(s['version']);start=bounded(s['tick']);end=bounded(forcing['end']);bounded(version+1)
    need(type(forcing['version']) is int and forcing['version']==version and type(forcing['start']) is int and forcing['start']==start and start<end and forcing['pin']==digest(s),'stale pin/clock')
    cohorts=s['cohorts'];growth=forcing['growth'];need(type(cohorts) is dict and bool(cohorts) and type(growth) is dict and set(growth)==set(cohorts),'cohorts')
    for k,n in cohorts.items():
        need(type(k) is str and 0<len(k)<=128,'cohort id');bounded(n)
        req=growth[k];need(type(req) is dict and set(req)=={'request','capacity'},'growth request');bounded(req['request']);bounded(req['capacity'])
    n=sum(cohorts.values());bounded(n);bounded(s['carbon_pmol']);bounded(s['other_ng'])
    for name,obj in [('nutrient',s['nutrient']),('caps',forcing['caps']),('local',forcing['local'])]:need(type(obj) is dict and set(obj)=={'N','P'},name)
    w=s['water'];hydro=water_step(w,forcing['rates'],forcing['soil_capacity'],forcing['energy'],start,end)
    accepted=hydro['accepted_ng'];remaining={'water':w['soil']-accepted['recharge'],'C':s['carbon_pmol'],'other':s['other_ng']}
    pools={};local={}; caps=forcing['caps']
    # Validate both start nutrient pools before calculating the growth quota.
    for el in ('N','P'):
        p=s['nutrient'][el];cap=caps[el];r=forcing['local'][el]
        need(type(p) is dict and set(p)==POOL_KEYS,'nutrient schema or duplicate plant stock');need(type(cap) is dict and set(cap)==set(LAND),'caps');need(type(r) is dict and set(r)==LOCAL_REQUEST,'local requests')
        for v in (*cap.values(),*r.values()):bounded(v)
        for k in LAND:
            row=p[k];need(type(row) in (list,tuple) and len(row)==2,'partition');d,z=map(bounded,row);bounded(d+z);need((d,z)==partition(d+z,w[k],cap[k]),'start partition')
        for k in ('sorbed','amendment'):bounded(p[k])
        pools[el]={**p,'plant':bounded(n*PACK[el])};local[el]=dict(r)
        if indexed:
            transported=p['soil'][0]*accepted['recharge']//w['soil'] if w['soil'] else 0
        else:
            transported=sum(p[a][0]*accepted[l]//w[a] if w[a] else 0 for l,a,b in ADVECTION if a=='soil')
        avail=p['soil'][0]-transported;remaining[el]=avail-min(r['adsorb'],avail)
    allocation={}; after_cohorts={}
    for k in sorted(cohorts):
        req=growth[k];room=max(0,req['capacity']-cohorts[k]);g=min(req['request'],room,*(remaining[x]//v for x,v in PACK.items())) if cohorts[k] else 0
        allocation[k]=g;after_cohorts[k]=bounded(cohorts[k]+g)
        for x,v in PACK.items():remaining[x]-=g*v
    g=sum(allocation.values());hafter=dict(hydro['exchange']['after_ng']);hafter['soil']=bounded(hafter['soil']-g*PACK['water'])
    endp={};receipts={}
    for el in ('N','P'):
        r=component(hydro,w,start,end,pools[el],caps[el],{**local[el],'uptake':g*PACK[el]})
        need(r['after']['plant']==sum(after_cohorts.values())*PACK[el],'plant alias mismatch')
        receipts[el]=r
        endp[el]={k:list(partition(sum(r['after'][k]),hafter[k],caps[el][k])) if k in LAND else r['after'][k] for k in POOL_KEYS}
    after={**s,'version':version+1,'tick':end,'water':hafter,'nutrient':endp,'carbon_pmol':remaining['C'],'other_ng':remaining['other'],'cohorts':after_cohorts}
    before_t,after_t=total(s),total(after);need(before_t==after_t,'inventory closure')
    return {'state':after,'allocation':allocation,'hydrology_intermediate':hydro,'nutrient_intermediate_alias':receipts,'growth_group_composition':dict(PACK),'totals_before':before_t,'totals_after':after_t,'residual':{k:after_t[k]-before_t[k] for k in before_t},'element_mass_projection':{el:mass_projection(before_t[el],el) for el in MASS},'scope':'SYNTHETIC_NUTRIENT_LIMITED_NOT_ACTIVATED'}
