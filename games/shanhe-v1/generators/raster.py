# 從 world.json 的縣界還原「每一格屬於哪一縣」，順便讀高度、海深、植被、起伏。只給 hazard.py 用
import json,sys,os,numpy as np,cv2
from scipy import ndimage as nd
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_];_cw=os.getcwd();os.chdir(HERE_)
from tex import *
D=json.load(open('../page/world.json'));P=D['P'];n=len(P);LON0,LON1,LAT0,LAT1,G=55.,160.,-14.,60.,.05;W=int((LON1-LON0)/G);H=int((LAT1-LAT0)/G)
g=lambda x,y:((x/32768*360-180-LON0)/G,(LAT1-(90-y/16384*180))/G)
def lay(sg):
    lab=np.full((H,W),-1,'i4')
    for c in D['C']:
        l,r=c[0],c[1];q=np.array(c[2:],'f8').reshape(-1,2);x,y=g(q[:,0],q[:,1])
        for i in range(len(x)-1):
            dx,dy=x[i+1]-x[i],y[i+1]-y[i];d=max(1e-6,np.hypot(dx,dy));m=max(2,int(d*2));t=(np.arange(m)+.5)/m;nx,ny=dy/d*.9*sg,-dx/d*.9*sg
            for k,s in((l,1),(r,-1)):
                a=np.clip((x[i]+dx*t+nx*s).astype(int),0,W-1);b=np.clip((y[i]+dy*t+ny*s).astype(int),0,H-1);lab[b,a]=k
    i=nd.distance_transform_edt(lab<0,return_distances=False,return_indices=True);return lab[i[0],i[1]]
best=None
for sg in(1,-1):
    L=lay(sg);ok=sum(L[int(y),int(x)]==k+1 for k,p in enumerate(P) for x,y in[g(*p['x'])]);print('側',sg,'縣中心落在自己縣裡',ok,'/',n)
    if best is None or ok>best[0]:best=(ok,L)
L=best[1];z=elev(W,H,LON0,LON1,LAT0,LAT1);b=cv2.resize(cv2.imread('out/fbase.webp'),(1,1))
km2=nd.sum(np.cos(np.radians(LAT1-(np.arange(H)+.5)*G))[:,None]*np.ones((1,W)),L,np.arange(1,n+1))*(G*111.2)**2
e=np.array([abs(km2[k]-P[k]['km'])/P[k]['km'] for k in range(n)]);print('面積差的中位數',round(float(np.median(e)),3),'差兩成以上',int((e>.2).sum()))
np.savez_compressed(HERE_+'/raster.npz',L=L.astype('i2'),z=z.astype('f4'),km2=km2)
