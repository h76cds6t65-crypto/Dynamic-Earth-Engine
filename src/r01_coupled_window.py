"""Research-only common-factor water/momentum/suspension flux replacement."""
from fractions import Fraction as F
from src.r01_matched_flux import compare
from src.r01_e018_bridge import NG
from src.m1_acscs import require


def aggregate(mesh, run):
    # net four-vector plus gross water and sediment in both directions
    out=[]
    for k,(i,j,_,_) in enumerate(mesh.faces):
        vs=tuple(row[2][k][2] for row in run.log)
        net=tuple(sum(v[d] for v in vs) for d in range(4))
        gross=tuple(sum(max(sign*v[d],F(0)) for v in vs) for d in (0,3) for sign in (1,-1))
        out.append((net,gross))
    return tuple(out)


def aggregate_fused(mesh, run):
    """Alternative one-pass accumulation; exact equivalence required."""
    out=[]
    for k,_ in enumerate(mesh.faces):
        net=[F(0)]*4;gross=[F(0)]*4
        for row in run.log:
            v=row[2][k][2]
            for d in range(4):net[d]+=v[d]
            for off,d in ((0,0),(2,3)):
                if v[d]>0:gross[off]+=v[d]
                elif v[d]<0:gross[off+1]-=v[d]
        out.append((tuple(net),tuple(gross)))
    return tuple(out)


def cap_division(slack,change):
    require(slack>=0,'infeasible baseline')
    return min(F(1),slack/-change) if change<0 else F(1)


def cap(slack,change):
    require(slack>=0,'infeasible baseline')
    if change>=0 or slack>=-change:
        return F(1)
    return slack/-change


def coupled(s,low,ref,window_ns,*,all_interior=False):
    require(len(low.log)*low.dt_ns==len(ref.log)*ref.dt_ns==window_ns,'one window')
    compare(s,low,ref,window_ns)
    m=s.mesh; x=low.initial; base=low.log[-1][1]
    require(all(v[0]>0 for v in x+base),'fully wet only')
    cmin=min(v[3]/v[0] for v in x);cmax=max(v[3]/v[0] for v in x)
    l,r=aggregate_fused(m,low),aggregate_fused(m,ref)
    strips={k for _,_,_,k,_ in s.strips}
    chosen={k for k in strips if any(abs(a-b)*NG>=1 for a,b in zip(l[k][1][2:],r[k][1][2:]))}
    if all_interior:
        chosen={k for k,(_,j,_,_) in enumerate(m.faces) if j is not None}
    delta=[[F(0)]*4 for _ in x]; gross=[[F(0)]*2 for _ in x]; dg=[[F(0)]*2 for _ in x]
    reconstructed=[list(v) for v in x]
    for k,(i,j,_,_) in enumerate(m.faces):
        a,g=l[k];b,h=r[k] if k in chosen else l[k]
        for d in range(4):
            reconstructed[i][d]-=a[d];delta[i][d]-=b[d]-a[d]
            if j is not None:
                reconstructed[j][d]+=a[d];delta[j][d]+=b[d]-a[d]
        if j is not None:
            for d in range(2):
                for off,owner in enumerate((i,j)):
                    q=2*d+off;gross[owner][d]+=g[q];dg[owner][d]+=h[q]-g[q]
    require(tuple(map(tuple,reconstructed))==base,'baseline reconstruction')
    alpha=F(1)
    for a,b,d,g,h in zip(x,base,delta,gross,dg,strict=True):
        constraints=((b[0]/2,d[0]),(b[3],d[3]),(b[3]-cmin*b[0],d[3]-cmin*d[0]),(cmax*b[0]-b[3],cmax*d[0]-d[3]),(a[0]-g[0],-h[0]),(a[3]-g[1],-h[1]))
        for slack,change in constraints:alpha=min(alpha,cap(slack,change))
    final=tuple(tuple(v+alpha*q for v,q in zip(b,d)) for b,d in zip(base,delta))
    receipts=[];audit=[list(v) for v in x]
    for k,(i,j,_,_) in enumerate(m.faces):
        a,g=l[k];b,h=r[k] if k in chosen else l[k]
        z=tuple(v+alpha*(w-v) for v,w in zip(a,b));p=tuple(v+alpha*(w-v) for v,w in zip(g,h))
        require(z[0]==p[0]-p[1] and z[3]==p[2]-p[3],'gross/net')
        for d,v in enumerate(z):
            audit[i][d]-=v
            if j is not None:audit[j][d]+=v
        receipts.append((i,j,z,p,tuple(w-v for w,v in zip(r[k][0],z))))
    require(tuple(map(tuple,audit))==final,'candidate reconstruction')
    for a,b,g,h in zip(x,final,gross,dg):
        require(b[0]>0 and cmin*b[0]<=b[3]<=cmax*b[0] and g[0]+alpha*h[0]<=a[0] and g[1]+alpha*h[1]<=a[3],'candidate bounds')
    return final,tuple(receipts),alpha,len(chosen)
