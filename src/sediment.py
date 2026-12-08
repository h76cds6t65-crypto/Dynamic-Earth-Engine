"""M1d bounded synthetic morphodynamics: conserved dry solid mass, not calibrated geomorphology."""
from src import surface as h, coast as c, natural as n
from src.m0 import digest, MAX
NS=h.NS
MASS_PER_MM=h.MASS_PER_MM
LOW,HIGH=h.LOW,h.HIGH
SOLID_PER_MM=1600*10**9  # 1 m² * 1 mm * 1600 kg/m³ = 1.6 kg
INITIAL_THICKNESS=500

def fixture():
    f=h.fixture()
    f.update(version='M1d-grid-v1',active_modules=['CLM:prescribed-boundary-v1','HYD:surface-relaxation-v1','GEO:synthetic-sediment-v1'],solid_density_kg_m3=1600,initial_thickness_mm=INITIAL_THICKNESS,entrainment_denominator=10,suspension_denominator=20)
    for k in f['elevation']:
        f['registry'][f'elevation_mm/{k}']['mutable']=True
        for name,owner in [('bed_solid_ng','GEO'),('suspended_ng','HYD')]:
            f['registry'][f'{name}/{k}']={'owner':owner,'unit':'ng','mutable':True,'frame':'local-static'}
    f['registry']['sediment_out_ng']={'owner':'HYD','unit':'ng','mutable':True,'frame':'local-static'}
    return f

def elevations(base,bed):
    n.need(set(base)==set(bed),'solid field set')
    return {k:z-INITIAL_THICKNESS+n.bounded(bed[k])//SOLID_PER_MM for k,z in base.items()}

def genesis():
    s=h.genesis(); f=fixture(); bed=dict.fromkeys(f['elevation'],INITIAL_THICKNESS*SOLID_PER_MM)
    s.update(config=f,config_hash=digest(f),bed_solid_ng=bed,suspended_ng=dict.fromkeys(bed,0),elevation_mm=elevations(f['elevation'],bed),initial_solid_ng=sum(bed.values()),sediment_out_ng=0)
    return s

def verify(s,tick):
    f=fixture(); n.need(s['config']==f and s['config_hash']==digest(f),'sediment config mismatch')
    n.need(s['solver_tick']==tick,'mandatory physics clock mismatch')
    e=elevations(f['elevation'],s['bed_solid_ng']); n.need(s['elevation_mm']==e,'bed mass/height mismatch')
    level=s['sea_level_mm']; n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    sea=n.ocean_mask(e,level); n.need(s['sea']==sea,'sea mask mismatch')
    w=s['water_ng']; suspended=s['suspended_ng']; n.need(set(w)==set(e)==set(suspended),'field set')
    for k in w:
        n.bounded(w[k]); n.bounded(suspended[k])
        if k in sea: n.need(w[k]==c.head(level,e[k]) and suspended[k]==0,'ocean head or sediment mismatch')
        if not w[k]: n.need(suspended[k]==0,'dry suspended sediment')
    n.need(s['initial_ng']==genesis()['initial_ng'],'initial water mismatch')
    ri,ro,si,so=(n.bounded(s[k]) for k in ('rain_in_ng','runoff_out_ng','sea_in_ng','sea_out_ng'))
    n.need(sum(w.values())==s['initial_ng']+ri+si-ro-so,'water conservation')
    n.need(s['initial_solid_ng']==len(e)*INITIAL_THICKNESS*SOLID_PER_MM,'initial solid mismatch')
    n.need(sum(s['bed_solid_ng'].values())+sum(suspended.values())+n.bounded(s['sediment_out_ng'])==s['initial_solid_ng'],'solid conservation')

def reconcile(s,level):
    """Prescribed head adjustment after geometry or forcing change; no implicit mass loss."""
    old=s['sea_level_mm']; prev=set(s['sea']); e=s['elevation_mm']; sea=n.ocean_mask(e,level); w=s['water_ng']; susp=s['suspended_ng']; ins=outs=solids=0; adjustments=[]
    for k in sea:
        delta=c.head(level,e[k])-w[k]
        if delta>0: ins+=delta
        else: outs-=delta
        w[k]=n.bounded(w[k]+delta)
        exported=susp[k]; solids+=exported; susp[k]=0
        if delta or exported: adjustments.append(dict(cell=k,delta_ng=delta,sediment_out_ng=exported))
    s['sea_in_ng']=n.bounded(s['sea_in_ng']+ins); s['sea_out_ng']=n.bounded(s['sea_out_ng']+outs); s['sediment_out_ng']=n.bounded(s['sediment_out_ng']+solids)
    s['sea_level_mm']=level; s['sea']=sea
    return dict(old_level_mm=old,level_mm=level,inundated=sorted(set(sea)-prev),disconnected=sorted(prev-set(sea)),sea_in_ng=ins,sea_out_ng=outs,sediment_out_ng=solids,adjustments=adjustments)

def change(s,tick,level):
    verify(s,tick); n.need(type(level) is int and LOW<=level<=HIGH,'sea level range')
    r=reconcile(s,level); verify(s,tick)
    return dict(status='APPLIED',module='CLM:prescribed-boundary-v1',tick=tick,**r)

def transport(bed,suspended,before,after,moves,sea):
    """Entrain, advect simultaneously, settle. Pure, deterministic, no external solid input.
    `moves` comes from the validated water operator; validate its balance here too.
    """
    keys=set(bed); sea=set(sea)
    n.need(keys==set(suspended)==set(before)==set(after) and sea<=keys,'transport fields')
    for d in (bed,suspended,before,after):
        for v in d.values(): n.bounded(v)
    n.need(all(suspended[k]==0 for k in sea),'ocean suspension')
    outgoing=dict.fromkeys(keys,0); delta=dict.fromkeys(keys,0); edges=[]; seen=set()
    for m in moves:
        a,b,q=m['source'],m['destination'],m['amount_ng']; n.need(a in keys and b in keys and a!=b and not (a in sea and b in sea),'transport face')
        edge=tuple(sorted((a,b))); n.need(edge not in seen,'duplicate transport face'); seen.add(edge)
        n.need(type(q) is int and q>0,'transport flux'); edges.append((a,b,q))
        expected='sea-in' if a in sea else 'sea-out' if b in sea else 'internal'
        n.need(m['mode']==expected,'transport mode')
        if a not in sea: outgoing[a]+=q; delta[a]-=q
        if b not in sea: delta[b]+=q
    n.need(all(outgoing[k]<=before[k] and after[k]==before[k]+delta[k] for k in keys),'water flux mismatch')
    eroded={k:min(bed[k],outgoing[k]//10) for k in sorted(keys)}
    available={k:n.bounded(suspended[k]+eroded[k]) for k in keys}; sd=dict.fromkeys(keys,0); exported=0; transfers=[]
    for a,b,q in sorted(edges):
        if a in sea: continue  # clean boundary water
        amount=available[a]*q//before[a]  # outgoing>0 implies positive denominator
        sd[a]-=amount
        if b in sea: exported+=amount
        else: sd[b]+=amount
        if amount: transfers.append(dict(source=a,destination=b,amount_ng=amount))
    remaining={k:n.bounded(available[k]+sd[k]) for k in keys}
    deposited={k:max(0,remaining[k]-after[k]//20) for k in sorted(keys)}
    newbed={k:n.bounded(bed[k]-eroded[k]+deposited[k]) for k in sorted(keys)}
    newsusp={k:n.bounded(remaining[k]-deposited[k]) for k in sorted(keys)}
    n.need(sum(bed.values())+sum(suspended.values())==sum(newbed.values())+sum(newsusp.values())+exported,'transport solid conservation')
    return newbed,newsusp,dict(eroded_ng=eroded,deposited_ng=deposited,sediment_out_ng=exported,sediment_transfers=transfers)

def step(s,start,end):
    verify(s,start); dt=end-start; n.need(type(dt) is int and 0<dt<=NS,'natural step bound')
    e=s['elevation_mm']; sea=set(s['sea']); w=s['water_ng']; land=set(w)-sea
    rain=10*dt; afterrain={k:n.bounded(w[k]+(rain if k in land else 0)) for k in w}
    faces=[(k,j) for k in sorted(w) for j in n.neighbors(k) if k<j]
    result,ins,outs,moves,rounded=h.relax(e,afterrain,faces,sea,dt)
    bed,susp,solids=transport(s['bed_solid_ng'],s['suspended_ng'],afterrain,result,moves,sea)
    s.update(water_ng=result,bed_solid_ng=bed,suspended_ng=susp,elevation_mm=elevations(s['config']['elevation'],bed),solver_tick=end)
    s['rain_in_ng']=n.bounded(s['rain_in_ng']+rain*len(land)); s['sea_in_ng']=n.bounded(s['sea_in_ng']+ins); s['sea_out_ng']=n.bounded(s['sea_out_ng']+outs); s['sediment_out_ng']=n.bounded(s['sediment_out_ng']+solids['sediment_out_ng'])
    coast=reconcile(s,s['sea_level_mm']); verify(s,end)
    return dict(status='APPLIED',module='GEO:synthetic-sediment-v1',start=start,end=end,rain_ng=rain*len(land),sea_in_ng=ins+coast['sea_in_ng'],sea_out_ng=outs+coast['sea_out_ng'],transfers=moves,rounded_faces=rounded,**solids,coast_reconciliation=coast,bed_delta_mm={k:s['elevation_mm'][k]-e[k] for k in sorted(e) if s['elevation_mm'][k]!=e[k]},stock_total_ng=sum(s['water_ng'].values()))
