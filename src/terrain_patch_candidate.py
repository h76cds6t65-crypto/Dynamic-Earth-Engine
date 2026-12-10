"""Offline conservative joint patch; no physical grid mutation."""
from collections import defaultdict
from fractions import Fraction as F
from math import cos,sin,pi
from src.terrain_refine_candidate import vertices,cross,sharp,rebuild
from src.terrain_normals_candidate import frac,normals
from src.terrain_diagnostic import require


def select(m,eligible,protected,budget):
    require(type(budget) is int and 0<=budget<=4,'patch budget')
    hits,_=sharp(m); allowed=set(hits)&set(eligible)-set(protected)
    def rc(o): return tuple(map(int,o[1:].split('c')))
    selected=[]
    while allowed and len(selected)<budget:
        frontier=sorted(o for o in allowed if not selected or any(sum(abs(a-b) for a,b in zip(rc(o),rc(p)))==1 for p in selected))
        if not frontier: break
        o=frontier[0]; selected.append(o); allowed.remove(o)
    return sorted(selected)


def patch(m,eligible=(),protected=(),budget=4,*,fit=False):
    sel=select(m,eligible,protected,budget)
    if not sel: return m,sel,{'solver':'NOOP','free':0,'shared_edges':0,'shared_corners':0}
    v=vertices(m); original=v.copy(); old=defaultdict(list); incident=defaultdict(set); edge_owners=defaultdict(set)
    for f,o in zip(m['faces'],m['owners']):
        old[o].append(tuple(f)); a,b,c=f
        for i in f: incident[i].add(o)
        edge_owners[tuple(sorted((a,b)))].add(o)
    S=set(sel); corners=sorted(i for i,owners in incident.items() if len(owners)==4 and owners<=S)
    free=list(corners); shared={}; radial={}; centers={}; fs=[]; os=[]
    def midpoint(a,b):
        i=len(v); v.append(tuple((x+y)/2 for x,y in zip(v[a],v[b]))); free.append(i); return i
    for e,owners in sorted(edge_owners.items()):
        if len(owners)==2 and owners<=S: shared[e]=midpoint(*e)
    for o,faces in old.items():
        if o not in S: fs.extend(faces); os.extend([o]*len(faces)); continue
        require(len(faces)==4 and len({f[2] for f in faces})==1,'one level only')
        center=centers[o]=faces[0][2]
        for a,b,c in faces: radial[a,c]=midpoint(a,c)
        for a,b,c in faces:
            p,q=radial[a,c],radial[b,c]; mid=shared.get(tuple(sorted((a,b))))
            new=[(a,b,q),(a,q,p),(p,q,c)] if mid is None else [(a,mid,q),(mid,b,q),(a,q,p),(p,q,c)]
            fs.extend(new); os.extend([o]*len(new))
    require(len(v)-len(original)<=20 and len(fs)-len(m['faces'])<=40,'patch geometry budget')
    weights=defaultdict(lambda:defaultdict(F)); targets={}
    for f,o in zip(fs,os):
        if o in S:
            area=cross(v,f)[2]/2
            for i in f: weights[o][i]+=area/3
    for o in sel:
        targets[o]=sum(cross(original,f)[2]*sum(original[i][2] for i in f)/6 for f in old[o])
    z0={i:v[i][2] for i in free}; side=m['side_mm']
    def assign(offset):
        for i,d in zip(free,offset): v[i]=(*v[i][:2],z0[i]+d)
        for o,c in centers.items():
            w=weights[o]; z=(targets[o]-sum(a*v[i][2] for i,a in w.items() if i!=c))/w[c]; v[c]=(*v[c][:2],z)
    assign([F(0)]*len(free)); solver='SUBDIVISION'
    if fit:
        import numpy as np
        from scipy.optimize import linprog
        # Only patch incident faces/edges are relevant. Exterior neighbor gradients fixed.
        edge_faces=defaultdict(list)
        for k,f in enumerate(fs):
            for a,b in zip(f,f[1:]+f[:1]): edge_faces[tuple(sorted((a,b)))].append(k)
        jumps=[tuple(ks) for ks in edge_faces.values() if len(ks)==2 and any(os[k] in S for k in ks)]
        active=sorted({k for pair in jumps for k in pair}|{k for k,o in enumerate(os) if o in S})
        ix={k:j for j,k in enumerate(active)}
        def gradient():
            cr=[cross(v,fs[k]) for k in active]; return np.array([[-float(a/c),-float(b/c)] for a,b,c in cr])
        g0=gradient(); c0=[v[c][2] for c in centers.values()]; gcols=[]; ccols=[]
        for j in range(len(free)):
            d=[F(0)]*len(free); d[j]=F(side); assign(d); gcols.append(gradient()-g0); ccols.append([float((v[c][2]-h)/side) for c,h in zip(centers.values(),c0)])
        assign([F(0)]*len(free)); G=np.stack(gcols,axis=-1); C=np.array(ccols).T
        A=[]; B=[]; cap=normals(m)[1]['max_slope']*(1.1*cos(pi/8)-1e-6)
        for k in range(8):
            u=np.array([cos(k*pi/4),sin(k*pi/4)])
            for f in active:
                if os[f] in S:
                    j=ix[f]; A.append([*(u@G[j]),0.]); B.append(cap-u@g0[j])
            for a,b in jumps:
                j,k=ix[a],ix[b]; A.append([*(u@(G[j]-G[k])),-1.]); B.append(-u@(g0[j]-g0[k]))
        lo,hi=frac(m['mesh_min_mm']),frac(m['mesh_max_mm'])
        for row,z in zip(C,c0): A.extend([[*row,0.],[*(-row),0.]]); B.extend([float((hi-z)/side),float((z-lo)/side)])
        bounds=[(float((lo-z0[i])/side),float((hi-z0[i])/side)) for i in free]+[(0,None)]
        res=linprog([0.]*len(free)+[1.],A_ub=A,b_ub=B,bounds=bounds,method='highs')
        solver='OPTIMAL' if res.success else 'LP_FAILED_'+str(res.status)
        if fit=='balanced':
            from scipy.optimize import minimize, LinearConstraint, Bounds
            from math import radians
            # Same slope constraints, independent of the minimax auxiliary variable.
            A0=np.array(A); B0=np.array(B); linear=A0[:,-1]==0
            pairs=np.array([(ix[a],ix[b]) for a,b in jumps]); inside=np.array([os[a]==os[b] and os[a] in S for a,b in jumps]);
            selangle=max(sharp(m)[1][o] for o in sel); globalangle=normals(m)[1]['max_angle_deg']
            lower=np.where(inside,cos(radians(max(0.,.9*selangle-.01))),cos(radians(max(0.,globalangle-.01))))
            def g(x): return g0+G@x
            def loss(x):
                v0=g(x); delta=v0[pairs[:,0]]-v0[pairs[:,1]]
                return float(np.mean(np.sum(delta*delta,axis=1))+1e-4*np.mean(x*x))
            def angle_constraints(x):
                v0=g(x); n=np.column_stack((-v0,np.ones(len(v0)))); n/=np.linalg.norm(n,axis=1)[:,None]
                return np.sum(n[pairs[:,0]]*n[pairs[:,1]],axis=1)-lower
            opt=minimize(loss,res.x[:-1] if res.success else np.zeros(len(free)),method='SLSQP',bounds=Bounds(*np.array(bounds[:-1]).T),constraints=[LinearConstraint(A0[linear,:-1],-np.inf,B0[linear]),{'type':'ineq','fun':angle_constraints}],options={'maxiter':300,'ftol':1e-10})
            solver='OPTIMAL' if opt.success else 'SLSQP_FAILED_'+str(opt.status)
            if opt.success: assign([F(round(x*side*1024),1024) for x in opt.x])
        elif res.success: assign([F(round(x*side*1024),1024) for x in res.x[:-1]])
    # Exterior unchanged exactly, including protected cells and entire patch boundary.
    for o,faces in old.items():
        if o not in S:
            require([f for f,k in zip(fs,os) if k==o]==faces,'outside faces')
            require(all(v[i]==original[i] for f in faces for i in f),'outside vertices')
    for e,owners in edge_owners.items():
        if owners&S and not(len(owners)==2 and owners<=S):
            require(all(v[i]==original[i] for i in e),'fixed seam')
    out=rebuild(m,v,fs,os)
    return out,sel,{'solver':solver,'free':len(free),'shared_edges':len(shared),'shared_corners':len(corners),'moved_shared_edges':sum(v[i][2]!=z0[i] for i in shared.values()),'moved_shared_corners':sum(v[i][2]!=z0[i] for i in corners)}
