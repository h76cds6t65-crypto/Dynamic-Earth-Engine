"""Offline semantic screen; explicit fixture identities, not runtime authority."""
from dataclasses import dataclass
from src.natural import need
from src.cross_owner_exchange_candidate import label

@dataclass(frozen=True)
class Field:
    path: str
    kind: str
    owner: str
    identity: str
    signature: tuple  # quantity, unit, basis, world, frame, support, clock


def compile_plan(fields, jobs, version, start, end, *, indexed=True):
    need(all(type(x) is int for x in (version,start,end)) and version>=0 and 0<=start<end,'window')
    need(type(fields) is tuple and type(jobs) is tuple,'input shape')
    by={}; stocks={}
    for f in fields:
        need(type(f) is Field and all(label(x) for x in (f.path,f.owner,f.identity)) and f.kind in ('stock','view','diagnostic','interval','event','rate'),'field')
        need(type(f.signature) is tuple and len(f.signature)==7 and all(label(x) for x in f.signature),'unbound signature')
        need(f.path not in by,'duplicate path');by[f.path]=f
        if f.kind=='stock':
            need(f.identity not in stocks,'duplicate stock identity');stocks[f.identity]=f
    for f in fields:
        if f.kind=='view':
            need(f.identity in stocks and f.signature==stocks[f.identity].signature,'view mapping')
        elif f.kind!='stock':need(f.identity not in stocks,'nonstock alias')
    nodes={}
    for j in jobs:
        need(type(j) is dict and set(j)=={'id','owner','version','mode','time','reads','writes','after'},'job shape')
        k=j['id'];need(label(k) and label(j['owner']) and k not in nodes,'job identity')
        need(type(j['version']) is int and j['version']==version,'stale snapshot')
        t=j['time'];need(type(t) is tuple and all(type(x) is int for x in t),'time')
        need((j['mode']=='interval' and t==(start,end)) or (j['mode']=='event' and t==(end,)),'time mode')
        sets=[]
        for name in ('reads','writes'):
            rows=j[name];need(type(rows) is tuple,'access set');ids=set()
            for p,sig in rows:
                need(label(p) and p in by and sig==by[p].signature,'field signature')
                f=by[p];need(f.kind in ('stock','view'),'nonstock access')
                if name=='writes':need(f.kind=='stock' and f.owner==j['owner'],'writer')
                need(f.identity not in ids,'duplicate alias access');ids.add(f.identity)
            sets.append(ids)
        deps=j['after'];need(type(deps) is tuple and all(label(d) for d in deps) and len(set(deps))==len(deps) and k not in deps,'dependency')
        nodes[k]=(set(deps),*sets)
    need(all(d<=nodes.keys() for d,_,_ in nodes.values()),'unknown dependency')
    ancestors={};order=[];remaining=set(nodes)
    if indexed:
        waiting={k:len(d) for k,(d,_,_) in nodes.items()};children={k:[] for k in nodes}
        for k,(deps,_,_) in nodes.items():
            for d in deps:children[d].append(k)
        ready=sorted(k for k in nodes if waiting[k]==0)
    while remaining:
        if not indexed:ready=sorted(k for k in remaining if nodes[k][0]<=ancestors.keys())
        need(bool(ready),'dependency cycle');following=[]
        for k in ready:
            deps,r,w=nodes[k];ancestors[k]=deps.union(*(ancestors[d] for d in deps));order.append(k);remaining.remove(k)
            if indexed:
                for c in children[k]:
                    waiting[c]-=1
                    if waiting[c]==0:following.append(c)
        if indexed:ready=sorted(following)
    intervals={j['id'] for j in jobs if j['mode']=='interval'}
    need(all(intervals<=ancestors[j['id']] for j in jobs if j['mode']=='event'),'event before interval completion')
    # Check unordered read/write hazards using canonical stock identities.
    if indexed:
        access={};writers={}
        for k,(_,r,w) in nodes.items():
            for f in r|w:access.setdefault(f,set()).add(k)
            for f in w:writers.setdefault(f,set()).add(k)
        pairs={(a,b) for f,ws in writers.items() for a in ws for b in access[f] if a!=b}
    else:
        pairs={(a,b) for a,(_,r,w) in nodes.items() for b,(_,s,v) in nodes.items() if a!=b and w&(s|v)}
    need(all(a in ancestors[b] or b in ancestors[a] for a,b in pairs),'unordered alias hazard')
    return tuple(order)
