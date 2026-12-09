"""M2a isolated copy of morphology_rate with explicit irrigation sink ledger."""
from copy import deepcopy
from functools import lru_cache, partial
from src import natural as n, adaptive as old, rate_sediment
from src.spatial import NS,LOW,HIGH,cached_geometry,geometry,ocean_mask,initial_water,reconcile
from src.m0 import digest

def fixture(factor):
    n.need(type(factor) is int and factor in (1,2,4),'fixture factor')
    size=5*factor;side=1000//factor;g=cached_geometry(size,size,side)
    e={f'r{r}c{c}':n.ELEVATIONS[r//factor][c//factor] for r in range(size) for c in range(size)}
    reg={}
    for k in e:
        for name,owner,unit,mutable in [('elevation_mm','GEO','mm',True),('bed_solid_ng','GEO','ng',True),('sea_mask','MAP','bool',True),('water_ng','HYD','ng',True),('suspended_ng','HYD','ng',True),('rain_rate_ng_m2_s','CLM','ng/m2/s',False)]:
            reg[f'{name}/{k}']=dict(owner=owner,unit=unit,mutable=mutable,frame='local-static')
    for name in ('rain_in_ng','sea_in_ng','sea_out_ng','sediment_out_ng','irrigation_out_ng'):
        reg[name]=dict(owner='HYD',unit='ng',mutable=True,frame='local-static')
    reg['sea_level_mm']=dict(owner='CLM',unit='mm',mutable=True,frame='local-static')
    return dict(version='M2a-rate-v1',factor=factor,rows=size,cols=size,side_mm=side,area_mm2=side**2,max_step_ns=g[-1],elevation=e,registry=reg,water_density_kg_m3=1000,solid_density_kg_m3=1600,initial_thickness_mm=500,rain_rate_ng_m2_s=10*NS,conductance_denominator_s=8,erosion_per_m_den=10,settling_mm_s=10,active_modules=['CLM:prescribed-boundary-v1','HYD:uniform-head-v1','GEO:dimensioned-rate-v1'])

def genesis(factor=2):
    f=fixture(factor);g=cached_geometry(f['rows'],f['cols'],f['side_mm']);e=f['elevation'];sea=ocean_mask(e,0,g);w=initial_water(f,g,sea);solid=g[-2]*8//5;bed=dict.fromkeys(e,500*solid)
    return dict(config=f,config_hash=digest(f),elevation_mm=dict(e),sea_level_mm=0,sea=sea,water_ng=w,initial_ng=sum(w.values()),rain_in_ng=0,sea_in_ng=0,sea_out_ng=0,sediment_out_ng=0,irrigation_out_ng=0,bed_solid_ng=bed,suspended_ng=dict.fromkeys(e,0),initial_solid_ng=sum(bed.values()),solver_tick=0)

@lru_cache(maxsize=3)
def _expected(factor):
    f=fixture(factor);return f,digest(f)

def verified_geometry(s,*,cached=True):
    f=s['config']; factor=f['factor'];n.need(type(factor) is int and factor in (1,2,4),'fixture factor');expected,h=_expected(factor) if cached else (lambda q:(q,digest(q)))(fixture(factor));n.need(f==expected and s['config_hash']==h,'spatial config mismatch')
    return cached_geometry(f['rows'],f['cols'],f['side_mm'])

def elevations(s,g):
    base=s['config']['elevation'];bed=s['bed_solid_ng'];solid=g[-2]*8//5
    n.need(set(base)==set(bed),'bed fields');return {k:z-500+n.bounded(bed[k])//solid for k,z in base.items()}

def verify(s,tick,*,cached=True):
    g=verified_geometry(s,cached=cached);f=s['config'];n.need(s['solver_tick']==tick,'mandatory physics clock mismatch')
    e=elevations(s,g);n.need(e==s['elevation_mm'],'bed mass/height mismatch');level=s['sea_level_mm'];n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    sea=ocean_mask(e,level,g);n.need(sea==s['sea'],'sea mask mismatch');w=s['water_ng'];sus=s['suspended_ng'];n.need(set(w)==set(sus)==set(e),'stock fields')
    for k in w:
        n.bounded(w[k]);n.bounded(sus[k]);n.need(k not in sea or (w[k]==(level-e[k])*g[-2] and not sus[k]),'ocean head/sediment');n.need(w[k] or not sus[k],'dry suspension')
    n.need(s['initial_ng']==sum(initial_water(f,g,ocean_mask(f['elevation'],0,g)).values()),'initial water mismatch')
    ri,si,so,out=(n.bounded(s[k]) for k in ('rain_in_ng','sea_in_ng','sea_out_ng','sediment_out_ng'))
    n.need(sum(w.values())==s['initial_ng']+ri+si-so-n.bounded(s['irrigation_out_ng']),'water conservation')
    n.need(s['initial_solid_ng']==len(e)*500*g[-2]*8//5 and sum(s['bed_solid_ng'].values())+sum(sus.values())+out==s['initial_solid_ng'],'solid conservation')
    return g

def _reconcile(s,level,g,owned):
    if owned:
        from src.coast_owners import reconcile as owned_reconcile
        return owned_reconcile(s,level,g)
    return reconcile(s,level,g)

def change(s,tick,level,*,owned_coast=False):
    g=verify(s,tick);n.need(type(level) is int and LOW<=level<=HIGH,'sea level range');x=deepcopy(s);r=_reconcile(x,level,g,owned_coast);verify(x,tick);s.clear();s.update(x);return dict(status='APPLIED',module='CLM:prescribed-boundary-v1',tick=tick,level_mm=level,**r)

def fixed_step(s,start,end,*,cached=True,paved=frozenset(),owned_coast=False,owned_step=False,partition=None):
    from src.partition_reference import policy, relax as partition_relax
    partition=policy(partition)
    n.need(partition is None or owned_step,'partition requires owned step')
    face_solver=relax if partition is None else partial(partition_relax,partitions=partition[0],workers=partition[1])
    g=verify(s,start,cached=cached);f=s['config'];dt=end-start;n.need(type(dt) is int and 0<dt<=g[-1],'spatial step cap');x=deepcopy(s);land=set(x['water_ng'])-set(x['sea'])
    if owned_step:
        from src.step_owners import publish
        rain_total,rounding_total,rounded,moves,r=publish(x,start,end,g,face_solver,elevations,paved=paved,cached=cached)
    else:
        rain,rem=divmod(10*dt*f['area_mm2'],10**6);before={k:n.bounded(v+(rain if k in land else 0)) for k,v in x['water_ng'].items()}
        w,ins,outs,moves,rounded=relax(x['elevation_mm'],before,x['sea'],dt,f['rows'],f['cols'],f['side_mm'],paved=paved)
        bed,sus,r=rate_sediment.transport(x['bed_solid_ng'],x['suspended_ng'],before,w,moves,x['sea'],side_mm=f['side_mm'],dt_ns=dt,faces=g[2]);x.update(water_ng=w,bed_solid_ng=bed,suspended_ng=sus,solver_tick=end)
        x['elevation_mm']=elevations(x,g)
        for k,v in [('rain_in_ng',rain*len(land)),('sea_in_ng',ins),('sea_out_ng',outs),('sediment_out_ng',r['sediment_out_ng'])]:x[k]=n.bounded(x[k]+v)
        rain_total=rain*len(land);rounding_total=rem*len(land)
    coast=_reconcile(x,x['sea_level_mm'],g,owned_coast);verify(x,end,cached=cached);s.clear();s.update(x)
    return dict(status='APPLIED',module='GEO:dimensioned-rate-v1',start=start,end=end,rain_ng=rain_total,rain_rounding_numerator=rounding_total,rain_rounding_denominator=10**6,rounded_faces=rounded,transfers=moves,coast_reconciliation=coast,**r)

def step(s,start,end,*,paved=frozenset(),owned_coast=False,owned_step=False,partition=None):
    from src.partition_reference import policy
    partition=policy(partition)
    n.need(partition is None or owned_step,'partition requires owned step')
    g=verify(s,start);n.need(type(end-start) is int and 0<end-start<=g[-1],'spatial step cap');factor=s['config']['factor'];trials=0;accepted=[]
    def solve(x,a,b,depth,coarse=None):
        nonlocal trials
        trials+=1;n.need(trials<=old.POLICY['max_trials'],'adaptive trial budget');mid=(a+b)//2;n.need(a<mid<b,'adaptive minimum interval')
        if coarse is None:coarse=deepcopy(x);fixed_step(coarse,a,b,paved=paved,owned_coast=owned_coast,owned_step=owned_step,partition=partition)
        fine=deepcopy(x);r1=fixed_step(fine,a,mid,paved=paved,owned_coast=owned_coast,owned_step=owned_step,partition=partition);first=deepcopy(fine);r2=fixed_step(fine,mid,b,paved=paved,owned_coast=owned_coast,owned_step=owned_step,partition=partition);err=old.indicator(coarse,fine)
        if err['topology_equal'] and all(err[k]<=old.POLICY[k]//factor**2 for k in ('water_ng','suspended_ng','bed_ng')) and all(err[k]<=old.POLICY[k] for k in ('export_ng','bed_mm')):
            accepted.append(dict(start=a,end=b,indicator=err,substeps=[r1,r2]));return fine
        n.need(depth<old.POLICY['max_depth'],'adaptive tolerance unresolved');left=solve(x,a,mid,depth+1,first);return solve(left,mid,b,depth+1)
    result=solve(s,start,end,0);verify(result,end);s.clear();s.update(result)
    return dict(status='APPLIED',module='M1e-rate-adaptive-v1',start=start,end=end,trials=trials,accepted=accepted,state_hash=digest(s),map_paved_cells=sorted(paved))

def relax(e,w,sea,dt,rows,cols,side_mm,*,cached=True,paved=frozenset()):
    g=(cached_geometry if cached else geometry)(rows,cols,side_mm)
    cells,_,faces,_,mass,cap=g
    n.need(type(dt) is int and 0<dt<=cap,'spatial step cap')
    n.need(set(e)==set(w)==set(cells) and set(sea)<=set(w),'grid fields');n.need(type(paved) is frozenset and paved<=set(cells),'MAP paved cells')
    n.need(all(type(z) is int for z in e.values()),'bed units')
    for v in w.values():n.bounded(v)
    sea=set(sea);head={k:e[k]*mass+w[k] for k in cells};delta=dict.fromkeys(cells,0);ins=outs=rounded=0;moves=[]
    for a,b in faces:
        if (a in sea and b in sea) or head[a]==head[b]:continue
        d,r=(a,b) if head[a]>head[b] else (b,a)
        avail=max(0,head[d]-max(e[d],e[r])*mass)
        q,rem=divmod(min(head[d]-head[r],avail)*dt,8*cap*(2 if a in paved or b in paved else 1));rounded+=bool(rem)
        if not q:continue
        if d in sea:ins+=q
        else:delta[d]-=q
        if r in sea:outs+=q
        else:delta[r]+=q
        moves.append(dict(source=d,destination=r,amount_ng=q,mode='sea-in' if d in sea else 'sea-out' if r in sea else 'internal'))
    result={k:n.bounded(w[k]+delta[k]) for k in cells}
    n.need(sum(result.values())==sum(w.values())+ins-outs,'face balance')
    return result,ins,outs,moves,rounded
