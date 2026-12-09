"""Prescribed face-head diffusion and passive mass transport; isolated reference, not ocean dynamics."""
from functools import lru_cache
from src import natural as n, spatial as s


def face_plan(rows, cols, side_mm, sea):
    g=s.cached_geometry(rows,cols,side_mm)
    n.need(set(sea)<=set(g[0]),'unknown reservoir')
    return tuple((a,b,2 if (a in sea)!=(b in sea) else 1) for a,b in g[2] if not(a in sea and b in sea))


@lru_cache(maxsize=16)
def _cached_plan(rows,cols,side_mm,sea):
    return face_plan(rows,cols,side_mm,sea)


def relax(e,w,sea,dt,rows,cols,side_mm,*,cached=True):
    """Sea entries are fixed-head ghosts at the shared face, not ocean centre unknowns."""
    g=s.cached_geometry(rows,cols,side_mm);cells,_,_,_,mass,cap=g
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


def tracer(before,after,stock,moves,sea,faces):
    """Conservative donor concentration advection, clean fixed-head supply, no reactions."""
    keys=set(before);sea=set(sea)
    n.need(keys==set(after)==set(stock) and sea<=keys,'tracer fields')
    for d in (before,after,stock):
        for v in d.values():n.bounded(v)
    n.need(all(not stock[k] for k in sea),'reservoir tracer must be zero')
    n.need(all(before[k] or not stock[k] for k in keys),'dry initial tracer')
    allowed=set(faces);seen=set();edges=[];water_delta=dict.fromkeys(keys,0);out=dict.fromkeys(keys,0)
    for m in moves:
        a,b,q=m['source'],m['destination'],m['amount_ng'];edge=tuple(sorted((a,b)))
        n.need(a in keys and b in keys and a!=b and edge in allowed and not(a in sea and b in sea),'tracer face')
        n.need(edge not in seen,'duplicate tracer face');seen.add(edge)
        n.need(type(q) is int and q>0,'tracer flux')
        n.need(m['mode']==('sea-in' if a in sea else 'sea-out' if b in sea else 'internal'),'tracer mode')
        if a not in sea:out[a]+=q;water_delta[a]-=q
        if b not in sea:water_delta[b]+=q
        edges.append((a,b,q))
    n.need(all(out[k]<=before[k] and after[k]==before[k]+water_delta[k] for k in keys),'tracer water receipt mismatch')
    delta=dict.fromkeys(keys,0);export=0;transfers=[]
    for a,b,q in sorted(edges):
        if a in sea:continue
        amount=stock[a]*q//before[a];delta[a]-=amount
        if b in sea:export+=amount
        else:delta[b]+=amount
        if amount:transfers.append(dict(source=a,destination=b,amount_ng=amount))
    result={k:n.bounded(stock[k]+delta[k]) for k in keys}
    n.need(all(after[k] or not result[k] for k in keys),'dry final tracer (use a separate dry reservoir)')
    n.need(sum(stock.values())==sum(result.values())+export,'tracer mass balance')
    return result,dict(tracer_out_ng=export,transfers=transfers)
