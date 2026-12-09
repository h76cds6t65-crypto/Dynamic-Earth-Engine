"""Bounded trusted-host CIV deadline transaction; not independent science."""
from copy import deepcopy
from src import road_villages as v, road_land as land, road_logistics as trade, health, demography as demo, hyd_irrigation as hyd
from src.m0 import canonical, digest
from src.natural import need, bounded


def expected(c,n,tick,t,l,*,full=True):
    """Assemble allowed mutation and receipt, sharing declared owner kernels."""
    q=hyd.quote(n,tick)
    ec=deepcopy(c); el=deepcopy(l)
    # Only the intake map and sink are changed; no mutable kernel sees shared n.
    en=deepcopy(n) if full else dict(n,water_ng=dict(n['water_ng']))
    sea=set(n['sea']); caps={k:health.capacity(row['health']) for k,row in c['villages'].items()}
    loads={k:trade.jobs(t,k,tick-v.CYCLE) for k in caps}
    before=land.summary(l,sea)
    left,projects=land.progress(el,sea,{k:caps[k]-loads[k] for k in caps},tick)
    shares=v.allocate({k:min(left[k],before[k]['farm_slots']) for k in caps},q.available//v.WATER)
    used=sum(shares.values())*v.WATER
    en['water_ng'][v.INTAKE]=bounded(q.stock-used);en['irrigation_out_ng']=bounded(q.sink+used)
    rows={}
    for k,old in c['villages'].items():
        row=ec['villages'][k]; harvested=shares[k]*v.FOOD; required=old['population']*v.FOOD
        served=min(required,old['grain_g']+harvested-trade.reserved_grain(t,k))
        increments={'grain_g':harvested-served,'harvest_g':harvested,'consumed_g':served,'shortage_g':required-served,'work_ns':shares[k]*v.WORK,'irrigation_ng':shares[k]*v.WATER,'capacity_slots':caps[k],'loading_slots':loads[k]}
        for f,delta in increments.items():row[f]=bounded(old[f]+delta)
        row['demography']['person_cycles']=bounded(old['demography']['person_cycles']+old['population'])
        row['demography']['adult_cycles']=bounded(old['demography']['adult_cycles']+demo.adults(old))
        # Feeding uses the same cohort model; tests compare with expanded reference.
        row['health'],row['dependents'],fed=demo.feed(old,served,c['cycles'])
        rows[k]=dict(health_before=demo.distribution(old),health_after=demo.distribution(row),named_fed=fed,capacity_slots=caps[k],loading_slots=loads[k],harvest_g=harvested,consumed_g=served,shortage_g=required-served,work_ns=shares[k]*v.WORK,irrigation_ng=shares[k]*v.WATER,plot_flooded=old['plot'] in sea)
    ec['cycles']=c['cycles']+1;ec['next_tick']=c['next_tick']+v.CYCLE
    receipt=dict(status='APPLIED',module='C01/C03/C04/C05/C06:demography-cycle-v1',tick=tick,water_sink_ng=used,dry_biomass_source_g=sum(shares.values())*v.FOOD,food_sink_g=sum(x['consumed_g'] for x in rows.values()),intake_flooded=v.INTAKE in sea,construction=projects,villages=rows,state_hash=digest(ec))
    return (ec,en,t,el),receipt


def publish(c,n,tick,t,l,*,full=False,partition=None):
    need(type(tick) is int and tick==c['next_tick'],'CIV deadline')
    staged=deepcopy((c,n,t,l))
    sc,sn,st,sl=staged
    got=v.cycle(sc,sn,tick,st,sl,owned=True,owned_land=True,partition=partition)
    ref,receipt=expected(c,n,tick,t,l,full=full)
    need(canonical(staged)==canonical(ref) and canonical(got)==canonical(receipt),'CIV cycle publication mismatch')
    # The complete reference comparison has excluded writes to other domains.
    c.update(sc); n['water_ng']=sn['water_ng']; n['irrigation_out_ng']=sn['irrigation_out_ng']; l['projects']=sl['projects']
    return got
