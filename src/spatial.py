"""Uniform square-grid reference, conservative linear head diffusion, not calibrated hydrology."""
from collections import deque
from copy import deepcopy
from functools import lru_cache
from src import natural as n, sediment as sediment, adaptive as old
from src.m0 import digest
NS=n.NS
LOW,HIGH=sediment.LOW,sediment.HIGH

def validate_geometry(rows,cols,side_mm):
    n.need(type(rows) is int and type(cols) is int and 1<=rows<=64 and 1<=cols<=64,'grid extent')
    n.need(type(side_mm) is int and side_mm in (250,500,1000),'grid side')

def geometry(rows,cols,side_mm):
    validate_geometry(rows,cols,side_mm)
    cells=tuple(f'r{r}c{c}' for r in range(rows) for c in range(cols))
    boundary=[]; faces=[]; adjacent={k:[] for k in cells}
    for r in range(rows):
        for c in range(cols):
            k=cells[r*cols+c]
            if r in (0,rows-1) or c in (0,cols-1):boundary.append(k)
            for rr,cc in ((r+1,c),(r,c+1)):
                if rr<rows and cc<cols:
                    j=cells[rr*cols+cc];faces.append(tuple(sorted((k,j))));adjacent[k].append(j);adjacent[j].append(k)
    return (cells,tuple(sorted(boundary)),tuple(sorted(faces)),tuple((k,tuple(sorted(adjacent[k]))) for k in cells),side_mm**2*10**6,NS*side_mm**2//10**6)

@lru_cache(maxsize=32)
def _geometry_cache(rows,cols,side_mm):return geometry(rows,cols,side_mm)

def cached_geometry(rows,cols,side_mm):
    validate_geometry(rows,cols,side_mm)
    return _geometry_cache(rows,cols,side_mm)

def ocean_mask(e,level,g):
    cells,boundary,_,adjacent,_,_=g
    n.need(set(e)==set(cells),'grid elevation fields')
    adj=dict(adjacent);seen={k for k in boundary if e[k]<=level};q=deque(sorted(seen))
    while q:
        for k in adj[q.popleft()]:
            if k not in seen and e[k]<=level:seen.add(k);q.append(k)
    return sorted(seen)

def relax(e,w,sea,dt,rows,cols,side_mm,*,cached=True):
    g=(cached_geometry if cached else geometry)(rows,cols,side_mm)
    cells,_,faces,_,mass,cap=g
    n.need(type(dt) is int and 0<dt<=cap,'spatial step cap')
    n.need(set(e)==set(w)==set(cells) and set(sea)<=set(w),'grid fields')
    n.need(all(type(z) is int for z in e.values()),'bed units')
    for v in w.values():n.bounded(v)
    sea=set(sea);head={k:e[k]*mass+w[k] for k in cells};delta=dict.fromkeys(cells,0);ins=outs=rounded=0;moves=[]
    for a,b in faces:
        if (a in sea and b in sea) or head[a]==head[b]:continue
        d,r=(a,b) if head[a]>head[b] else (b,a)
        avail=max(0,head[d]-max(e[d],e[r])*mass)
        q,rem=divmod(min(head[d]-head[r],avail)*dt,8*cap);rounded+=bool(rem)
        if not q:continue
        if d in sea:ins+=q
        else:delta[d]-=q
        if r in sea:outs+=q
        else:delta[r]+=q
        moves.append(dict(source=d,destination=r,amount_ng=q,mode='sea-in' if d in sea else 'sea-out' if r in sea else 'internal'))
    result={k:n.bounded(w[k]+delta[k]) for k in cells}
    n.need(sum(result.values())==sum(w.values())+ins-outs,'face balance')
    return result,ins,outs,moves,rounded

def fixture(factor):
    n.need(type(factor) is int and factor in (1,2,4),'fixture factor')
    size=5*factor;side=1000//factor;g=cached_geometry(size,size,side)
    e={f'r{r}c{c}':n.ELEVATIONS[r//factor][c//factor] for r in range(size) for c in range(size)}
    reg={}
    for k in e:
        for name,owner,unit,mutable in [('elevation_mm','GEO','mm',True),('bed_solid_ng','GEO','ng',True),('sea_mask','MAP','bool',True),('water_ng','HYD','ng',True),('suspended_ng','HYD','ng',True),('rain_rate_ng_m2_s','CLM','ng/m2/s',False)]:
            reg[f'{name}/{k}']=dict(owner=owner,unit=unit,mutable=mutable,frame='local-static')
    for name in ('rain_in_ng','sea_in_ng','sea_out_ng','sediment_out_ng'):
        reg[name]=dict(owner='HYD',unit='ng',mutable=True,frame='local-static')
    reg['sea_level_mm']=dict(owner='CLM',unit='mm',mutable=True,frame='local-static')
    return dict(version='M1e-spatial-v1',factor=factor,rows=size,cols=size,side_mm=side,area_mm2=side**2,max_step_ns=g[-1],elevation=e,registry=reg,water_density_kg_m3=1000,solid_density_kg_m3=1600,initial_thickness_mm=500,rain_rate_ng_m2_s=10*NS,conductance_denominator_s=8,active_modules=['CLM:prescribed-boundary-v1','HYD:uniform-head-v1','GEO:synthetic-sediment-v1'])

def initial_water(f,g,sea):
    factor=f['factor'];mass=g[-2]
    return {f'r{r}c{c}':(-f['elevation'][f'r{r}c{c}']*mass if f'r{r}c{c}' in sea else 100*NS//factor**2 if r//factor==1 and c//factor==1 else 0) for r in range(f['rows']) for c in range(f['cols'])}

def genesis(factor=2):
    f=fixture(factor);g=cached_geometry(f['rows'],f['cols'],f['side_mm']);e=f['elevation'];sea=ocean_mask(e,0,g);w=initial_water(f,g,sea);solid=g[-2]*8//5;bed=dict.fromkeys(e,500*solid)
    return dict(config=f,config_hash=digest(f),elevation_mm=dict(e),sea_level_mm=0,sea=sea,water_ng=w,initial_ng=sum(w.values()),rain_in_ng=0,sea_in_ng=0,sea_out_ng=0,sediment_out_ng=0,bed_solid_ng=bed,suspended_ng=dict.fromkeys(e,0),initial_solid_ng=sum(bed.values()),solver_tick=0)

def verified_geometry(s):
    f=s['config']; expected=fixture(f['factor']);n.need(f==expected and s['config_hash']==digest(expected),'spatial config mismatch')
    return cached_geometry(f['rows'],f['cols'],f['side_mm'])

def elevations(s,g):
    base=s['config']['elevation'];bed=s['bed_solid_ng'];solid=g[-2]*8//5
    n.need(set(base)==set(bed),'bed fields');return {k:z-500+n.bounded(bed[k])//solid for k,z in base.items()}

def verify(s,tick):
    g=verified_geometry(s);f=s['config'];n.need(s['solver_tick']==tick,'mandatory physics clock mismatch')
    e=elevations(s,g);n.need(e==s['elevation_mm'],'bed mass/height mismatch');level=s['sea_level_mm'];n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    sea=ocean_mask(e,level,g);n.need(sea==s['sea'],'sea mask mismatch');w=s['water_ng'];sus=s['suspended_ng'];n.need(set(w)==set(sus)==set(e),'stock fields')
    for k in w:
        n.bounded(w[k]);n.bounded(sus[k]);n.need(k not in sea or (w[k]==(level-e[k])*g[-2] and not sus[k]),'ocean head/sediment');n.need(w[k] or not sus[k],'dry suspension')
    n.need(s['initial_ng']==sum(initial_water(f,g,ocean_mask(f['elevation'],0,g)).values()),'initial water mismatch')
    ri,si,so,out=(n.bounded(s[k]) for k in ('rain_in_ng','sea_in_ng','sea_out_ng','sediment_out_ng'))
    n.need(sum(w.values())==s['initial_ng']+ri+si-so,'water conservation')
    n.need(s['initial_solid_ng']==len(e)*500*g[-2]*8//5 and sum(s['bed_solid_ng'].values())+sum(sus.values())+out==s['initial_solid_ng'],'solid conservation')
    return g

def reconcile(s,level,g):
    old=set(s['sea']);sea=ocean_mask(s['elevation_mm'],level,g);ins=outs=solid=0
    for k in sea:
        target=(level-s['elevation_mm'][k])*g[-2];d=target-s['water_ng'][k]
        ins+=max(0,d);outs+=max(0,-d);s['water_ng'][k]=n.bounded(target);solid+=s['suspended_ng'][k];s['suspended_ng'][k]=0
    for k,v in [('sea_in_ng',ins),('sea_out_ng',outs),('sediment_out_ng',solid)]:s[k]=n.bounded(s[k]+v)
    s['sea']=sea;s['sea_level_mm']=level
    return dict(inundated=sorted(set(sea)-old),disconnected=sorted(old-set(sea)),sea_in_ng=ins,sea_out_ng=outs,sediment_out_ng=solid)

def change(s,tick,level):
    g=verify(s,tick);n.need(type(level) is int and LOW<=level<=HIGH,'sea level range');x=deepcopy(s);r=reconcile(x,level,g);verify(x,tick);s.clear();s.update(x);return dict(status='APPLIED',module='CLM:prescribed-boundary-v1',tick=tick,level_mm=level,**r)

def fixed_step(s,start,end):
    g=verify(s,start);f=s['config'];dt=end-start;n.need(type(dt) is int and 0<dt<=g[-1],'spatial step cap');x=deepcopy(s);land=set(x['water_ng'])-set(x['sea'])
    rain,rem=divmod(10*dt*f['area_mm2'],10**6);before={k:n.bounded(v+(rain if k in land else 0)) for k,v in x['water_ng'].items()}
    w,ins,outs,moves,rounded=relax(x['elevation_mm'],before,x['sea'],dt,f['rows'],f['cols'],f['side_mm'])
    bed,sus,r=sediment.transport(x['bed_solid_ng'],x['suspended_ng'],before,w,moves,x['sea']);x.update(water_ng=w,bed_solid_ng=bed,suspended_ng=sus,solver_tick=end)
    x['elevation_mm']=elevations(x,g)
    for k,v in [('rain_in_ng',rain*len(land)),('sea_in_ng',ins),('sea_out_ng',outs),('sediment_out_ng',r['sediment_out_ng'])]:x[k]=n.bounded(x[k]+v)
    coast=reconcile(x,x['sea_level_mm'],g);verify(x,end);s.clear();s.update(x)
    return dict(status='APPLIED',module='GEO:uniform-morphodynamics-v1',start=start,end=end,rain_ng=rain*len(land),rain_rounding_numerator=rem*len(land),rain_rounding_denominator=10**6,rounded_faces=rounded,transfers=moves,coast_reconciliation=coast,**r)

def step(s,start,end):
    g=verify(s,start);n.need(type(end-start) is int and 0<end-start<=g[-1],'spatial step cap');factor=s['config']['factor'];trials=0;accepted=[]
    def solve(x,a,b,depth,coarse=None):
        nonlocal trials
        trials+=1;n.need(trials<=old.POLICY['max_trials'],'adaptive trial budget');mid=(a+b)//2;n.need(a<mid<b,'adaptive minimum interval')
        if coarse is None:coarse=deepcopy(x);fixed_step(coarse,a,b)
        fine=deepcopy(x);r1=fixed_step(fine,a,mid);first=deepcopy(fine);r2=fixed_step(fine,mid,b);err=old.indicator(coarse,fine)
        if err['topology_equal'] and all(err[k]<=old.POLICY[k]//factor**2 for k in ('water_ng','suspended_ng','bed_ng')) and all(err[k]<=old.POLICY[k] for k in ('export_ng','bed_mm')):
            accepted.append(dict(start=a,end=b,indicator=err,substeps=[r1,r2]));return fine
        n.need(depth<old.POLICY['max_depth'],'adaptive tolerance unresolved');left=solve(x,a,mid,depth+1,first);return solve(left,mid,b,depth+1)
    result=solve(s,start,end,0);verify(result,end);s.clear();s.update(result)
    return dict(status='APPLIED',module='M1e-spatial-adaptive-v1',start=start,end=end,trials=trials,accepted=accepted,state_hash=digest(s))
