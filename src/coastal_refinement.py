"""Isolated finer-grid extension of spatial.py, coastal_reference.py and rate_sediment.py.
Original MIT project code; legacy operators unchanged. Only 125mm admission and cache wiring change.
Not imported by authoritative runtimes. No calibrated physics claim.
"""
from functools import lru_cache
from src import natural as n
NS=n.NS
EROSION_PER_M_DEN=10
SETTLING_MM_S=10

def validate_geometry(rows,cols,side_mm):
    n.need(type(rows) is int and type(cols) is int and 1<=rows<=64 and 1<=cols<=64,'grid extent')
    n.need(type(side_mm) is int and side_mm in (125,250,500,1000),'grid side')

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

def face_plan(rows, cols, side_mm, sea):
    g=geometry(rows,cols,side_mm)
    n.need(set(sea)<=set(g[0]),'unknown reservoir')
    return tuple((a,b,2 if (a in sea)!=(b in sea) else 1) for a,b in g[2] if not(a in sea and b in sea))


@lru_cache(maxsize=16)
def _cached_plan(rows,cols,side_mm,sea):
    return face_plan(rows,cols,side_mm,sea)


def relax(e,w,sea,dt,rows,cols,side_mm,*,cached=True):
    """Sea entries are fixed-head ghosts at the shared face, not ocean centre unknowns."""
    g=(cached_geometry if cached else geometry)(rows,cols,side_mm);cells,_,_,_,mass,cap=g
    n.need(type(dt) is int and 0<dt<=cap,'coastal step cap')
    sea=frozenset(sea)
    n.need(set(e)==set(w)==set(cells) and sea<=set(cells),'coastal fields')
    n.need(all(type(z) is int for z in e.values()),'bed units')
    for v in w.values():n.bounded(v)
    plan=(_cached_plan if cached else face_plan)(rows,cols,side_mm,sea)
    head={k:e[k]*mass+w[k] for k in cells};delta=dict.fromkeys(cells,0)
    outgoing=dict.fromkeys(cells,0);ins=outs=rounded=0;moves=[]
    for a,b,weight in plan:
        if head[a]==head[b]:continue
        d,r=(a,b) if head[a]>head[b] else (b,a)
        avail=max(0,head[d]-max(e[d],e[r])*mass)
        q,rem=divmod(min(head[d]-head[r],avail)*dt*weight,8*cap);rounded+=bool(rem)
        if not q:continue
        if d in sea:ins+=q
        else:delta[d]-=q;outgoing[d]+=q
        if r in sea:outs+=q
        else:delta[r]+=q
        moves.append(dict(source=d,destination=r,amount_ng=q,mode='sea-in' if d in sea else 'sea-out' if r in sea else 'internal'))
    n.need(all(outgoing[k]<=w[k] for k in cells),'coastal donor overdraw')
    result={k:n.bounded(w[k]+delta[k]) for k in cells}
    n.need(sum(result.values())==sum(w.values())+ins-outs,'coastal water balance')
    return result,ins,outs,moves,rounded


def transport(bed,suspended,before,after,moves,sea,*,side_mm,dt_ns,faces):
    n.need(type(side_mm) is int and side_mm in (125,250,500,1000),'side mm')
    n.need(type(dt_ns) is int and 0<dt_ns<=NS*side_mm**2//10**6,'rate step cap')
    keys=set(bed);sea=set(sea);n.need(keys==set(suspended)==set(before)==set(after) and sea<=keys,'transport fields')
    for d in (bed,suspended,before,after):
        for v in d.values():n.bounded(v)
    n.need(all(suspended[k]==0 for k in sea),'ocean suspension')
    n.need(all(before[k] or not suspended[k] for k in keys),'dry initial suspension')
    outgoing=dict.fromkeys(keys,0);delta=dict.fromkeys(keys,0);edges=[];seen=set();allowed=set(faces)
    for m in moves:
        a,b,q=m['source'],m['destination'],m['amount_ng'];edge=tuple(sorted((a,b)))
        n.need(a in keys and b in keys and a!=b and edge in allowed and not(a in sea and b in sea),'transport face')
        n.need(edge not in seen,'duplicate transport face');seen.add(edge)
        n.need(type(q) is int and q>0,'transport flux');edges.append((a,b,q))
        n.need(m['mode']==('sea-in' if a in sea else 'sea-out' if b in sea else 'internal'),'transport mode')
        if a not in sea:outgoing[a]+=q;delta[a]-=q
        if b not in sea:delta[b]+=q
    n.need(all(outgoing[k]<=before[k] and after[k]==before[k]+delta[k] for k in keys),'water flux mismatch')
    # E=k*Q, Q=mass/(width*time); integrated E*area*time=k*mass*side.
    eroded={k:min(bed[k],outgoing[k]*side_mm//(1000*EROSION_PER_M_DEN)) for k in sorted(keys)}
    available={k:n.bounded(suspended[k]+eroded[k]) for k in keys};sd=dict.fromkeys(keys,0);exported=0;transfers=[]
    for a,b,q in sorted(edges):
        if a in sea:continue
        amount=available[a]*q//before[a];sd[a]-=amount
        if b in sea:exported+=amount
        else:sd[b]+=amount
        if amount:transfers.append(dict(source=a,destination=b,amount_ng=amount))
    remaining={k:n.bounded(available[k]+sd[k]) for k in keys}
    # 1 mm water column mass in ng = side_mm**2 * 10**6.
    mass=side_mm**2*10**6
    deposited={k:(remaining[k] if not after[k] else min(remaining[k],remaining[k]*SETTLING_MM_S*dt_ns*mass//(NS*after[k]))) for k in sorted(keys)}
    newbed={k:n.bounded(bed[k]-eroded[k]+deposited[k]) for k in sorted(keys)}
    newsusp={k:n.bounded(remaining[k]-deposited[k]) for k in sorted(keys)}
    n.need(sum(bed.values())+sum(suspended.values())==sum(newbed.values())+sum(newsusp.values())+exported,'transport solid conservation')
    return newbed,newsusp,dict(eroded_ng=eroded,deposited_ng=deposited,sediment_out_ng=exported,sediment_transfers=transfers)
