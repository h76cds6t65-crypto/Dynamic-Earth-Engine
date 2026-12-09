"""Bounded synthetic two-settlement economy; not agronomic or demographic calibration."""
from src import road_natural as hyd
from src.natural import need,bounded
from src.m0 import digest
from src import road_logistics as trade, health, demography as demo, road_land as land
CYCLE=250_000_000
WORK=100_000_000
WATER=2_000_000_000  # ng, 2 g
FOOD=1  # g dry grain per crop unit and per person per cycle
INTAKE='r2c2'
# fixed initial membership; named residents are a subset, not additional people.
SPEC={'A':(3,'alice','r2c2',12),'B':(4,'bob','r2c3',4)}

def genesis():
    c=dict(next_tick=CYCLE,cycles=0,villages={k:dict(population=p,named=[actor],plot=plot,grain_g=food,harvest_g=0,consumed_g=0,shortage_g=0,work_ns=0,irrigation_ng=0,health=health.initial(p),capacity_slots=0,loading_slots=0) for k,(p,actor,plot,food) in SPEC.items()})
    for v in c['villages'].values():demo.init(v)
    return c

def verify(c,n,tick,t,l):
    ls=land.summary(l,n['sea'])
    need(type(c['cycles']) is int and c['cycles']==tick//CYCLE and c['next_tick']==(c['cycles']+1)*CYCLE,'civil clock mismatch')
    need(set(c['villages'])==set(SPEC),'settlement registry')
    for k,(p,actor,plot,initial) in SPEC.items():
        v=c['villages'][k];need(v['named']==[actor] and len(v['named'])<=v['population'] and v['plot']==plot,'population/plot registry')
        for f in ('grain_g','harvest_g','consumed_g','shortage_g','work_ns','irrigation_ng','capacity_slots','loading_slots'):bounded(v[f])
        demo.verify(v,p,c['cycles']); d=v['demography']
        need(v['capacity_slots']<=d['adult_cycles']*(CYCLE//WORK) and v['work_ns']//WORK+v['loading_slots']+ls[k]['work_slots']<=v['capacity_slots'],'health labor ledger')
        completed=sum(r['seller']==k and r['depart'] is not None and r['depart']<c['cycles']*CYCLE for r in trade.rows(t))
        need(v['loading_slots']==completed,'loading ledger')
        need(v['grain_g']==initial+v['harvest_g']-v['consumed_g']+trade.net_grain(t,k),'grain ledger')
        need(v['consumed_g']+v['shortage_g']==d['person_cycles']*FOOD,'food demand ledger')
        need(v['work_ns']==v['harvest_g']*WORK//FOOD and v['work_ns']<=d['adult_cycles']*CYCLE,'labor ledger')
        need(v['irrigation_ng']==v['harvest_g']*WATER//FOOD,'irrigation recipe')
    need(sum(v['demography']['inbound'] for v in c['villages'].values())==sum(v['demography']['outbound'] for v in c['villages'].values()),'migration ledger')
    need(sum(v['irrigation_ng'] for v in c['villages'].values())==n['irrigation_out_ng'],'cross-domain water ledger')

def check_interval(c,start,end):
    need(c['next_tick']==(start//CYCLE+1)*CYCLE and start<end<=c['next_tick'],'split at civil boundary')

def allocate(demand,capacity):
    total=sum(demand.values());capacity=min(total,capacity)
    if not total:return dict.fromkeys(demand,0)
    result={k:capacity*v//total for k,v in demand.items()}
    for k in sorted(demand,key=lambda k:(-(capacity*demand[k]%total),k))[:capacity-sum(result.values())]:result[k]+=1
    return result

def _legacy_quote(n,tick):
    stock=n['water_ng'][INTAKE]
    return 0 if INTAKE in n['sea'] else max(0,stock-int(bool(n['suspended_ng'][INTAKE])))

def _legacy_withdraw(n,q,used):
    n['water_ng'][INTAKE]-=used;n['irrigation_out_ng']=bounded(n['irrigation_out_ng']+used)

def cycle(c,n,tick,t,l,*,owned=False,owned_land=False,partition=None):
    need(tick==c['next_tick'],'civil deadline')
    hyd.verify(n,tick)
    # prior civil tick verification; natural time has already advanced to deadline.
    verify(c,n,tick-1,t,l)
    sea=set(n['sea'])
    if owned:
        from src import hyd_irrigation as irrigation
        q=irrigation.quote(n,tick);available=q.available
    else:q=available=_legacy_quote(n,tick)
    caps={k:health.capacity(v['health']) for k,v in c['villages'].items()}
    loads={k:trade.jobs(t,k,tick-CYCLE) for k in c['villages']}
    for k,v in c['villages'].items():need(loads[k]<=health.named_capacity(v['health']),'health named labor')
    land_before=land.summary(l,sea)
    budget={k:caps[k]-loads[k] for k in caps}
    if owned_land:left,projects=land.progress_owned(l,n,budget,tick)
    else:left,projects=land.progress(l,sea,budget,tick)
    demand={k:min(left[k],land_before[k]['farm_slots']) for k in caps}
    shares=allocate(demand,available//WATER);used=sum(shares.values())*WATER
    if owned:irrigation.withdraw(n,q,used)
    else:_legacy_withdraw(n,q,used)
    rows={}
    if partition is None:
        for k,v in c['villages'].items():
            harvested=shares[k]*FOOD;required=v['population']*FOOD;served=min(required,v['grain_g']+harvested-trade.reserved_grain(t,k))
            v['grain_g']+=harvested-served;v['harvest_g']+=harvested;v['consumed_g']+=served;v['shortage_g']+=required-served;v['work_ns']+=shares[k]*WORK;v['irrigation_ng']+=shares[k]*WATER
            prior_health=demo.distribution(v);v['demography']['person_cycles']=bounded(v['demography']['person_cycles']+v['population']);v['demography']['adult_cycles']=bounded(v['demography']['adult_cycles']+demo.adults(v));v['health'],v['dependents'],named_fed=demo.feed(v,served,c['cycles']);v['capacity_slots']+=caps[k];v['loading_slots']+=loads[k]
            rows[k]=dict(health_before=prior_health,health_after=demo.distribution(v),named_fed=named_fed,capacity_slots=caps[k],loading_slots=loads[k],harvest_g=harvested,consumed_g=served,shortage_g=required-served,work_ns=shares[k]*WORK,irrigation_ng=shares[k]*WATER,plot_flooded=v['plot'] in sea)
    else:
        from src import civil_partition
        updates,rows=civil_partition.propose(c['villages'],shares,caps,loads,
            {k:trade.reserved_grain(t,k) for k in caps},frozenset(sea),c['cycles'],partition)
        c['villages'].update(updates)
    c['cycles']+=1;c['next_tick']+=CYCLE
    hyd.verify(n,tick);verify(c,n,tick,t,l)
    return dict(status='APPLIED',module='C01/C03/C04/C05/C06:demography-cycle-v1',tick=tick,water_sink_ng=used,dry_biomass_source_g=sum(shares.values())*FOOD,food_sink_g=sum(x['consumed_g'] for x in rows.values()),intake_flooded=INTAKE in sea,construction=projects,villages=rows,state_hash=digest(c))
