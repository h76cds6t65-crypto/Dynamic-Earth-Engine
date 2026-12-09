"""C04/C06 bounded MAP parcel use and material/work ledger. Synthetic, not calibrated."""
from src.natural import need, bounded
from src import health
CYCLE=250_000_000
MAX_PROJECTS=64
ACTORS={'A':'alice','B':'bob'}
INITIAL=12
RECIPES={'farm':(2,2,8),'house':(4,4,2),'road':(2,2,0)} # material g, work slots, capacity
# immutable initial rights and uses: no general title/lease transfer
PARCELS={'r2c2':('A','farm',8),'r2c3':('B','farm',8),'r2c4':('A','house',3),'r2c5':('B','house',4),
         'r3c2':('A','vacant',0),'r3c3':('B','vacant',0),'r3c4':('A','vacant',0),'r3c5':('B','vacant',0)}
def genesis():return {'parcels':{k:list(v) for k,v in PARCELS.items()},'projects':{}}
def summary(l,sea):
    sea=set(sea); out={k:dict(material_stock_g=INITIAL,reserved_g=0,built_g=0,work_slots=0,farm_slots=0,housing=0) for k in ACTORS}
    for cell,(k,use,cap) in l['parcels'].items():
        if cell not in sea and use!='vacant':out[k]['farm_slots' if use=='farm' else 'housing']+=cap
    for r in l['projects'].values():
        x=out[r['village']];m,_,cap=RECIPES[r['kind']];x['work_slots']+=r['work']
        if r['status']=='ACTIVE':x['reserved_g']+=m
        elif r['status']=='COMPLETE':
            x['material_stock_g']-=m;x['built_g']+=m
            if r['plot'] not in sea and r['kind']!='road':x['farm_slots' if r['kind']=='farm' else 'housing']+=cap
    return out

def reference_summary(l,sea):
    sea=set(sea);out={}
    for k in ACTORS:
        rs=[r for r in l['projects'].values() if r['village']==k]
        done=[r for r in rs if r['status']=='COMPLETE']
        m=sum(RECIPES[r['kind']][0] for r in done)
        out[k]=dict(material_stock_g=INITIAL-m,reserved_g=sum(RECIPES[r['kind']][0] for r in rs if r['status']=='ACTIVE'),built_g=m,work_slots=sum(r['work'] for r in rs))
        for kind,field in [('farm','farm_slots'),('house','housing')]:
            out[k][field]=sum(cap for cell,(owner,use,cap) in l['parcels'].items() if owner==k and use==kind and cell not in sea)+sum(RECIPES[kind][2] for r in done if r['kind']==kind and r['plot'] not in sea)
    return out

def id_ok(x):return type(x) is str and 0<len(x)<=80

def verify(l,n,tick):
    need(type(l) is dict and set(l)=={'parcels','projects'} and l['parcels']==genesis()['parcels'],'parcel registry')
    need(set(PARCELS)<=set(n['elevation_mm']),'parcel geometry')
    ps=l['projects'];need(type(ps) is dict and len(ps)<=MAX_PROJECTS,'project budget');used=set()
    for key,r in ps.items():
        need(id_ok(key) and type(r) is dict and set(r)=={'village','plot','kind','status','work','created','finished','expiry'},'project fields')
        k,p,kind,st,w,start,end=(r[f] for f in ('village','plot','kind','status','work','created','finished'))
        need(type(k) is str and type(p) is str and type(kind) is str and kind in RECIPES and p in PARCELS and PARCELS[p][:2]==(k,'vacant'),'land rights')
        need(type(st) is str and st in ('ACTIVE','COMPLETE','CANCELLED','EXPIRED'),'project status')
        need(kind!='road' or p in ROAD_CELLS,'road corridor');req=RECIPES[kind][1];need(type(w) is int and 0<=w<=req and (w==req)==(st=='COMPLETE'),'project work')
        need(type(start) is int and 0<=start<=tick and start%CYCLE==0,'project start')
        need(type(r['expiry']) is int and r['expiry']==start+4*CYCLE,'project expiry')
        if st=='ACTIVE':need(end is None and tick<r['expiry'],'active finish/expiry')
        else:
            need(type(end) is int and start<=end<=min(tick,r['expiry']) and end%CYCLE==0,'project finish')
            need((st=='EXPIRED' and end==r['expiry']) or st=='COMPLETE' or (st=='CANCELLED' and end<r['expiry']),'project expiry state')
        if w:need((tick if end is None else end)>start,'work elapsed')
        if st in ('ACTIVE','COMPLETE'):need(p not in used,'duplicate parcel');used.add(p)
    result=summary(l,n['sea'])
    for v in result.values():
        need(0<=v['reserved_g']<=v['material_stock_g'] and v['material_stock_g']+v['built_g']==INITIAL,'construction material ledger')
        for x in v.values():bounded(x)
    return result

def action(s,actor,op,a):
    l=s['land']; now=s['tick'];need(now%CYCLE==0,'construction boundary');ps=l['projects'];key=a.get('project_id');need(id_ok(key),'project id')
    if op=='build':
        need(set(a)=={'project_id','village','plot','kind'},'build fields');k,p,kind=(a[x] for x in ('village','plot','kind'))
        need(type(k) is str and k in ACTORS and ACTORS[k]==actor,'construction authority')
        need(type(p) is str and p in PARCELS and PARCELS[p][:2]==(k,'vacant'),'land rights')
        need(type(kind) is str and kind in RECIPES,'recipe');need(kind!='road' or p in ROAD_CELLS,'road corridor');need(key not in ps and len(ps)<MAX_PROJECTS,'project id/budget')
        need(p not in s['natural']['sea'],'construction flooded');need(not any(r['plot']==p and r['status'] in ('ACTIVE','COMPLETE') for r in ps.values()),'parcel occupied')
        q=summary(l,s['natural']['sea'])[k];need(q['material_stock_g']-q['reserved_g']>=RECIPES[kind][0],'insufficient material')
        ps[key]=dict(village=k,plot=p,kind=kind,status='ACTIVE',work=0,created=now,finished=None,expiry=now+4*CYCLE)
    else:
        need(op=='cancel_build' and set(a)=={'project_id'} and key in ps,'cancel fields');r=ps[key]
        need(actor==ACTORS[r['village']] and r['status']=='ACTIVE','cancel authority/state');r.update(status='CANCELLED',finished=now)
    return dict(module='C04/C06:construction-v1',tick=now,project_id=key,status=ps[key]['status'],project=dict(ps[key]))

def progress(l,sea,budget,tick):
    sea=set(sea);left=dict(budget);events=[]
    for key,r in sorted(l['projects'].items()):
        if r['status']!='ACTIVE':continue
        k=r['village'];m,req,_=RECIPES[r['kind']]
        work=0 if r['plot'] in sea else min(left[k],req-r['work']);left[k]-=work;r['work']+=work
        if r['work']==req:r.update(status='COMPLETE',finished=tick)
        elif tick==r['expiry']:r.update(status='EXPIRED',finished=tick)
        events.append(dict(project_id=key,work_slots=work,status=r['status'],flooded=r['plot'] in sea,material_installed_g=m if r['status']=='COMPLETE' else 0))
    return left,events

# MAP owns completed surface use. The two-cell corridor is a fixed synthetic candidate.
ROAD_CELLS=frozenset(('r3c2','r3c3'))
def paved(l):
    return frozenset(r['plot'] for r in l['projects'].values() if r['kind']=='road' and r['status']=='COMPLETE')
def road_access(l,sea):
    return ROAD_CELLS<=paved(l) and not (ROAD_CELLS & set(sea))


def progress_owned(l,n,budget,tick):
    """MAP staged construction update; natural state is a read-only input."""
    need(type(tick) is int and tick>0 and tick%CYCLE==0,'MAP deadline')
    need(type(budget) is dict and set(budget)==set(ACTORS),'MAP labor budget keys')
    for value in budget.values():bounded(value)
    verify(l,n,tick-1)
    # Validated project rows contain scalar values only; parcel registry is read-only.
    staged=dict(l,projects={k:dict(r) for k,r in l['projects'].items()})
    left,events=progress(staged,n['sea'],budget,tick)
    verify(staged,n,tick)
    need(all(0<=left[k]<=budget[k] for k in ACTORS),'MAP labor remainder')
    l['projects']=staged['projects']
    return left,events
