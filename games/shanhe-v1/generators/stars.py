import numpy as np,cv2,json,math,random,sys
from scipy import ndimage as nd
from scipy.spatial import Delaunay,cKDTree
from collections import defaultdict
from starlist import rows
from lib import chains
S=rows();R=random.Random(8);LY=.0197;q=1/LY/4096
P=[(.5,.5)]+[(.5+q*d*math.cos(math.radians(a)),.5-q*d*math.sin(math.radians(a))) for _,a,_,d,_,_,_ in S];P=np.array(P);T=Delaunay(P);E=set()
for a,b,c in T.simplices:
    for i,j in((a,b),(b,c),(a,c)):E.add((min(i,j),max(i,j)))
dd=lambda i,j:float(np.hypot(*(P[i]-P[j])))
par=list(range(len(P)));keep=[]
def f(x):
    while par[x]!=x:x=par[x]
    return x
for i,j in sorted(E,key=lambda e:dd(*e)):
    if f(i)!=f(j):par[f(i)]=f(j);keep.append((int(i),int(j)))
    elif R.random()<.36 and dd(i,j)<.10:keep.append((int(i),int(j)))
g=defaultdict(list)
for i,j in keep:g[i].append(j);g[j].append(i)
N=['太陽']+[r[0] for r in S];ix={n:i for i,n in enumerate(N)}
own=[0]*len(P);seeds=[0,ix['織女星'],ix['大角星'],ix['北落師門'],ix['北河三']];lim=[13,13,13,12,12];n=[0]*5;Q=[(s,k+1) for k,s in enumerate(seeds)]
while Q:
    i,k=Q.pop(0)
    if own[i] or n[k-1]>=lim[k-1]:continue
    own[i]=k;n[k-1]+=1;Q+=[(j,k) for j in sorted(g[i],key=lambda j:dd(i,j)) if not own[j]]
hop=[99]*len(P);hop[0]=0;Q=[0]
while Q:
    i=Q.pop(0)
    for j in g[i]:
        if hop[j]>hop[i]+1:hop[j]=hop[i]+1;Q.append(j)
G=512;yy,xx=np.mgrid[0:G,0:G];tr=cKDTree(P*G);d,k=tr.query(np.stack([xx.ravel()+.5,yy.ravel()+.5],1));L=np.array(own)[k].reshape(G,G);d=d.reshape(G,G)
rad=np.where(np.hypot(xx-G/2,yy-G/2)<60,17,30);L[d>rad]=0
F=np.stack([cv2.GaussianBlur((L==c).astype('f4'),(0,0),5.5) for c in range(6)]);L=F.argmax(0)
SP={'G':0,'K':1,'A':2,'F':2,'M':3,'L':4,'D':5};big={'大角星','北河三'}
L[0,:]=L[-1,:]=0;L[:,0]=L[:,-1]=0;C=[[int(l),int(r)]+[int(round(v/G*4096)) for p in c for v in p] for c,l,r in chains(L,9,.30)]
st=dict(P=[[round(x*4096),round(y*4096),own[i],N[i],hop[i],0 if i==0 else 6 if N[i] in big else SP[S[i-1][4]]] for i,(x,y) in enumerate(P.tolist())],E=keep,C=C,ly=LY,X=[[0,1,1,0]]+[[r[3],1 if r[0]=='南門二' else None if r[0] in('天倉五','HD102365') else r[6],None,int(r[5])] for r in S])
json.dump(st,open('star3.json','w'),ensure_ascii=False,separators=(',',':'));print(len(P),len(keep),n,max(hop),str(C[0])[:200],len(C))
im=np.zeros((900,900,3),'u1');pal=[(40,40,30),(52,165,211),(184,120,125),(67,90,198),(148,162,63),(176,139,181)]
s=900/G;im[:]=np.array(pal,'u1')[cv2.resize(L.astype('u1'),(900,900),interpolation=0)]//2
for i,j in keep:cv2.line(im,tuple(int(v*900) for v in P[i]),tuple(int(v*900) for v in P[j]),(200,220,200),1,cv2.LINE_AA)
for i,p in enumerate(P):cv2.circle(im,tuple(int(v*900) for v in p),4,pal[own[i]] if own[i] else (200,200,200),-1,cv2.LINE_AA)
cv2.imwrite('stars_check.png',im)
