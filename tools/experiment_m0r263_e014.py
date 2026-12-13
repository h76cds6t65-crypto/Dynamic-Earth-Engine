"""Frozen E014 same-point vector checks using independent edge enumeration and QR."""
import json, math
from collections import defaultdict
import numpy as np
from src import cube_topology_candidate as c
from src import e014_seam_vector as v

SIZES=(1,2,3,7,16,32)
VECTORS=((1,0),(0,1),(3,-4),(-2,7),(0,0))
TOL=1e-12

def cases(n):
    edges=defaultdict(list)
    for cell in c.cells(n):
        for s,(a,b) in enumerate(c.edge_pairs(n,cell)):
            edges[tuple(sorted((a,b)))].append((cell,s))
    corners=defaultdict(set)
    pairs=[]; count=0
    for (a,b),owners in sorted(edges.items()):
        assert len(owners)==2
        (x,s),(y,t)=owners
        if x[0]==y[0]: continue
        assert c.neighbor(n,x,s)==(y,t) and c.neighbor(n,y,t)==(x,s)
        count+=1
        for p in (a,b,tuple(i+j for i,j in zip(a,b))):
            pairs.extend(((x[0],y[0],c.ray_key(p)),(y[0],x[0],c.ray_key(p))))
        for p in (a,b):
            if all(abs(i)==n for i in p): corners[c.ray_key(p)].update((x[0],y[0]))
    assert count==12*n and len(corners)==8 and all(len(s)==3 for s in corners.values())
    return count,pairs,corners

def reference(face,p):
    w,u,b=np.array(c.FRAMES[face],dtype=float)
    q=np.array(p,dtype=float)/np.dot(w,p)
    # Derivative of radial normalization, then independent QR and sign convention.
    d=np.column_stack((u,b))/np.linalg.norm(q)-np.outer(q,q@np.column_stack((u,b)))/np.linalg.norm(q)**3
    Q,R=np.linalg.qr(d)
    return Q@np.diag(np.sign(np.diag(R)))

def science():
    stats={'edges':0,'corners':0,'vector_checks':0,'matrix_checks':0,'corner_checks':0,'negative_identity_max':0.,'max_error':0.,'rejections':0}
    def check(err,key):
        err=float(err); assert math.isfinite(err) and err<=TOL, (key,err)
        stats[key]+=1; stats['max_error']=max(stats['max_error'],err)
    for n in SIZES:
        count,pairs,corners=cases(n); stats['edges']+=count; stats['corners']+=len(corners)
        for a,b,p in pairs:
            A,B=reference(a,p),reference(b,p); m=np.array(v.matrix(a,b,p))
            check(np.max(np.abs(m-B.T@A)),'matrix_checks')
            check(abs(np.linalg.det(m)-1),'matrix_checks')
            for x in VECTORS:
                y=v.convert(a,b,p,x)
                check(np.max(np.abs(B@np.array(y)-A@np.array(x))),'vector_checks')
                check(abs(math.hypot(*x)-math.hypot(*y)),'vector_checks')
                check(np.max(np.abs(np.array(v.convert(b,a,p,y))-x)),'vector_checks')
                stats['negative_identity_max']=max(stats['negative_identity_max'],float(np.max(np.abs(B@x-A@x))))
        for p,fs in corners.items():
            a,b,d=sorted(fs)
            for x in VECTORS:
                y=v.convert(d,a,p,v.convert(b,d,p,v.convert(a,b,p,x)))
                check(np.max(np.abs(np.array(y)-x)),'corner_checks')
    assert stats['negative_identity_max']>TOL
    for args in ((6,0,(1,1,0),(1,0)),(0,1,(1,1,0),(1,0)),(0,0,(0,0,0),(1,0)),(0,2,(1,1,0),(float('nan'),0)),(0,2,(1,1,0),(1,))):
        try: v.convert(*args)
        except ValueError: stats['rejections']+=1
        else: raise AssertionError(args)
    return stats

if __name__=='__main__': print(json.dumps(science(),sort_keys=True))
