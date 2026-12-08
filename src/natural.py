"""Bounded, deterministic M1a synthetic terrain/rain/runoff model.
Not a validated hydrodynamics, climate or ocean solver.
"""
from src.m0 import digest, Rejected, MAX
from collections import deque
NS=10**9
DEN=4*NS
SIZE=5
ELEVATIONS=((-1000,-1000,2000,3000,4000),(-1000,1000,2000,3000,4000),
            (3000,2000,-1000,2000,4000),(4000,3000,2000,3000,5000),(5000,4000,3000,4000,5000))

def need(condition,msg):
    if not condition: raise Rejected(msg)

def cell(r,c): return f'r{r}c{c}'
def neighbors(k):
    r,c=int(k[1]),int(k[3])
    return sorted(cell(a,b) for a,b in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)) if 0<=a<SIZE and 0<=b<SIZE)

def ocean_mask(elevation,level):
    seeds=[k for k in sorted(elevation) if elevation[k]<=level and (int(k[1]) in (0,SIZE-1) or int(k[3]) in (0,SIZE-1))]
    seen=set(seeds); q=deque(seeds)
    while q:
        for k in neighbors(q.popleft()):
            if k not in seen and elevation[k]<=level: seen.add(k); q.append(k)
    return sorted(seen)

def route(elevation,k):
    lower=[n for n in neighbors(k) if elevation[n]<elevation[k]]
    return min(lower,key=lambda n:(elevation[n],n)) if lower else None

def fixture():
    e={cell(r,c):ELEVATIONS[r][c] for r in range(SIZE) for c in range(SIZE)}
    sea=ocean_mask(e,0); land=sorted(set(e)-set(sea))
    registry={}
    for k in sorted(e):
        registry[f'elevation_mm/{k}']={'owner':'GEO','unit':'mm','type':'int','frame':'local-static','clock':'static','mutable':False}
        registry[f'sea_mask/{k}']={'owner':'MAP','unit':'bool','type':'bool','frame':'local-static','clock':'static','mutable':False}
    for k in land:
        registry[f'rain_rate_g_s/{k}']={'owner':'CLM','unit':'g/s','type':'int','frame':'local-static','clock':'static','mutable':False}
        registry[f'water_ng/{k}']={'owner':'HYD','unit':'ng','type':'int','frame':'local-static','clock':'world-ns','mutable':True}
    for k in ('rain_in_ng','ocean_out_ng'):
        registry[k]={'owner':'HYD','unit':'ng','type':'int','frame':'local-static','clock':'world-ns','mutable':True}
    return dict(version='M1a-grid-v1',size=SIZE,area_m2=1,sea_level_mm=0,elevation=e,sea=sea,
                routes={k:route(e,k) for k in land},rain_rate={k:10 for k in land},registry=registry,
                active_modules=['CLM:prescribed-rain-v1','HYD:linear-routing-v1'],max_step_ns=NS)

def genesis():
    f=fixture(); water={k:100*NS if k=='r1c1' else 0 for k in f['routes']}
    return dict(config=f,config_hash=digest(f),water_ng=water,rain_in_ng=0,ocean_out_ng=0,solver_tick=0)

def bounded(v):
    need(type(v) is int and 0<=v<=MAX,'natural quantity range'); return v

def verify(s,tick):
    f=fixture(); need(s['config']==f and s['config_hash']==digest(f),'natural registry/config mismatch')
    need(s['solver_tick']==tick,'mandatory physics clock mismatch')
    need(set(s['water_ng'])==set(f['routes']),'natural field set mismatch')
    for v in s['water_ng'].values(): bounded(v)
    ri,oo=bounded(s['rain_in_ng']),bounded(s['ocean_out_ng'])
    need(sum(s['water_ng'].values())==100*NS+ri-oo,'natural water conservation')

def runoff(stock,dt):
    bounded(stock); need(type(dt) is int and 0<dt<=NS,'natural step bound')
    return divmod(stock*dt,DEN)

def step(s,start,end):
    verify(s,start); dt=end-start
    need(type(dt) is int and 0<dt<=NS,'natural step bound')
    f=s['config']; sea=set(f['sea']); w=s['water_ng']; rain={k:f['rain_rate'][k]*dt for k in w}
    after={k:bounded(w[k]+rain[k]) for k in w}; delta={k:0 for k in w}; exported=0; transfers=[]; remainder=0; rounded=0
    for k in sorted(w):
        dest=f['routes'][k]
        if dest is None: continue
        q,r=runoff(after[k],dt); remainder+=r; rounded+=int(r!=0)
        delta[k]-=q
        if dest in sea: exported+=q
        else: delta[dest]+=q
        if q: transfers.append(dict(source=k,destination=dest,amount_ng=q,mode='ocean-export' if dest in sea else 'internal'))
    s['water_ng']={k:bounded(after[k]+delta[k]) for k in w}
    s['rain_in_ng']=bounded(s['rain_in_ng']+sum(rain.values())); s['ocean_out_ng']=bounded(s['ocean_out_ng']+exported); s['solver_tick']=end
    verify(s,end)
    return dict(status='APPLIED',module='HYD:linear-routing-v1',forcing='CLM:prescribed-rain-v1',config_hash=s['config_hash'],
                start=start,end=end,rain_ng=sum(rain.values()),ocean_export_ng=exported,transfers=transfers,
                rounded_routes=rounded,rounding_residue_numerator=remainder,rounding_residue_denominator=DEN,
                stock_total_ng=sum(s['water_ng'].values()))
