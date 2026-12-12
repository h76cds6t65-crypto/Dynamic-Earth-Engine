"""M169: hypothetical surface-to-soil N/P interface, not runtime reentry."""
from copy import deepcopy
from src.m0 import digest
from src.natural import need,bounded
from src.local_domain_candidate import Contract,packet,project
from src.soil_aquifer_interface import step as column_step
from src.soil_nutrient_candidate import component
from src.solute_candidate import LAND,partition
from src.nutrient_biomass_candidate import PACK

BASIS='DECLARED_M142_ELEMENTAL_PARTITION_PMOL_PER_NG_ZERO_EXCESS_HEAT'
SCOPE='HYPOTHETICAL_LOCAL_INFILTRATION_ONLY_NOT_REENTRY_NOT_ACTIVATED'

def step(c,s,f,*,minimal=True):
    need(type(c) is Contract and type(f) is dict and set(f)=={'domain','version','start','end','pin','basis','deficit','caps'},'forcing schema')
    if minimal:
        views=project(c,s); pin=digest(s); npin=digest(views['M153'])
    else:
        p=packet(c,s);views=p['views'];pin=p['state_pin'];npin=p['pins']['M153']
    n,b=views['M153'],views['M156'];v,t=s['version'],s['tick'];e=bounded(f['end']);bounded(v+1)
    need(f['domain']==c.domain.identity and type(f['version']) is int and f['version']==v and type(f['start']) is int and f['start']==t and t<e and f['pin']==pin and f['basis']==BASIS,'domain/time/pin/basis')
    need(s['land']['heat']==0 and s['land']['tracer']==[0,0] and all(type(x) is int for x in s['land']['tracer']),'unsupported heat/tracer')
    g=n['config'][7];need(type(g) is list and len(g)==3 and type(g[0]) is int and g[0]==0,'unsupported Darcy')
    need(type(f['deficit']) is int,'explicit deficit required')
    need(type(f['caps']) is dict and set(f['caps'])=={'N','P'} and type(b['nutrient']) is dict and set(b['nutrient'])=={'N','P'},'element schema')
    for el in ('N','P'):
        pools=b['nutrient'][el];caps=f['caps'][el]
        need(type(pools) is dict and set(pools)==set(LAND)|{'sorbed','amendment'} and type(caps) is dict and set(caps)==set(LAND),'pool/cap schema')
        for k in LAND:
            row=pools[k];need(type(row) is list and len(row)==2,'phase row');d,z=map(bounded,row);bounded(d+z);bounded(caps[k]);need((d,z)==partition(d+z,b['water'][k],caps[k]),'start phase mismatch')
            if k in ('lake','groundwater'):need(d==z==0,'inactive placeholder')
        for k in ('sorbed','amendment'):bounded(pools[k])
    need(type(b['cohorts']) is dict and bool(b['cohorts']),'cohorts')
    for k,x in b['cohorts'].items():need(type(k) is str and bool(k),'cohort identity');bounded(x)
    count=bounded(sum(b['cohorts'].values()));bounded(b['carbon_pmol']);bounded(b['other_ng'])
    force=dict(support=n['support'],version=v,start=t,end=e,pin=npin,deficit=f['deficit'],recharge=0,pump=0)
    r=column_step(n,force);q=r['ponded']['accepted_ng'];after=r['state'];w=b['water'];wa=dict(w,surface=w['surface']-q,soil=w['soil']+q)
    need(after['stocks']==dict(n['stocks'],surface=wa['surface'],soil=wa['soil']) and r['receipt']['residual_ng']==0,'non-infiltration transfer')
    # M142 consumes accepted masses and after-water, not a fabricated flow rate.
    hyd=dict(accepted_ng=dict(infiltration=q,runoff=0,recharge=0),exchange=dict(after_ng=wa))
    out=deepcopy(s);out.update(version=v+1,tick=e);out['water'].update(after['stocks']);out['column'].update(event=deepcopy(after['event']),cumulative=after['cumulative'])
    receipts={};residual={'water_ng':sum(out['water'].values())-sum(s['water'].values())}
    for el in ('N','P'):
        pools=b['nutrient'][el];plant=bounded(count*PACK[el]);rr=component(hyd,w,t,e,{**pools,'plant':plant},f['caps'][el],dict(adsorb=0,uptake=0,desorb=0,amend=0))
        need(rr['after']['plant']==plant and rr['residual_pmol']==0,'native element closure')
        out['biomass']['nutrient'][el]={k:deepcopy(rr['after'][k]) for k in pools}
        residual[el+'_pmol']=sum(sum(rr['after'][k]) if k in LAND else rr['after'][k] for k in pools)-sum(sum(pools[k]) if k in LAND else pools[k] for k in pools)
        receipts[el]=rr
    need(not any(residual.values()),'combined closure')
    return dict(proposal=out,start_pin=pin,proposal_pin=digest(out),native_pin=npin,forcing=force,column_receipt=r,element_receipts=receipts,residual=residual,scope=SCOPE)
