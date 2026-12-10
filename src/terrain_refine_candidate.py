"""Local display-only refinement with explicit eligibility and exact geometry."""
from collections import Counter,defaultdict
from math import acos,degrees,fsum,sqrt
from fractions import Fraction as F
from src.terrain_normals_candidate import frac,normals
from src.terrain_diagnostic import pair,require


def vertices(m): return [tuple(map(frac,p)) for p in m['vertices']]


def cross(v,f):
    p,q,r=(v[i] for i in f); a=[y-x for x,y in zip(p,q)]; b=[y-x for x,y in zip(p,r)]
    return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))


def sharp(m,threshold=30.):
    v=vertices(m); edges={}; hits=set(); angles=defaultdict(list)
    for f,owner in zip(m['faces'],m['owners']):
        c=tuple(map(float,cross(v,f))); d=sqrt(fsum(x*x for x in c)); n=tuple(x/d for x in c)
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)))
            if key not in edges: edges[key]=(n,owner); continue
            other,o=edges[key]; ang=degrees(acos(max(-1.,min(1.,fsum(x*y for x,y in zip(n,other))))))
            if o==owner: angles[o].append(ang)
            if ang>=threshold: hits.update((o,owner))
    return sorted(hits),{k:max(a) for k,a in angles.items()}


def rebuild(m,v,faces,owners):
    edges=Counter(); areas=defaultdict(F); integrals=defaultdict(F)
    for f,o in zip(faces,owners):
        a=cross(v,f)[2]/2; require(a>0,'upward face')
        areas[o]+=a; integrals[o]+=a*sum(v[i][2] for i in f)/3
        for i,j in zip(f,f[1:]+f[:1]): edges[i,j]+=1
    unique={tuple(sorted(e)) for e in edges}; boundary=0
    for i,j in unique:
        counts=(edges[i,j],edges[j,i]); require(counts in ((1,1),(0,1),(1,0)),'edge topology')
        boundary+=sum(counts)==1
    keys=[f'r{r}c{c}' for r in range(m['rows']) for c in range(m['cols'])]
    require([pair(areas[k]) for k in keys]==m['cell_area_mm2'] and [pair(integrals[k]) for k in keys]==m['cell_integral_mm3'],'cell integral')
    require(boundary==m['boundary_edges'] and len(v)-len(unique)+len(faces)==1,'disk topology')
    lo=min(p[2] for p in v); hi=max(p[2] for p in v)
    return dict(m,vertices=[[pair(x) for x in p] for p in v],faces=faces,owners=owners,edge_count=len(unique),mesh_min_mm=pair(lo),mesh_max_mm=pair(hi),overshoot_mm=pair(max(F(0),m['source_min_mm']-lo,hi-m['source_max_mm'])))


def refine(m,eligible=(),protected=(),budget=4,*,smooth=False,fit=False):
    require(type(budget) is int and 0<=budget<=4,'refinement budget')
    hits,_=sharp(m); selected=sorted(set(hits)&set(eligible)-set(protected))[:budget]
    if not selected: return m,selected
    v=vertices(m); fs=[]; os=[]; cells=defaultdict(list)
    cap=normals(m)[1]['max_slope'] if fit else None
    for f,o in zip(m['faces'],m['owners']): cells[o].append(tuple(f))
    for o,old in cells.items():
        if o not in selected: fs.extend(old); os.extend([o]*len(old)); continue
        require(len(old)==4 and len({f[2] for f in old})==1,'one level only')
        center=old[0][2]; corners=[f[0] for f in old]; mid={}
        delta=(v[center][2]-sum(v[i][2] for i in corners)/4)/12 if smooth else F(0)
        for i in corners:
            x,y,z=((a+b)/2 for a,b in zip(v[i],v[center])); mid[i]=len(v); v.append((x,y,z+delta))
        new=[]
        for a,b,c in old:
            p,q=mid[a],mid[b]; new.extend(((a,b,q),(a,q,p),(p,q,c)))
        area=lambda f:cross(v,f)[2]/2
        target=sum(area(f)*sum(v[i][2] for i in f)/3 for f in old)
        total=sum(area(f)*sum(v[i][2] for i in f)/3 for f in new)
        weight=sum(area(f)/3 for f in new if center in f)
        x,y,z=v[center]; v[center]=(x,y,z+(target-total)/weight)
        if fit:
            fit_ring(m,v,new,center,tuple(mid.values()),target,cap)
        fs.extend(new); os.extend([o]*len(new))
    return rebuild(m,v,fs,os),selected


def fit_ring(m,v,faces,center,mids,target,cap):
    from scipy.optimize import linprog
    from math import cos,sin,pi
    import numpy as np
    side=m['side_mm']; area=lambda f:cross(v,f)[2]/2
    weights=defaultdict(F)
    for f in faces:
        for i in f: weights[i]+=area(f)/3
    original={i:v[i][2] for i in mids}
    def assign(offset):
        for i,d in zip(mids,offset):
            x,y,z=v[i]; v[i]=(x,y,original[i]+d)
        x,y,z=v[center]; v[center]=(x,y,(target-sum(w*v[i][2] for i,w in weights.items() if i!=center))/weights[center])
    def gradients():
        rows=[cross(v,f) for f in faces]
        return np.array([[-float(c[0]/c[2]),-float(c[1]/c[2])] for c in rows])
    assign([F(0)]*4); g0=gradients(); c0=v[center][2]; cols=[]; ccols=[]
    for k in range(4):
        d=[F(0)]*4; d[k]=F(side); assign(d); cols.append(gradients()-g0); ccols.append(float((v[center][2]-c0)/side))
    assign([F(0)]*4); coeff=np.stack(cols,axis=-1); edges={}; jumps=[]
    for k,f in enumerate(faces):
        for i,j in zip(f,f[1:]+f[:1]):
            e=tuple(sorted((i,j)))
            if e in edges: jumps.append((k,edges[e]))
            else: edges[e]=k
    A=[]; B=[]; bound=cap*(1.1*cos(pi/8)-1e-6)
    for k in range(8):
        u=np.array([cos(k*pi/4),sin(k*pi/4)])
        for p in range(len(faces)):
            A.append([*(u@coeff[p]),0.]); B.append(bound-u@g0[p])
        for p,q in jumps:
            A.append([*(u@(coeff[p]-coeff[q])),-1.]); B.append(-u@(g0[p]-g0[q]))
    lo,hi=frac(m['mesh_min_mm']),frac(m['mesh_max_mm'])
    A.extend([[*ccols,0.],[-x for x in ccols]+[0.]])
    B.extend([float((hi-c0)/side),float((c0-lo)/side)])
    bounds=[(float((lo-original[i])/side),float((hi-original[i])/side)) for i in mids]+[(0,None)]
    result=linprog([0.,0.,0.,0.,1.],A_ub=A,b_ub=B,bounds=bounds,method='highs')
    if result.success: assign([F(round(x*side*1024),1024) for x in result.x[:4]])
