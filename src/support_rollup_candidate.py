"""M234 synthetic aligned nominal-area rollups; no physical authority."""
from dataclasses import dataclass
from math import fsum
from src.ellipsoid_area_candidate import area


def key_ok(key):
    return (type(key) is tuple and len(key)==2 and
            all(type(i) is int for i in key) and 0<=key[0]<18 and 0<=key[1]<36)


def value_ok(v):
    return v is None or type(v) is int and -12000<=v<=10000


def fine_area(key,i):
    r,c=key
    s=(-90+10*r+2*(i//5))*1000000
    w=(-180+10*c+2*(i%5))*1000000
    return area(s,s+2000000,w,2000000)


def rollup(key,values):
    weights=tuple(fine_area(key,i) for i in range(25))
    known=fsum(a for a,v in zip(weights,values) if v is not None)
    unknown=fsum(a for a,v in zip(weights,values) if v is None)
    integral=fsum(a*v for a,v in zip(weights,values) if v is not None)
    return known,unknown,integral,integral/known if known else None


@dataclass(frozen=True)
class Snapshot:
    revision:int
    rows:tuple # (parent key, version, elevations, summary)


def initial(parents):
    rows=[]; seen=set()
    for key,values in parents:
        if not key_ok(key) or key in seen:raise ValueError('invalid parent')
        values=tuple(values)
        if len(values)!=25 or not all(map(value_ok,values)):raise ValueError('invalid elevation')
        seen.add(key);rows.append((key,0,values,rollup(key,values)))
    return Snapshot(0,tuple(sorted(rows)))


def edit(head,expected,edits,*,incremental=False):
    if type(expected) is not int or expected!=head.revision:raise ValueError('stale revision')
    lookup={k:v for k,_,v,_ in head.rows};changes={};seen=set()
    for key,i,value in edits:
        if not key_ok(key) or key not in lookup or type(i) is not int or not 0<=i<25 or not value_ok(value):raise ValueError('invalid edit')
        if (key,i) in seen or lookup[key][i]==value:raise ValueError('duplicate or no-op')
        seen.add((key,i));changes.setdefault(key,list(lookup[key]))[i]=value
    if not seen:raise ValueError('empty edit')
    rows=[]
    for row in head.rows:
        key,version,values,summary=row
        if key in changes:
            values=tuple(changes[key]);version+=1
        elif incremental:
            rows.append(row);continue
        rows.append((key,version,values,rollup(key,values)))
    return Snapshot(head.revision+1,tuple(rows))
