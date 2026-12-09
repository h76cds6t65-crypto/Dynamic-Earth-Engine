"""Read-only isolated E049 candidates; no production runtime activation."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from src import natural as n, world_projection as view
from src.spatial import cached_geometry


def policy(value):
    if value is None: return None
    n.need(type(value) is tuple and len(value)==2, "partition policy")
    partitions,workers=value
    n.need(type(partitions) is int and 1 <= partitions <= 64, "partition count")
    n.need(type(workers) is int and 1 <= workers <= 16, "worker count")
    return value

def chunks(items, partitions, workers):
    n.need(type(partitions) is int and 1 <= partitions <= 64, 'partition count')
    n.need(type(workers) is int and 1 <= workers <= 16, 'worker count')
    return [items[i::partitions] for i in range(partitions)]


def gather(items, partitions, workers, fn):
    batches = [batch for batch in chunks(items, partitions, workers) if batch]
    if workers == 1:
        return [row for batch in reversed(batches) for row in fn(batch)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(fn, batch) for batch in reversed(batches)]
        return [row for job in as_completed(jobs) for row in job.result()]


def project(s, *, partitions, workers):
    natural=s['natural']; land=s['land'] or {'parcels':{},'projects':{}}
    sea=frozenset(natural['sea'])
    complete={r['plot']:r['kind'] for r in land['projects'].values() if r['status']=='COMPLETE'}
    def batch(cells):
        return [view._row(natural,land['parcels'],k,complete.get(k),sea) for k in cells]
    rows=gather(sorted(natural['elevation_mm']),partitions,workers,batch)
    return view._view(s,sorted(rows,key=lambda r:r['id']))


def relax(e,w,sea,dt,rows,cols,side_mm,*,partitions,workers,paved=frozenset()):
    cells,_,faces,_,mass,cap=cached_geometry(rows,cols,side_mm)
    n.need(type(dt) is int and 0<dt<=cap,'spatial step cap')
    n.need(set(e)==set(w)==set(cells) and set(sea)<=set(w),'grid fields')
    n.need(type(paved) is frozenset and paved<=set(cells),'MAP paved cells')
    n.need(all(type(z) is int for z in e.values()),'bed units')
    for v in w.values(): n.bounded(v)
    sea=frozenset(sea); head={k:e[k]*mass+w[k] for k in cells}
    def batch(fs):
        out=[]
        for i,(a,b) in fs:
            if (a in sea and b in sea) or head[a]==head[b]: continue
            d,r=(a,b) if head[a]>head[b] else (b,a)
            avail=max(0,head[d]-max(e[d],e[r])*mass)
            q,rem=divmod(min(head[d]-head[r],avail)*dt,8*cap*(2 if a in paved or b in paved else 1))
            out.append((i,d,r,q,bool(rem)))
        return out
    delta=dict.fromkeys(cells,0); ins=outs=rounded=0; moves=[]
    for _,d,r,q,rem in sorted(gather(list(enumerate(faces)),partitions,workers,batch)):
        rounded+=rem
        if not q: continue
        if d in sea: ins+=q
        else: delta[d]-=q
        if r in sea: outs+=q
        else: delta[r]+=q
        moves.append(dict(source=d,destination=r,amount_ng=q,mode='sea-in' if d in sea else 'sea-out' if r in sea else 'internal'))
    result={k:n.bounded(w[k]+delta[k]) for k in cells}
    n.need(sum(result.values())==sum(w.values())+ins-outs,'face balance')
    return result,ins,outs,moves,rounded
