"""Offline display constraint and area-weighted normals; no authority writes."""
from fractions import Fraction as F
from math import sqrt,acos,degrees,fsum
from src.terrain_mesh_candidate import mesh,obj


def frac(v): return F(*map(int,v))


def limit(base, *, slope_limit=None):
    from scipy.optimize import linprog
    from scipy.sparse import lil_matrix
    nr,nc=base['rows'],base['cols']; side=base['side_mm']; n=(nr+1)*(nc+1)
    z=[frac(v)/side**2 for v in base['cell_integral_mm3']]
    old=[frac(v[2]) for v in base['vertices'][:n]]
    gx=z[1]-z[0]; gy=z[nc]-z[0]
    if all(v==z[0]+(i%nc)*gx+(i//nc)*gy for i,v in enumerate(z)):
        return base,'AFFINE_UNCHANGED'
    t=frac(base['overshoot_mm'])/2; lo=min(z)-t; hi=max(z)+t
    # Shift coordinates to reduce conditioning issues; L1 distance to baseline.
    origin=min(z); l=float(lo-origin); h=float(hi-origin)
    a=lil_matrix((2*n+2*len(z),2*n)); b=[]
    for i,v in enumerate(old):
        a[2*i,i]=1; a[2*i,n+i]=-1; b.append(float(v-origin))
        a[2*i+1,i]=-1; a[2*i+1,n+i]=-1; b.append(float(origin-v))
    for k,v in enumerate(z):
        i=(k//nc)*(nc+1)+k%nc
        for j in (i,i+1,i+nc+1,i+nc+2): a[2*n+2*k,j]=1; a[2*n+2*k+1,j]=-1
        b.extend((float(6*(v-origin)-2*(lo-origin)),float(2*(hi-origin)-6*(v-origin))))
    a=a.tocsr()
    if slope_limit is not None:
        from scipy.sparse import vstack, coo_matrix
        from math import cos,sin,pi
        cap=slope_limit*(1.1*cos(pi/8)-1e-6)
        xy=[tuple(float(frac(q)) for q in v[:2]) for v in base['vertices']]
        ri=[]; ci=[]; data=[]; rhs=[]
        for face in base['faces']:
            p,q,r=(xy[i] for i in face); x1,y1=q[0]-p[0],q[1]-p[1]; x2,y2=r[0]-p[0],r[1]-p[1]; det=x1*y2-x2*y1
            for k in range(8):
                ux,uy=cos(k*pi/4),sin(k*pi/4)
                w1=(ux*y2-uy*x2)/det; w2=(-ux*y1+uy*x1)/det
                constant=0.; coeff={}
                for i,w in zip(face,(-w1-w2,w1,w2)):
                    if i<n: coeff[i]=coeff.get(i,0.)+w
                    else:
                        cell=i-n; j=(cell//nc)*(nc+1)+cell%nc
                        constant+=w*float(3*(z[cell]-origin))
                        for v in (j,j+1,j+nc+1,j+nc+2): coeff[v]=coeff.get(v,0.)-.5*w
                for i,v in coeff.items():
                    ri.append(len(rhs)); ci.append(i); data.append(v)
                rhs.append(cap-constant)
        a=vstack((a,coo_matrix((data,(ri,ci)),shape=(len(rhs),2*n)).tocsr()),format='csr'); b+=rhs
    result=linprog([0.]*n+[1.]*n,A_ub=a,b_ub=b,bounds=[(l,h)]*n+[(0,None)]*n,method='highs')
    if not result.success: return base,'CONSTRAINT_NOT_MET'
    corners=tuple(origin+F(round(x*1024),1024) for x in result.x[:n])
    out=mesh([[int(v) for v in z[r*nc:(r+1)*nc]] for r in range(nr)],side,corner_heights=corners)
    if frac(out['overshoot_mm'])>t+F(2,1000): return base,'ROUNDING_GATE_FAIL'
    for k in ('source_hash','version','tick_ns','synthetic'):
        if k in base: out[k]=base[k]
    return out,'LIMITED'


def normals(m):
    v=[tuple(map(frac,p)) for p in m['vertices']]; acc=[[F(0)]*3 for _ in v]; fn=[]; slopes=[]; edges={}; angles=[]
    def unit(a):
        b=tuple(map(float,a)); length=sqrt(fsum(x*x for x in b)); return tuple(x/length for x in b)
    for f in m['faces']:
        p,q,r=(v[i] for i in f); a=[y-x for x,y in zip(p,q)]; b=[y-x for x,y in zip(p,r)]
        cross=tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
        assert cross[2]>0
        u=unit(cross); fn.append(u); slopes.append(sqrt(float((cross[0]**2+cross[1]**2)/cross[2]**2)))
        for i in f:
            for k in range(3): acc[i][k]+=cross[k]
        for i,j in zip(f,f[1:]+f[:1]):
            edge=tuple(sorted((i,j)))
            if edge in edges: angles.append(degrees(acos(max(-1.,min(1.,fsum(x*y for x,y in zip(u,edges[edge])))))))
            else: edges[edge]=u
    vn=tuple(map(unit,acc)); err=max(abs(fsum(x*x for x in u)-1) for u in vn)
    assert err<=1e-12 and min(u[2] for u in vn)>0
    return vn,dict(max_slope=max(slopes),mean_angle_deg=fsum(angles)/len(angles),max_angle_deg=max(angles),normal_error=err)


def normal_obj(m,vn):
    out=[]; added=False
    for line in obj(m).splitlines():
        if line.startswith('g ') and not added:
            out.extend('vn '+' '.join(f'{x:.12f}' for x in v) for v in vn); out.append('s 1'); added=True
        if line.startswith('f '): line='f '+' '.join(f'{x}//{x}' for x in line.split()[1:])
        out.append(line)
    return '\n'.join(out)+'\n'
