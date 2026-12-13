"""Exact nominal cubed-sphere topology; not physical area or runtime authority."""
from math import gcd
from functools import reduce
from collections import defaultdict

FRAMES = (
    ((1,0,0),(0,1,0),(0,0,1)), ((-1,0,0),(0,-1,0),(0,0,1)),
    ((0,1,0),(-1,0,0),(0,0,1)), ((0,-1,0),(1,0,0),(0,0,1)),
    ((0,0,1),(1,0,0),(0,1,0)), ((0,0,-1),(1,0,0),(0,-1,0)),
)
# Sides west, east, south, north; vertices wound counterclockwise outward.
SIDES=((-1,0),(1,0),(0,-1),(0,1))
OPPOSITE=(1,0,3,2)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def neg(a): return tuple(-x for x in a)
def size(n):
    if type(n) is not int or n<1: raise ValueError('resolution')
def cell(n,c):
    size(n)
    if type(c) is not tuple or len(c)!=3 or any(type(x) is not int for x in c): raise ValueError('cell')
    f,i,j=c
    if not (0<=f<6 and 0<=i<n and 0<=j<n): raise ValueError('cell bounds')
    return c

def cells(n):
    size(n)
    return ((f,i,j) for f in range(6) for i in range(n) for j in range(n))
def point(n,f,i,j):
    size(n)
    if any(type(x) is not int for x in (f,i,j)) or not (0<=f<6 and 0<=i<=n and 0<=j<=n): raise ValueError('vertex')
    w,u,v=FRAMES[f]
    return tuple(n*a+(2*i-n)*b+(2*j-n)*c for a,b,c in zip(w,u,v))
def ray_key(p):
    if type(p) is not tuple or len(p)!=3 or any(type(x) is not int for x in p) or not any(p): raise ValueError('ray')
    d=reduce(gcd,p)
    return tuple(x//d for x in p)
def center(n,c):
    f,i,j=cell(n,c); return point(2*n,f,2*i+1,2*j+1)
def locate(n,p):
    size(n); p=ray_key(p); m=max(map(abs,p))
    if sum(abs(x)==m for x in p)!=1: raise ValueError('face seam requires explicit ownership')
    f=next(k for k,(w,u,v) in enumerate(FRAMES) if dot(w,p)==m)
    _,u,v=FRAMES[f]
    vals=[(dot(t,p)+m)*n for t in (u,v)]
    if any(q%(2*m)==0 for q in vals): raise ValueError('cell edge requires explicit ownership')
    return cell(n,(f,vals[0]//(2*m),vals[1]//(2*m)))
def _seams():
    normals=[w for w,u,v in FRAMES]; table={}
    for f,(w,u,v) in enumerate(FRAMES):
        for s,out in enumerate((neg(u),u,neg(v),v)):
            g=normals.index(out); _,a,b=FRAMES[g]
            t=(neg(a),a,neg(b),b).index(w)
            sign=dot(v if s<2 else u,b if t<2 else a)
            if abs(sign)!=1: raise AssertionError('tangent')
            table[f,s]=(g,t,sign)
    return table
SEAMS=_seams()
def neighbor(n,c,s):
    f,i,j=cell(n,c)
    if type(s) is not int or not 0<=s<4: raise ValueError('side')
    return _neighbor(n,f,i,j,s)
def _neighbor(n,f,i,j,s):
    di,dj=SIDES[s]; a,b=i+di,j+dj
    if 0<=a<n and 0<=b<n: return ((f,a,b),OPPOSITE[s])
    g,t,sign=SEAMS[f,s]; k=j if s<2 else i
    if sign<0:k=n-1-k
    return ((g,0 if t==0 else n-1,k) if t<2 else (g,k,0 if t==2 else n-1),t)
def direct(n):
    return tuple(tuple(_neighbor(n,*c,s) for s in range(4)) for c in cells(n))
def vertices(n,c):
    f,i,j=cell(n,c)
    return tuple(point(n,f,i+a,j+b) for a,b in ((0,0),(1,0),(1,1),(0,1)))
def edge_pairs(n,c):
    a,b,d,e=vertices(n,c)
    return ((e,a),(b,d),(a,b),(d,e))
def oracle(n):
    """Enumerate shared geometric edges, without using seam table or neighbor logic."""
    edges=defaultdict(list); cs=list(cells(n)); rows={c:[None]*4 for c in cs}
    for c in cs:
        for s,(a,b) in enumerate(edge_pairs(n,c)):
            edges[tuple(sorted((a,b)))].append((c,s,a,b))
    for pair in edges.values():
        if len(pair)!=2: raise ValueError('nonmanifold edge')
        (c,s,a,b),(d,t,x,y)=pair
        if (a,b)!=(y,x) or c==d: raise ValueError('edge orientation')
        rows[c][s]=(d,t);rows[d][t]=(c,s)
    return tuple(tuple(rows[c]) for c in cs)
