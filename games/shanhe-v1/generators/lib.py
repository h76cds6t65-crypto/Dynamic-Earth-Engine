"""共用工具：雜訊、線條平滑、線條化簡、分區邊界取線。"""
from collections import defaultdict
import cv2
import numpy as np
from scipy import ndimage as nd


def noise(shape,cells,seed,oct=4):
    r=np.random.default_rng(seed);o=np.zeros(shape,'f4');amp=1
    for k in range(oct):
        g=r.random((max(2,shape[0]//cells+2),max(2,shape[1]//cells+2))).astype('f4')
        o+=amp*(cv2.resize(g,(shape[1],shape[0]),interpolation=cv2.INTER_CUBIC)-.5);amp*=.5;cells=max(2,cells//2)
    return o


def smooth(P,sg,closed=False,it=1):
    P=np.asarray(P,'f8')
    if len(P)<4:return P
    if closed: return np.stack([nd.gaussian_filter1d(P[:,k],sg,mode='wrap') for k in (0,1)],1)
    p0,p1=P[0].copy(),P[-1].copy();n=int(3*sg)+1
    E=np.vstack([2*p0-P[1:n+1][::-1],P,2*p1-P[-n-1:-1][::-1]]) if len(P)>n+1 else P
    k=n if len(P)>n+1 else 0
    S=np.stack([nd.gaussian_filter1d(E[:,c],sg,mode='nearest') for c in (0,1)],1)[k:k+len(P)]
    t=np.minimum(np.arange(len(P)),np.arange(len(P))[::-1]).clip(0,3)/3
    S=S*t[:,None]+P*(1-t[:,None]);S[0]=p0;S[-1]=p1;return S
def dp(P,eps):
    P=np.asarray(P,'f4');n=len(P);keep=np.zeros(n,bool);keep[0]=keep[-1]=1;st=[(0,n-1)]
    while st:
        i,j=st.pop()
        if j<=i+1:continue
        d=P[j]-P[i];L=np.hypot(*d);q=P[i+1:j]-P[i]
        D=np.abs(d[0]*q[:,1]-d[1]*q[:,0])/L if L>1e-6 else np.hypot(q[:,0],q[:,1])
        k=int(D.argmax())
        if D[k]>eps:k+=i+1;keep[k]=1;st+=[(i,k),(k,j)]
    return keep


def chains(L,sg=1.6,eps=.13):
    h_,w_=L.shape;P=np.pad(L,1,constant_values=-1)
    adj=defaultdict(list)
    ys,xs=np.nonzero(P[1:-1,1:-1]!=P[1:-1,2:])   # vertical edge right of (y,x)
    for y,x in zip(ys,xs):
        if x==w_-1:continue
        adj[(x+1,y)].append(((x+1,y+1),L[y,x+1],L[y,x]));adj[(x+1,y+1)].append(((x+1,y),L[y,x],L[y,x+1]))
    ys,xs=np.nonzero(P[1:-1,1:-1]!=P[2:,1:-1])
    for y,x in zip(ys,xs):
        if y==h_-1:continue
        adj[(x,y+1)].append(((x+1,y+1),L[y,x],L[y+1,x]));adj[(x+1,y+1)].append(((x,y+1),L[y+1,x],L[y,x]))
    used=set();out=[]
    def walk(a,e):
        pts=[a];b,l,r=e;pa=a
        while True:
            used.add((pa,b));used.add((b,pa));pts.append(b)
            if len(adj[b])!=2 or b==a:break
            n=[q for q in adj[b] if q[0]!=pa]
            if not n:break
            pa,b=b,n[0][0]
        return pts,int(l),int(r)
    J=[k for k,v in adj.items() if len(v)!=2]
    for k in J:
        for e in adj[k]:
            if (k,e[0]) not in used:out.append(walk(k,e))
    for k in list(adj):
        for e in adj[k]:
            if (k,e[0]) not in used:out.append(walk(k,e))
    res=[]
    for p,l,r in out:
        c=p[0]==p[-1];q=np.array(p,'f8')
        s=smooth(q[:-1],sg,True) if c and len(q)>8 else smooth(q,sg)
        if c and len(q)>8:s=np.vstack([s,s[:1]])
        k=dp(s,eps) if not c else np.concatenate([[True],dp(s[1:],eps)])
        res.append((s[k],l,r))
    return res
