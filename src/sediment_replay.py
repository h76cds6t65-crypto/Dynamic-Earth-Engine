"""Isolated fixed-bed process ablation, derived from MIT coastal_refinement; no runtime import."""
from src import natural as n
from functools import lru_cache
NS=n.NS
EROSION_PER_M_DEN=10
SETTLING_MM_S=10

def transport(bed,suspended,before,after,moves,sea,*,side_mm,dt_ns,faces,erosion=True,settling=True):
    n.need(type(erosion) is bool and type(settling) is bool,'process flags')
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
    eroded={k:(min(bed[k],outgoing[k]*side_mm//(1000*EROSION_PER_M_DEN)) if erosion else 0) for k in sorted(keys)}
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
    deposited={k:(remaining[k] if not after[k] else (min(remaining[k],remaining[k]*SETTLING_MM_S*dt_ns*mass//(NS*after[k])) if settling else 0)) for k in sorted(keys)}
    newbed={k:n.bounded(bed[k]-eroded[k]+deposited[k]) for k in sorted(keys)}
    newsusp={k:n.bounded(remaining[k]-deposited[k]) for k in sorted(keys)}
    n.need(sum(bed.values())+sum(suspended.values())==sum(newbed.values())+sum(newsusp.values())+exported,'transport solid conservation')
    return newbed,newsusp,dict(eroded_ng=eroded,deposited_ng=deposited,sediment_out_ng=exported,sediment_transfers=transfers)


def parent_index(keys,factor):
    return tuple((k,'r%dc%d'%(int(k.split('c')[0][1:])//factor,int(k.split('c')[1])//factor)) for k in keys)

@lru_cache(maxsize=8)
def cached_index(keys,factor):return parent_index(keys,factor)

def aggregate(values,parents):
    n.need(set(values)==set(parents),'aggregate fields')
    out=dict.fromkeys(sorted(set(parents.values())),0)
    for k,v in values.items():out[parents[k]]+=v
    return out

def faces(moves,parents):
    out={}
    for m in moves:
        a,b=parents[m['source']],parents[m['destination']]
        if a!=b:
            k=a+'>'+b;out[k]=out.get(k,0)+m['amount_ng']
    return out

def relative_l1(a,b):
    den=sum(abs(v) for v in b.values());num=sum(abs(a.get(k,0)-b.get(k,0)) for k in set(a)|set(b))
    return num/den if den else None
