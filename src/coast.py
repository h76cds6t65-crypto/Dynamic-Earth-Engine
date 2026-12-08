"""M1b prescribed boundary head, not a free-surface hydrodynamic solver."""
from src import natural as n
from src.m0 import digest
NS=n.NS
MASS_PER_MM=10**12
LOW,HIGH=-2000,5000

def fixture():
    e=n.fixture()['elevation']
    fields={}
    for k in sorted(e):
        for field,owner,unit,mutable in [('elevation_mm','GEO','mm',False),('sea_mask','MAP','bool',True),('water_ng','HYD','ng',True),('rain_rate_g_s','CLM','g/s',False)]:
            fields[f'{field}/{k}']={'owner':owner,'unit':unit,'mutable':mutable,'frame':'local-static'}
    for k in ('rain_in_ng','runoff_out_ng','sea_in_ng','sea_out_ng'):
        fields[k]={'owner':'HYD','unit':'ng','mutable':True,'frame':'local-static'}
    fields['sea_level_mm']={'owner':'CLM','unit':'mm','mutable':True,'frame':'local-static'}
    return dict(version='M1b-grid-v1',elevation=e,area_m2=1,density_kg_m3=1000,registry=fields,active_modules=['CLM:prescribed-boundary-v1','HYD:coast-routing-v1'],max_step_ns=NS)

def head(level,z): return (level-z)*MASS_PER_MM

def genesis():
    f=fixture(); sea=n.ocean_mask(f['elevation'],0)
    w={k:head(0,z) if k in sea else (100*NS if k=='r1c1' else 0) for k,z in f['elevation'].items()}
    return dict(config=f,config_hash=digest(f),sea_level_mm=0,sea=sea,water_ng=w,initial_ng=sum(w.values()),rain_in_ng=0,runoff_out_ng=0,sea_in_ng=0,sea_out_ng=0,solver_tick=0)

def verify(s,tick):
    f=fixture(); n.need(s['config']==f and s['config_hash']==digest(f),'coast config mismatch')
    n.need(s['solver_tick']==tick,'mandatory physics clock mismatch')
    level=s['sea_level_mm']; n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    e=f['elevation']; sea=n.ocean_mask(e,level); n.need(s['sea']==sea,'sea mask mismatch')
    w=s['water_ng']; n.need(set(w)==set(e),'coast field set')
    for k,v in w.items():
        n.bounded(v)
        if k in sea: n.need(v==head(level,e[k]),'ocean head mismatch')
    n.need(s['initial_ng']==genesis()['initial_ng'],'initial stock mismatch')
    ri,ro,si,so=(n.bounded(s[k]) for k in ('rain_in_ng','runoff_out_ng','sea_in_ng','sea_out_ng'))
    n.need(sum(w.values())==s['initial_ng']+ri+si-ro-so,'coast water conservation')

def change(s,tick,level):
    verify(s,tick); n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    old=s['sea_level_mm']; prev=set(s['sea']); e=s['config']['elevation']; sea=n.ocean_mask(e,level); w=s['water_ng']; ins=outs=0; changes=[]
    for k in sea:
        delta=head(level,e[k])-w[k]
        if delta>0: ins+=delta
        else: outs-=delta
        w[k]=n.bounded(w[k]+delta)
        if delta: changes.append({'cell':k,'delta_ng':delta})
    s['sea_in_ng']=n.bounded(s['sea_in_ng']+ins); s['sea_out_ng']=n.bounded(s['sea_out_ng']+outs)
    s['sea_level_mm']=level; s['sea']=sea; verify(s,tick)
    return dict(status='APPLIED',module='CLM:prescribed-boundary-v1',tick=tick,old_level_mm=old,level_mm=level,inundated=sorted(set(sea)-prev),disconnected=sorted(prev-set(sea)),sea_in_ng=ins,sea_out_ng=outs,adjustments=changes)

def step(s,start,end):
    verify(s,start); dt=end-start; n.need(type(dt) is int and 0<dt<=NS,'natural step bound')
    e=s['config']['elevation']; sea=set(s['sea']); w=s['water_ng']; land=sorted(set(w)-sea)
    after=dict(w); delta=dict.fromkeys(w,0); rain=10*dt; exported=0; moves=[]; rounded=0
    for k in land: after[k]=n.bounded(w[k]+rain)
    for k in land:
        dest=n.route(e,k)
        if dest is None: continue
        q,r=n.runoff(after[k],dt); rounded+=int(bool(r)); delta[k]-=q
        if dest in sea: exported+=q
        else: delta[dest]+=q
        if q: moves.append({'source':k,'destination':dest,'amount_ng':q})
    s['water_ng']={k:n.bounded(after[k]+delta[k]) for k in w}; s['rain_in_ng']=n.bounded(s['rain_in_ng']+rain*len(land)); s['runoff_out_ng']=n.bounded(s['runoff_out_ng']+exported); s['solver_tick']=end
    verify(s,end)
    return dict(status='APPLIED',module='HYD:coast-routing-v1',start=start,end=end,rain_ng=rain*len(land),runoff_out_ng=exported,transfers=moves,rounded_routes=rounded,stock_total_ng=sum(s['water_ng'].values()))
