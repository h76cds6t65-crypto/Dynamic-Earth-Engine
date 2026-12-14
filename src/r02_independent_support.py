"""Full-side rectangular patch seams in the T01 twice-mm coordinate frame."""
from dataclasses import dataclass
from hashlib import sha256
import json
from src.mixed_mesh_candidate import multistrip_cells, edge_index, _area2


@dataclass(frozen=True)
class Patch:
    name: str
    rows: int
    cols: int
    side: int
    origin: tuple
    mask: frozenset

    def polygons(self):
        if type(self.name) is not str or not self.name or ':' in self.name or type(self.mask) is not frozenset or type(self.origin) is not tuple or len(self.origin)!=2 or any(type(v) is not int for v in self.origin):
            raise ValueError('patch identity/origin')
        x,y=self.origin
        return {self.name+':'+k:(self.name+':'+o,tuple((a+x,b+y) for a,b in poly)) for k,(o,poly) in multistrip_cells(self.rows,self.cols,self.side,self.mask).items()}

    def bounds(self):
        x,y=self.origin
        return x,x+2*self.cols*self.side,y-2*self.rows*self.side,y


def adjacency(a,b):
    ax,AX,ay,AY=a.bounds();bx,BX,by,BY=b.bounds()
    if (ay,AY)==(by,BY) and AX==bx:return 0,AX,ay,AY,a,b
    if (ay,AY)==(by,BY) and BX==ax:return 0,BX,ay,AY,b,a
    if (ax,AX)==(bx,BX) and AY==by:return 1,AY,ax,AX,a,b
    if (ax,AX)==(bx,BX) and BY==ay:return 1,BY,ax,AX,b,a
    raise ValueError('full-side adjacency required')


def intervals(p,axis,line,lo,hi,direction):
    rows=[]
    for e,owners in edge_index(p).items():
        if len(owners)!=1 or any(v[axis]!=line for v in e):continue
        k,a,b=owners[0];s,t=a[1-axis],b[1-axis]
        if (t-s)*direction<=0:raise ValueError('seam orientation')
        rows.append((min(s,t),max(s,t),k,a,b))
    rows.sort();cursor=lo
    for s,t,*_ in rows:
        if s!=cursor or t<=s:raise ValueError('gap/overlap')
        cursor=t
    if cursor!=hi:raise ValueError('incomplete support')
    return tuple(rows)


def intersect(a,b,*,sweep=True):
    """Input intervals already validated, match physical supports, not local indices."""
    out=[]
    def add(x,y):
        lo,hi=max(x[0],y[0]),min(x[1],y[1])
        if lo<hi:out.append((lo,hi,x[2],y[2]))
    if sweep:
        i=j=0
        while i<len(a) and j<len(b):
            x,y=a[i],b[j];add(x,y)
            i+=x[1]<=y[1];j+=y[1]<=x[1]
    else:
        for x in a:
            for y in b:add(x,y)
    return tuple(sorted(out))


def stitch(a,b,*,sweep=True):
    if type(a) is not Patch or type(b) is not Patch or a.name==b.name:raise ValueError('distinct patches')
    pa,pb=a.polygons(),b.polygons()
    axis,line,lo,hi,left,right=adjacency(a,b)
    if left is b:pa,pb=pb,pa
    direction=1 if axis==0 else -1
    u=intervals(pa,axis,line,lo,hi,direction);v=intervals(pb,axis,line,lo,hi,-direction)
    strips=intersect(u,v,sweep=sweep);cursor=lo;points={}
    for s,t,k,l in strips:
        if s!=cursor or t<=s:raise ArithmeticError('strip coverage')
        cursor=t
        for owner in (k,l):points.setdefault(owner,set()).update((s,t))
    if cursor!=hi:raise ArithmeticError('strip coverage')
    p={}
    for k,(o,poly) in (pa|pb).items():
        verts=[]
        for x,y in zip(poly,poly[1:]+poly[:1]):
            verts.append(x)
            if x[axis]==y[axis]==line and k in points:
                s,t=x[1-axis],y[1-axis]
                for q in sorted((q for q in points[k] if min(s,t)<q<max(s,t)),reverse=s>t):
                    verts.append((line,q) if axis==0 else (q,line))
        p[k]=(o,tuple(verts))
        if _area2(poly)!=_area2(p[k][1]):raise ArithmeticError('area changed')
    edges=edge_index(p);support=[]
    for s,t,k,l in strips:
        e=((line,s),(line,t)) if axis==0 else ((s,line),(t,line))
        owners=edges[e]
        if len(owners)!=2 or {x[0] for x in owners}!={k,l} or owners[0][1:]!=owners[1][1:][::-1]:raise ArithmeticError('matched owners')
        support.append((e,k,l))
    if any(len(v) not in (1,2) or (len(v)==2 and v[0][1:]!=v[1][1:][::-1]) for v in edges.values()):raise ArithmeticError('edge ownership')
    actual={e for e,vs in edges.items() if len(vs)==2 and vs[0][0].split(':')[0]!=vs[1][0].split(':')[0]}
    if actual!={e for e,_,_ in support}:raise ArithmeticError('unexpected cross-owner face')
    specs=tuple((v.name,v.rows,v.cols,v.side,v.origin,sorted(v.mask)) for v in (left,right))
    digest=sha256(json.dumps(('patch-seam-v1',specs,tuple(p.items()),support),separators=(',',':')).encode()).hexdigest()
    return p,tuple(support),digest
