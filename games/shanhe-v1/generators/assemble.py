# 雲、行星圖、港口方向、組裝 world.json。全部程序生成；雲與行星紋理只是示意，不是照片
import numpy as np,cv2,json,math
rng=np.random.default_rng(4)
def lat3(P,seed,n=64):
    r=np.random.default_rng(seed);g=r.random((n,n,n),'f4');p=np.mod(P.astype('f8'),n);i=np.floor(p).astype('i4');f=(p-i).astype('f4');i%=n;f=f*f*(3-2*f);j=(i+1)%n
    a=lambda x,y,z:g[x[...,0],y[...,1],z[...,2]]
    c=lambda z:(a(i,i,z)*(1-f[...,0])+a(j,i,z)*f[...,0])*(1-f[...,1])+(a(i,j,z)*(1-f[...,0])+a(j,j,z)*f[...,0])*f[...,1]
    return c(i)*(1-f[...,2])+c(j)*f[...,2]
def fbm(P,s,o=6,lac=2.03,g=.52):
    v=0;a=1;t=0
    for k in range(o):v=v+a*lat3(P*lac**k+k*7.3,s+k);t+=a;a*=g
    return v/t
def ball(W,H):
    la=(np.arange(W)+.5)/W*2*np.pi;ph=(.5-(np.arange(H)+.5)/H)*np.pi;L,F=np.meshgrid(la,ph);return np.stack([np.cos(F)*np.cos(L),np.cos(F)*np.sin(L),np.sin(F)],-1).astype('f4'),F
Q,F=ball(1024,512);Q0=Q
w=np.stack([fbm(Q*2.1+k*3.1,10+k*20,4)-.5 for k in range(3)],-1);swirl=Q*np.array([1,1,1.9],'f4')+w*1.5
n=fbm(swirl*2.6,90,7);st=fbm(np.stack([swirl[...,0]*2.2,swirl[...,1]*2.2,swirl[...,2]*6],-1),150,6)
la=np.degrees(F);band=.55*np.exp(-((la-6)/9)**2)+.75*np.exp(-((np.abs(la)-50)/15)**2)-.35*np.exp(-((np.abs(la)-23)/9)**2)
fi=fbm(swirl*9,170,5);c=np.clip((n*.5+st*.32+fi*.18-.487+band*.075)*5.2,0,1);c=c*c*(3-2*c)*.94
cv2.imwrite('out/cloud.webp',(c*255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,70])
# 行星：畫在 160 px 圓盤上，光影留給畫面即時算
N=160;y,x=np.mgrid[0:N,0:N];X=(x-N/2+.5)/(N/2-1.5);Y=-(y-N/2+.5)/(N/2-1.5);r=np.hypot(X,Y);Z=np.sqrt(np.clip(1-r*r,0,1));al=np.clip((1-r)*(N/2)+.6,0,1)
def rot(t):return np.stack([X*math.cos(t)-Y*math.sin(t),X*math.sin(t)+Y*math.cos(t),Z],-1).astype('f4')
hexc=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],'f4')/255
def ramp(t,cs):
    t=np.clip(t,0,1)*(len(cs)-1);i=np.minimum(t.astype(int),len(cs)-2);f=(t-i)[...,None];C=np.array([hexc(c) for c in cs]);return C[i]*(1-f)+C[i+1]*f
def crater(P,n,s,seed):
    g=np.random.default_rng(seed);v=0
    for _ in range(n):
        d=g.normal(size=3);d/=np.linalg.norm(d);rr=s*g.random()**2+.03;q=np.arccos(np.clip(P@d.astype('f4'),-1,1))/rr;v=v+np.where(q<1,-.16*(1-q**4),np.where(q<1.35,.16*(1.35-q)/.35,0))
    return v
S={}
P=rot(.1);m=fbm(P*3.2,1);S['mercury']=ramp(np.clip((m-.5)*2.2+.5,0,1)+crater(P,46,.24,2),['#5b5148','#8f8172','#c7b8a2'])
P=rot(-.05);m=fbm(np.stack([P[...,0]*1.6,P[...,1]*5,P[...,2]*1.6],-1)+fbm(P*2,5,3)[...,None]*1.3,6);S['venus']=ramp((m-.5)*2.4+.55,['#b98a4a','#e0bd7c','#f3deb0'])
P=rot(.42);m=fbm(P*2.3+fbm(P*3,8,3)[...,None],9);v=(m-.5)*3+.55+crater(P,16,.12,4)*.5;q=ramp(v,['#5a2f22','#a4532f','#cf7f49','#e6ad78']);cap=np.clip((P[...,1]-.86+(m-.5)*.25)*14,0,1)[...,None];cap2=np.clip((-P[...,1]-.93+(m-.5)*.2)*14,0,1)[...,None];S['mars']=q*(1-cap)*(1-cap2)+np.array([.96,.95,.93])*np.clip(cap+cap2,0,1)
P=rot(.054);t=fbm(np.stack([P[...,0]*2.6,P[...,1]*9,P[...,2]*2.6],-1),12)-.5;yy=P[...,1]+t*.12;b=.5+.5*np.sin(yy*17+1.2*np.sin(yy*7));q=ramp(b+t*.5,['#a8683f','#c9976a','#e9d3b0','#f4e8d2']);d=np.hypot((P[...,0]+.22)/.17,(P[...,1]+.36)/.095);sp=np.clip(1.25-d,0,1)[...,None]*np.clip(P[...,2]*4,0,1)[...,None];S['jupiter']=q*(1-sp)+hexc('#b2502f')*sp
P=rot(.30);t=fbm(np.stack([P[...,0]*2,P[...,1]*9,P[...,2]*2],-1),15)-.5;yy=P[...,1]+t*.05;S['saturn']=ramp(.5+.4*np.sin(yy*13)+t*.3,['#b8955c','#d9bd84','#efdcae'])
P=rot(1.5);t=fbm(P*2,18)-.5;S['uranus']=ramp(.55+P[...,1]*.3+t*.25,['#7fb9c4','#a9d8dc','#d3eeec'])
P=rot(.45);t=fbm(np.stack([P[...,0]*2,P[...,1]*8,P[...,2]*2],-1),21)-.5;q=ramp(.5+.25*np.sin(P[...,1]*11)+t*1.1,['#1f4c93','#3c74bd','#79a9de']);S['neptune']=q
P=rot(0);m=fbm(P*1.9+3,24,5);ma=np.clip((m-.52)*9,0,1);S['moon']=ramp(.78-ma*.52+crater(P,60,.16,6)*.9+(fbm(P*9,27)-.5)*.3,['#5d5b56','#95928a','#d6d2c6'])
P=rot(.3);m=fbm(P*2.6,30);S['rock']=ramp((m-.5)*2.4+.5+crater(P,20,.4,7),['#4f453a','#8b7a64','#b9a787'])
im=np.zeros((N,N*len(S),4),'u1')
for i,(k,q) in enumerate(S.items()):
    q=np.clip(q*(.72+.28*Z[...,None]**.6),0,1);im[:,i*N:i*N+N,:3]=(q[...,::-1]*255).astype('u1');im[:,i*N:i*N+N,3]=(al*255).astype('u1')
cv2.imwrite('out/planets.webp',im,[cv2.IMWRITE_WEBP_QUALITY,84]);print(list(S))
# 示範範圍的方框邊緣：把被框線切到的縣整個拿掉，邊界就沿著自然的縣界走
def trim(d):
    xs=[v for c in d['C'] for v in c[2::2]];ys=[v for c in d['C'] for v in c[3::2]];from collections import Counter
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys);ex=set()
    for c in d['C']:
        if 0 not in c[:2]:continue
        p=list(zip(c[2::2],c[3::2]));L=sum(math.dist(a,b) for a,b in zip(p,p[1:]) if (a[1]<=y0+12 and b[1]<=y0+12) or (a[0]<=x0+12 and b[0]<=x0+12) or (a[0]>=x1-12 and b[0]>=x1-12) or (a[1]>=y1-12 and b[1]>=y1-12))
        if L>60:ex|=set(c[:2])-{0}
    keep=[i+1 for i in range(len(d['P'])) if i+1 not in ex];m={k:i+1 for i,k in enumerate(keep)};m[0]=0;caps=[r['cap'] for r in d['R'] if r];print('trim',len(ex),'caps lost',[c for c in caps if c in ex])
    from itertools import count
    d['P']=[d['P'][k-1] for k in keep];C=[]
    for c in d['C']:
        a,b=m.get(c[0],0),m.get(c[1],0)
        if a!=b:C.append([a,b]+c[2:])
    d['C']=C
    for r in d['R']:
        if r:r['cap']=m[r['cap']]
    d['T']=[dict(t,id=[m[k] for k in t['id'] if k in m]) for t in d['T'] if t['id'][0] in m and t['id'][-1] in m];d['vp']=m[d['vp']];d['head']=m[d['head']]
# 港口：找出離岸方向
d=json.load(open('world_v.json'));trim(d);C=cv2.imread('out/wcoast.webp',0).astype('f4');n=0
for p in d['P']:
    if not p['q']:continue
    X0,Y0=p['x'][0]/16,p['x'][1]/16;best=None
    for R in(2.2,3,4,5,6.5):
        for a in range(24):
            t=a*math.pi/12;u,v=X0+R*math.cos(t),Y0+R*math.sin(t);iv=C[min(2047,max(0,int(v*2))),int(u*2)%4096]
            if iv<121 and (best is None or iv<best[0]):best=(iv,u,v)
        if best:break
    if best:p['s']=[round(best[1]*16),round(best[2]*16)];n+=1
    else:p['q']=0
s=json.load(open('star3.json'));d['star']=s
pid=np.array([p['x'] for p in d['P']],'f8');d['O']=[v for o in d['O'] for v in o+[int(np.argmin(((pid-np.array(o[:2]))**2).sum(1)))+1]]
for p in d['P']:
    for k in('c','q'):
        if not p[k]:p.pop(k)
d['src']='地形、海岸、河流：Natural Earth、NASA Blue Marble、ETOPO1。鄰近恆星位置為真實資料。國家、縣界、縣名、人口、存糧、商路、聚落、河谷田塊為合成示範。'
json.dump(d,open('world.json','w'),ensure_ascii=False,separators=(',',':'));import os;print('ports',n,os.path.getsize('world.json')//1024,'KB',os.path.getsize('out/cloud.webp')//1024,os.path.getsize('out/planets.webp')//1024)
v=cv2.imread('out/cloud.webp',0);bg=np.full(im.shape[:2]+(3,),(40,30,16),'f4');a=im[...,3:]/255;cv2.imwrite('v.png',np.vstack([cv2.resize((bg*(1-a)+im[...,:3]*a).astype('u1'),(1440,160)),cv2.resize(cv2.cvtColor(v,cv2.COLOR_GRAY2BGR),(1440,720))]))
