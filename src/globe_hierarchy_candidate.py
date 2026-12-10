"""Aligned 10/2 degree display hierarchy; not physical refinement."""
from collections import Counter
import math
import numpy as np
from src import globe_land_candidate as g
NR,NC=90,180
PR,PC=18,36
K=5

def parent(r,c):
    if type(r) is not int or type(c) is not int or not 0<=r<NR or not 0<=c<NC: raise ValueError('fine index')
    return (r//K)*PC+c//K

def children(p):
    if type(p) is not int or not 0<=p<PR*PC: raise ValueError('parent index')
    r,c=divmod(p,PC)
    return tuple((r*K+i)*NC+c*K+j for i in range(K) for j in range(K))

def hierarchy(area,fractions):
    if area.shape!=(NR,NC) or fractions.shape!=(NR,NC,3) or not np.isfinite(area).all() or not np.isfinite(fractions).all() or np.any(area<=0) or np.any(fractions<0) or np.max(abs(fractions.sum(axis=-1)-1))>1e-12: raise ValueError('areas')
    fine=area[:,:,None]*fractions
    coarse=fine.reshape(PR,K,PC,K,3).sum(axis=(1,3))
    return fine,coarse

def rectangle(r0,r1,c0,c1):
    if any(type(x) is not int for x in (r0,r1,c0,c1)) or not 0<=r0<=r1<NR or not 0<=c0<NC or not 0<=c1<NC: raise ValueError('rectangle')
    cols=range(c0,c1+1) if c0<=c1 else (*range(0,c1+1),*range(c0,NC))
    return tuple(r*NC+c for r in range(r0,r1+1) for c in cols)

def scan(r0,r1,c0,c1):
    return tuple(r*NC+c for r in range(NR) for c in range(NC) if r0<=r<=r1 and (c0<=c<=c1 if c0<=c1 else c>=c0 or c<=c1))

def point(lat,lon):
    if not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90: raise ValueError('coordinates')
    r=min(NR-1,int((lat+90)/2)); c=int(((lon+180)%360)/2)%NC
    return r*NC+c,parent(r,c)

def shell(selected, with_labels=False):
    selected=tuple(selected); fine=set(selected)
    if len(fine)!=len(selected) or any(type(p) is not int or not 0<=p<PR*PC for p in fine): raise ValueError('selection')
    verts=[]; ids={}; faces=[]; owners=[]; labels=[]
    def vertex(r,c):
        key=(r,0 if r in (0,NR) else c%NC)
        if key not in ids:
            ids[key]=len(verts);verts.append((0.,0.,(-1 if r==0 else 1)*g.RADIUS_M) if r in (0,NR) else g.xyz(-90+r*2,-180+(c%NC)*2))
        return ids[key]
    def emit(a,b,c,p,label):
        if len({a,b,c})<3: return
        faces.append((a,b,c));owners.append(p);labels.append(label)
    for p in range(PR*PC):
        r,c=divmod(p,PC);i,j=r*K,c*K
        if p in fine:
            for rr in range(i,i+K):
                for cc in range(j,j+K):
                    a,b,d,e=vertex(rr,cc),vertex(rr,cc+1),vertex(rr+1,cc),vertex(rr+1,cc+1)
                    emit(a,b,e,p,rr*NC+cc);emit(a,e,d,p,rr*NC+cc)
        else:
            # Counterclockwise lon-lat boundary, include subdivisions on refined neighbor.
            s=r>0 and (r-1)*PC+c in fine;n=r<PR-1 and (r+1)*PC+c in fine
            w=r*PC+(c-1)%PC in fine;e=r*PC+(c+1)%PC in fine
            ring=[vertex(i,j+x) for x in (range(K) if s else (0,))]+[vertex(i+x,j+K) for x in (range(K) if e else (0,))]+[vertex(i+K,j+K-x) for x in (range(K) if n else (0,))]+[vertex(i+K-x,j) for x in (range(K) if w else (0,))]
            center=len(verts);verts.append(g.xyz(-90+(i+K/2)*2,-180+(j+K/2)*2))
            for a,b in zip(ring,ring[1:]+ring[:1]):emit(center,a,b,p,-p-1)
    result=(np.array(verts),np.array(faces,dtype=np.int32),np.array(owners,dtype=np.int32))
    return (*result,np.array(labels,dtype=np.int32)) if with_labels else result

def audit(v,f,o):
    edges=Counter();ori=Counter()
    for a,b,c in f.tolist():
        for x,y in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((x,y)))]+=1;ori[(x,y)]+=1
    p,q,r=v[f[:,0]],v[f[:,1]],v[f[:,2]];cross=np.cross(q-p,r-p)
    residual=float(np.max(abs(np.linalg.norm(v,axis=1)-g.RADIUS_M)))
    if not (np.all(np.einsum('ij,ij->i',cross,p+q+r)>0) and all(n==2 for n in edges.values()) and all(n==ori[(b,a)]==1 for (a,b),n in ori.items()) and len(v)-len(edges)+len(f)==2 and residual<=1e-8 and set(o)==set(range(PR*PC)) and len(set(f.ravel()))==len(v)):raise ValueError('mixed shell topology')
    return dict(vertices=len(v),faces=len(f),edges=len(edges),euler=2,open_edges=0,nonmanifold_edges=0,max_radius_error_m=residual,chord_area_m2=float(np.linalg.norm(cross,axis=1).sum()/2))
