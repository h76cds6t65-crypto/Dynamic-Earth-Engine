"""Read-only spherical display shell from pinned Basemap mask bytes; not a DEM or physical grid."""
import gzip, hashlib, math, io
from collections import Counter
import numpy as np
RADIUS_M = 6371000.0
PALETTE = np.array([[36,89,130],[113,155,99],[66,137,172]],dtype=np.int32)
NROWS, NCOLS = 1080,2160

def decode(raw, expected_sha):
    if hashlib.sha256(raw).hexdigest()!=expected_sha: raise ValueError('source digest')
    if len(raw)>2_000_000: raise ValueError('compressed size')
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: buf=f.read(NROWS*NCOLS+1)
    if len(buf)!=NROWS*NCOLS: raise ValueError('mask shape')
    a=np.frombuffer(buf,dtype=np.uint8).reshape(NROWS,NCOLS)
    if np.any(a>2): raise ValueError('mask labels')
    return a

def weights():
    lat=np.deg2rad(np.linspace(-90,90,NROWS+1))
    return np.diff(np.sin(lat))*(2*math.pi/NCOLS)*RADIUS_M**2

def aggregate(a,step):
    if step not in (2,5): raise ValueError('step')
    if a.shape!=(NROWS,NCOLS) or not np.all((a>=0)&(a<=2)): raise ValueError('mask')
    n=step*6; nr=180//step; nc=360//step
    w=weights(); out=np.stack([((a==k)*w[:,None]).reshape(nr,n,nc,n).sum(axis=(1,3)) for k in range(3)],axis=-1)
    area=np.broadcast_to(w.reshape(nr,n).sum(axis=1)[:,None]*n,(nr,nc)).copy()
    return area,out/area[:,:,None]

def xyz(lat,lon):
    p,l=math.radians(lat),math.radians(lon); c=math.cos(p)
    return (RADIUS_M*c*math.cos(l),RADIUS_M*c*math.sin(l),RADIUS_M*math.sin(p))

def mesh(step):
    if step not in (2,5): raise ValueError('step')
    nr,nc=180//step,360//step
    verts=[(0.,0.,-RADIUS_M)]+[xyz(-90+r*step,-180+c*step) for r in range(1,nr) for c in range(nc)]+[(0.,0.,RADIUS_M)]
    def v(r,c):return 0 if r==0 else len(verts)-1 if r==nr else 1+(r-1)*nc+c%nc
    faces=[]; owners=[]
    for r in range(nr):
        for c in range(nc):
            a,b,d,e=v(r,c),v(r,c+1),v(r+1,c),v(r+1,c+1)
            f=[(a,e,d)] if r==0 else [(a,b,d)] if r==nr-1 else [(a,b,e),(a,e,d)]
            faces.extend(f); owners.extend([r*nc+c]*len(f))
    return np.array(verts),np.array(faces,dtype=np.int32),np.array(owners,dtype=np.int32)

def audit(v,f,owners,step):
    nr,nc=180//step,360//step
    if len(v)!=(nr-1)*nc+2 or len(f)!=2*(nr-1)*nc or len(owners)!=len(f): raise ValueError('counts')
    p,q,r=v[f[:,0]],v[f[:,1]],v[f[:,2]]; cross=np.cross(q-p,r-p)
    dots=np.einsum('ij,ij->i',cross,p+q+r)
    edges=Counter(); oriented=Counter()
    for a,b,c in f.tolist():
        for x,y in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((x,y)))]+=1;oriented[(x,y)]+=1
    rad=float(np.max(np.abs(np.linalg.norm(v,axis=1)-RADIUS_M)))
    counts=np.bincount(owners,minlength=nr*nc).reshape(nr,nc)
    if not (np.all(dots>0) and all(n==2 for n in edges.values()) and all(oriented[(b,a)]==n==1 for (a,b),n in oriented.items()) and len(v)-len(edges)+len(f)==2 and rad<=1e-8 and np.all(counts[[0,-1]]==1) and np.all(counts[1:-1]==2)):raise ValueError('mesh topology')
    return dict(vertices=len(v),faces=len(f),edges=len(edges),euler=2,open_edges=0,nonmanifold_edges=0,outward_faces=len(f),max_radius_error_m=rad,chord_area_m2=float(np.linalg.norm(cross,axis=1).sum()/2))

def sample(a,lat,lon):
    if not -90<=lat<=90 or not math.isfinite(lon): raise ValueError('coordinates')
    r=min(NROWS-1,int((lat+90)*6));c=int(((lon+180)%360)*6)%NCOLS
    return int(a[r,c])

def write_obj(path,v,f,owners,fractions):
    rgb=np.rint(fractions.reshape(-1,3)@PALETTE).astype(int)
    labels=['m_%02x%02x%02x'%tuple(c) for c in rgb]
    materials={name:tuple(c) for name,c in zip(labels,rgb)}
    mtl=path.with_suffix('.mtl')
    with open(mtl,'w',encoding='ascii',newline='\n') as out:
        for name,c in sorted(materials.items()):
            out.write('newmtl '+name+'\nKd %.9f %.9f %.9f\nillum 1\n\n'%tuple(x/255 for x in c))
    with open(path,'w',encoding='ascii',newline='\n') as out:
        out.write('# nominal sphere display, not elevation; owner row-major from south\nmtllib '+mtl.name+'\n')
        for p in v:out.write('v %.9f %.9f %.9f\n'%tuple(p))
        old=-1
        for tri,k in zip(f,owners):
            if k!=old:out.write(f'g cell_{k}\nusemtl {labels[k]}\n');old=k
            out.write('f %d %d %d\n'%tuple(tri+1))
