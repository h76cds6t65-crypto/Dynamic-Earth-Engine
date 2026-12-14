"""Fixed piecewise-constant bed, first-order mixed FV; offline only."""
from math import fsum,isfinite
from src.mixed_exchange_candidate import geometry,ghost,signal
from src.mixed_flux_candidate import _state
from src.swe_2d_candidate import normal_face

def face_flux(l,r,zl,zr,f,g):
    def local(v):
        h,x,y=v;return h,f.nx*x+f.ny*y,-f.ny*x+f.nx*y
    def world(v):
        m,n,t=v;return m,f.nx*n-f.ny*t,f.ny*n+f.nx*t
    a,b=normal_face(local(l),local(r),zl,zr,g);left,right=world(a),world(b)
    if a[0]!=b[0] or a[2]!=b[2] or not all(isfinite(x) for x in left+right):raise ArithmeticError('inconsistent shared flux')
    return left,right,max(signal(l,f,g),signal(r,f,g))

def rates(mesh,u,z,g,*,ghosts=None):
    ghosts={} if ghosts is None else ghosts
    if any(type(k) is not int or not 0<=k<len(mesh.faces) or mesh.faces[k][1] is not None for k in ghosts):raise ValueError('boundary face')
    ghosts={k:tuple(_state(v)) for k,v in ghosts.items()}
    if len(u)!=len(mesh.keys) or len(z)!=len(u) or not all(isfinite(v) for v in z) or not isfinite(g) or g<=0:raise ValueError('shape/bed/gravity')
    u=tuple(tuple(_state(v)) for v in u)
    speeds=[[] for _ in u]; faces=[]
    for k,(i,j,L,f) in enumerate(mesh.faces):
        l=u[i];r=u[j] if j is not None else (ghosts[k] if k in ghosts else ghost(l,f));zl=z[i];zr=z[j] if j is not None else zl
        left,right,s=face_flux(l,r,zl,zr,f,g)
        if j is None and k not in ghosts and left[0]!=0:raise ArithmeticError('wall mass')
        speeds[i].append(L*s)
        if j is not None:speeds[j].append(L*s)
        faces.append((i,j,L,left,right))
    rate=max(fsum(s)/a for s,a in zip(speeds,mesh.areas))
    if not isfinite(rate):raise ArithmeticError('CFL')
    return rate,tuple(faces)

def advance(mesh,u,dt,rate,faces):
    if not isfinite(dt) or dt<=0 or not isfinite(rate) or rate<0 or dt*rate>.4:raise ValueError('unsafe step')
    delta=[[] for _ in u];wall=[];bed=[];transfers=[]
    for i,j,L,l,r in faces:
        a=tuple(dt*L*x for x in l);b=tuple(dt*L*x for x in r)
        delta[i].append(tuple(-x for x in a))
        if j is None:wall.append(tuple(-x for x in a[1:]))
        else:
            delta[j].append(b);bed.append(tuple(b[k]-a[k] for k in (1,2)))
        transfers.append((i,j,a,b))
    out=tuple(tuple(v[k]+fsum(d[k] for d in delta[i])/mesh.areas[i] for k in range(3)) for i,v in enumerate(u))
    for v in out:_state(v)
    return out,tuple(transfers),tuple(fsum(v[k] for v in wall) for k in (0,1)),tuple(fsum(v[k] for v in bed) for k in (0,1))

def run(rows,cols,side_mm,refined,initial,z,duration,*,g=9.81,cfl=.35,cached=True):
    if not isfinite(duration) or duration<=0 or not isfinite(cfl) or not 0<cfl<=.4:raise ValueError('duration/CFL')
    mesh=geometry(rows,cols,side_mm,refined);u=tuple(tuple(_state(v)) for v in initial);z=tuple(z);t=0.;hist=[]
    while t<duration:
        if not cached and hist:mesh=geometry(rows,cols,side_mm,refined)
        rate,faces=rates(mesh,u,z,g);dt=min(duration-t,cfl/rate) if rate else duration-t
        if dt<=0 or t+dt==t or len(hist)>=10000:raise ArithmeticError('step budget')
        out,tr,wall,bed=advance(mesh,u,dt,rate,faces);hist.append((t,dt,dt*rate,u,out,tr,wall,bed));t+=dt;u=out
    return mesh,u,t,tuple(hist)
