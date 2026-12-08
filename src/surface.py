"""M1c conservative surface-head diffusion on a fixed synthetic grid.
No momentum, hydraulic calibration, infiltration or evaporation.
"""
from src import coast as c, natural as n
from src.m0 import digest
NS=c.NS
MASS_PER_MM=c.MASS_PER_MM
DEN=8*NS
LOW,HIGH=c.LOW,c.HIGH

def fixture():
    f=c.fixture()
    f.update(version='M1c-grid-v1',active_modules=['CLM:prescribed-boundary-v1','HYD:surface-relaxation-v1'],conductance_denominator_s=8)
    return f

def genesis():
    s=c.genesis(); f=fixture(); s['config']=f; s['config_hash']=digest(f); return s

def verify(s,tick):
    f=fixture(); n.need(s['config']==f and s['config_hash']==digest(f),'surface config mismatch')
    n.need(s['solver_tick']==tick,'mandatory physics clock mismatch')
    level=s['sea_level_mm']; n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    e=f['elevation']; sea=n.ocean_mask(e,level); n.need(s['sea']==sea,'sea mask mismatch')
    w=s['water_ng']; n.need(set(w)==set(e),'surface field set')
    for k,v in w.items():
        n.bounded(v)
        if k in sea: n.need(v==c.head(level,e[k]),'ocean head mismatch')
    n.need(s['initial_ng']==genesis()['initial_ng'],'initial stock mismatch')
    ri,ro,si,so=(n.bounded(s[k]) for k in ('rain_in_ng','runoff_out_ng','sea_in_ng','sea_out_ng'))
    n.need(sum(w.values())==s['initial_ng']+ri+si-ro-so,'surface water conservation')

def change(s,tick,level):
    verify(s,tick); n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    old=s['sea_level_mm']; prev=set(s['sea']); e=s['config']['elevation']; sea=n.ocean_mask(e,level); w=s['water_ng']; ins=outs=0; changes=[]
    for k in sea:
        delta=c.head(level,e[k])-w[k]
        if delta>0: ins+=delta
        else: outs-=delta
        w[k]=n.bounded(w[k]+delta)
        if delta: changes.append({'cell':k,'delta_ng':delta})
    s['sea_in_ng']=n.bounded(s['sea_in_ng']+ins); s['sea_out_ng']=n.bounded(s['sea_out_ng']+outs)
    s['sea_level_mm']=level; s['sea']=sea; verify(s,tick)
    return dict(status='APPLIED',module='CLM:prescribed-boundary-v1',tick=tick,old_level_mm=old,level_mm=level,inundated=sorted(set(sea)-prev),disconnected=sorted(prev-set(sea)),sea_in_ng=ins,sea_out_ng=outs,adjustments=changes)

def relax(e,w,faces,sea,dt):
    """Pure one-step face operator. Returns new stocks and explicit boundary fluxes."""
    n.need(type(dt) is int and 0<dt<=NS,'natural step bound')
    n.need(set(e)==set(w) and set(sea)<=set(w),'face fields')
    n.need(all(type(z) is int for z in e.values()),'bed units')
    for v in w.values(): n.bounded(v)
    edges=[]; degree=dict.fromkeys(w,0)
    for a,b in faces:
        n.need(a!=b and a in w and b in w,'invalid face')
        edges.append(tuple(sorted((a,b)))); degree[a]+=1; degree[b]+=1
    n.need(len(set(edges))==len(edges) and max(degree.values(),default=0)<=4,'duplicate face or degree bound')
    head={k:e[k]*MASS_PER_MM+w[k] for k in w}; delta=dict.fromkeys(w,0); moves=[]; ins=outs=rounded=0
    sea=set(sea)
    for a,b in sorted(edges):
        if a in sea and b in sea: continue
        if head[a]==head[b]: continue
        d,r=(a,b) if head[a]>head[b] else (b,a)
        avail=max(0,head[d]-max(e[d],e[r])*MASS_PER_MM)
        q,rem=divmod(min(head[d]-head[r],avail)*dt,DEN); rounded+=bool(rem)
        if not q: continue
        if d in sea: ins+=q
        else: delta[d]-=q
        if r in sea: outs+=q
        else: delta[r]+=q
        moves.append(dict(source=d,destination=r,amount_ng=q,mode='sea-in' if d in sea else 'sea-out' if r in sea else 'internal'))
    result={k:n.bounded(w[k]+delta[k]) for k in sorted(w)}
    n.need(sum(result.values())==sum(w.values())+ins-outs,'face balance')
    return result,ins,outs,moves,rounded

def step(s,start,end):
    verify(s,start); dt=end-start; n.need(type(dt) is int and 0<dt<=NS,'natural step bound')
    e=s['config']['elevation']; sea=set(s['sea']); w=s['water_ng']; land=set(w)-sea
    rain=10*dt; after={k:n.bounded(w[k]+(rain if k in land else 0)) for k in w}
    faces=[(k,j) for k in sorted(w) for j in n.neighbors(k) if k<j]
    result,ins,outs,moves,rounded=relax(e,after,faces,sea,dt)
    s['water_ng']=result; s['rain_in_ng']=n.bounded(s['rain_in_ng']+rain*len(land)); s['sea_in_ng']=n.bounded(s['sea_in_ng']+ins); s['sea_out_ng']=n.bounded(s['sea_out_ng']+outs); s['solver_tick']=end
    verify(s,end)
    return dict(status='APPLIED',module='HYD:surface-relaxation-v1',start=start,end=end,rain_ng=rain*len(land),sea_in_ng=ins,sea_out_ng=outs,transfers=moves,rounded_faces=rounded,wet_cells=sum(v>0 for v in result.values()),stock_total_ng=sum(result.values()))
