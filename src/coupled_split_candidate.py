"""Offline multi-cell sediment splitting experiment. Not an authoritative solver."""
from functools import lru_cache
from src import natural as n
from src import coastal_refinement as c

@lru_cache(maxsize=16)
def face_set(faces):
    return frozenset(faces)


def transport(bed, suspended, before, after, moves, sea, *, side_mm, dt_ns, faces, cached=True):
    n.need(type(side_mm) is int and side_mm in (125,250,500,1000), 'side mm')
    n.need(type(dt_ns) is int and 0 < dt_ns <= n.NS*side_mm**2//10**6, 'step cap')
    keys=set(bed); sea=set(sea)
    n.need(keys==set(suspended)==set(before)==set(after) and sea<=keys,'fields')
    for d in (bed,suspended,before,after):
        for v in d.values(): n.bounded(v)
    n.need(all(not suspended[k] for k in sea),'sea suspension')
    n.need(all(before[k] or not suspended[k] for k in keys),'dry initial suspension')
    allowed=face_set(tuple(faces)) if cached else frozenset(faces)
    outgoing=dict.fromkeys(keys,0); delta=dict.fromkeys(keys,0); seen=set(); edges=[]
    for m in moves:
        a,b,q=m['source'],m['destination'],m['amount_ng']; edge=tuple(sorted((a,b)))
        n.need(a in keys and b in keys and a!=b and edge in allowed and edge not in seen and not(a in sea and b in sea),'face')
        n.need(type(q) is int and q>0,'flux')
        n.need(m['mode']==('sea-in' if a in sea else 'sea-out' if b in sea else 'internal'),'mode')
        seen.add(edge); edges.append((a,b,q))
        if a not in sea: outgoing[a]+=q; delta[a]-=q
        if b not in sea: delta[b]+=q
    n.need(all(outgoing[k]<=before[k] and after[k]==before[k]+delta[k] for k in keys),'water flux mismatch')
    b=bed.copy(); s=suspended.copy(); eroded=dict.fromkeys(keys,0); deposited=dict.fromkeys(keys,0)
    potential={k:outgoing[k]*side_mm//(1000*c.EROSION_PER_M_DEN) for k in keys}
    mass=side_mm**2*10**6
    def source(second):
        for k in sorted(keys):
            q=potential[k]//2 if not second else potential[k]-potential[k]//2
            q=min(b[k],q); b[k]-=q; s[k]=n.bounded(s[k]+q); eroded[k]+=q
    def settle(water,dt):
        for k in sorted(keys):
            q=s[k] if not water[k] else min(s[k],s[k]*c.SETTLING_MM_S*dt*mass//(n.NS*water[k]))
            s[k]-=q; b[k]=n.bounded(b[k]+q); deposited[k]+=q
    source(False); settle(before,dt_ns//2)
    sd=dict.fromkeys(keys,0); export=0; transfers=[]
    for a,d,q in sorted(edges):
        if a in sea: continue
        amount=s[a]*q//before[a]; sd[a]-=amount
        if d in sea: export+=amount
        else: sd[d]+=amount
        if amount: transfers.append(dict(source=a,destination=d,amount_ng=amount))
    s={k:n.bounded(s[k]+sd[k]) for k in keys}
    settle(after,dt_ns-dt_ns//2); source(True)
    for k in sorted(keys):
        if not after[k]:
            q=s[k]; s[k]=0; b[k]=n.bounded(b[k]+q); deposited[k]+=q
    n.need(sum(bed.values())+sum(suspended.values())==sum(b.values())+sum(s.values())+export,'solid ledger')
    return b,s,dict(eroded_ng=eroded,deposited_ng=deposited,sediment_out_ng=export,sediment_transfers=transfers)
