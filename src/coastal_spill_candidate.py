"""Static strict four-neighbor capacity, not hydraulic equilibrium or runtime."""
from fractions import Fraction
from heapq import heappush, heappop
from collections import deque


def validate(rows, cols, beds, areas, seeds):
    if type(rows) is not int or type(cols) is not int or min(rows, cols)<1:
        raise ValueError('grid')
    n=rows*cols
    if len(beds)!=n or len(areas)!=n or any(type(x) is not int for x in beds) or any(type(a) is not int or a<=0 for a in areas):
        raise ValueError('geometry')
    if any(type(s) is not int or not 0<=s<n for s in seeds) or len(set(seeds))!=len(seeds):
        raise ValueError('seeds')


def neighbors(k,rows,cols):
    r,c=divmod(k,cols)
    if r: yield k-cols
    if r+1<rows: yield k+cols
    if c: yield k-1
    if c+1<cols: yield k+1


def thresholds(rows,cols,beds,areas,seeds):
    validate(rows,cols,beds,areas,seeds)
    d=[None]*len(beds); q=[]
    for s in seeds:
        d[s]=beds[s]; heappush(q,(beds[s],s))
    while q:
        t,k=heappop(q)
        if d[k]!=t: continue
        for j in neighbors(k,rows,cols):
            v=max(t,beds[j])
            if d[j] is None or v<d[j]:
                d[j]=v; heappush(q,(v,j))
    return tuple(d)


def stage_value(stage):
    if type(stage) not in (int,Fraction): raise ValueError('stage')
    return Fraction(stage)


def flood(rows,cols,beds,areas,seeds,stage):
    """Independent per-stage BFS, direct row/column coordinate traversal."""
    validate(rows,cols,beds,areas,seeds); stage=stage_value(stage)
    wet={s for s in seeds if beds[s]<stage}; q=deque(sorted(wet))
    while q:
        k=q.popleft(); r,c=divmod(k,cols)
        for rr,cc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if 0<=rr<rows and 0<=cc<cols:
                j=rr*cols+cc
                if j not in wet and beds[j]<stage:
                    wet.add(j); q.append(j)
    ids=tuple(sorted(wet))
    return ids,sum((areas[k]*(stage-beds[k]) for k in ids),Fraction())


def capacity(beds,areas,d,stage):
    stage=stage_value(stage)
    ids=tuple(k for k,t in enumerate(d) if t is not None and t<stage)
    return ids,stage*sum(areas[k] for k in ids)-sum(areas[k]*beds[k] for k in ids)


def query(rows,cols,beds,areas,seeds,stages,*,fast=False):
    if fast:
        d=thresholds(rows,cols,beds,areas,seeds)
        return tuple(capacity(beds,areas,d,s) for s in stages)
    return tuple(flood(rows,cols,beds,areas,seeds,s) for s in stages)


def gaps(beds,areas,d):
    """Strict value and right limit at critical stages; open gap excludes endpoints."""
    result=[]
    for t in sorted(set(d)-{None}):
        _,low=capacity(beds,areas,d,t)
        jump=sum(areas[k]*(t-beds[k]) for k,v in enumerate(d) if v==t)
        if jump: result.append((t,low,low+jump))
    return tuple(result)


def reconcile(rows,cols,beds,areas,seeds,stage,before):
    """Prescribed external stage only; no exchange with excluded columns."""
    stage=stage_value(stage)
    if len(before)!=len(beds) or any(type(v) not in (int,Fraction) or v<0 for v in before): raise ValueError('stock')
    d=thresholds(rows,cols,beds,areas,seeds); ids,_=capacity(beds,areas,d,stage)
    after=list(map(Fraction,before)); incoming=outgoing=Fraction()
    for k in ids:
        target=areas[k]*(stage-beds[k]); delta=target-after[k]; after[k]=target
        incoming+=max(delta,0); outgoing+=max(-delta,0)
    assert sum(after)==sum(before)+incoming-outgoing
    return tuple(after),incoming,outgoing
