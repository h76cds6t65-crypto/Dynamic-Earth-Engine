# 真實地形上的示範郡縣、架空勢力、真河網、聚落。座標單位：等距圓柱 2048x1024，再乘 16 取整
import numpy as np,cv2,heapq,json,random,math,sys
from collections import defaultdict
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from tex import *
from lib import noise,smooth,dp,chains
rng=np.random.default_rng(5);R=random.Random(11)
I=lambda P:[int(round(v*16)) for p in P for v in p]
G=.05;W=int((LON1-LON0)/G);H=int((LAT1-LAT0)/G);px=lambda lo,la:((lo+180)/360*2048,(90-la)/180*1024);g2p=lambda x,y:px(LON0+x*G,LAT1-y*G)
lm=mask(W,H,LON0,LON1,LAT0,LAT1,3);land=lm>.5;z=elev(W,H,LON0,LON1,LAT0,LAT1)/1000;h=np.where(land,np.maximum(z,.005),-.01)
b=cv2.resize(cv2.imread('out/fbase.webp'),(W,H),interpolation=cv2.INTER_AREA).astype('f4')/255;BASE=b.copy();green=np.clip((b[...,1]-b[...,2])*6+.25,0,1);green=cv2.GaussianBlur(green,(0,0),4)
sh=cv2.resize(cv2.imread('out/fshade.webp',0),(W,H),interpolation=cv2.INTER_AREA).astype('f4');rough=np.sqrt(np.maximum(cv2.GaussianBlur((sh-128)**2,(0,0),4),0))/40
snow=cv2.GaussianBlur(np.clip((b.min(2)-.62)*5,0,1),(0,0),3)
# ---- 真河
RV=[(p,g) for p,g in geo('ne_10m_rivers_lake_centerlines.geojson')];lines=lambda g:[g['coordinates']] if g['type']=='LineString' else [l for l in g['coordinates'] if l]
rk=np.zeros((H,W),'f4');rv=[]
for p,g in RV:
    r=p['scalerank'];k=3 if r<=2 else 2 if r<=5 else 1 if r<=7 else 0
    for l in lines(g):
        q=np.array(l,'f8')[:,:2];ins=(q[:,0]>LON0)&(q[:,0]<LON1)&(q[:,1]>LAT0)&(q[:,1]<LAT1)
        if ins.any():
            t=np.round(np.stack([(q[:,0]-LON0)/G,(LAT1-q[:,1])/G],1)*16).astype('i4');cv2.polylines(m_:=np.zeros((H,W),'u1'),[t],False,1,1,cv2.LINE_8,4);rk=np.maximum(rk,m_*(4-min(3,r/3)))
        elif r>3:continue
        P=np.stack(px(q[:,0],q[:,1]),1)
        for s_ in range(0,len(P)-1,400):
            S_=P[s_:s_+401]
            if len(S_)<2:continue
            e=dp(S_,.05 if ins.any() else .16);rv.append((k,S_[e],p['name_en'] or p['name'] or ''))
print('rivers',len(rv),sum(len(v[1]) for v in rv))
near=np.exp(-nd.distance_transform_edt(rk<.5)*G/.7)*1.0
hab=np.clip(green*1.15-snow-np.clip(h-1.2,0,3)*.32-rough*.22+near*.45,0,1.4)*land;hab=cv2.GaussianBlur(hab.astype('f4'),(0,0),3)
# ---- 郡縣種子：宜居處小、荒漠高原大
lab,n=nd.label(land);cnt=np.bincount(lab.ravel());cnt[0]=0;reg=np.isin(lab,np.flatnonzero(cnt>38))
edge=np.zeros_like(reg);edge[2:-2,2:-2]=1;reg&=edge
yy,xx=np.nonzero(reg);o=np.argsort(-(hab[yy,xx]+rng.random(len(yy))*.7+near[yy,xx]*.5));occ=np.zeros((H,W),'u1');seeds=[]
for i in o:
    y,x=yy[i],xx[i]
    if occ[y,x]:continue
    r=(1.62+3.9*(1-min(1,hab[y,x]/.75))**1.3)/G;seeds.append((x,y));cv2.circle(occ,(int(x),int(y)),int(r),1,-1)
print('seeds',len(seeds))
L=np.zeros((H,W),'i4');D=np.full((H,W),1e9);Q=[]
for k,(x,y) in enumerate(seeds,1):D[y,x]=0;heapq.heappush(Q,(0,int(x),int(y),k))
cost=1+rough*1.6+np.clip(noise((H,W),22,9,3),-.4,.6)*1.3;big=rk>=2.0
while Q:
    d,x,y,k=heapq.heappop(Q)
    if L[y,x]:continue
    L[y,x]=k
    for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
        X,Y=x+dx,y+dy
        if 0<=X<W and 0<=Y<H and reg[Y,X] and not L[Y,X]:
            q=d+max(.25,cost[Y,X])+(14 if big[Y,X] and not big[y,x] else 0)
            if q<D[Y,X]:D[Y,X]=q;heapq.heappush(Q,(q,X,Y,k))
for _ in range(3):
    c=np.bincount(L.ravel(),minlength=len(seeds)+1)
    for k in np.flatnonzero((c>0)&(c<330)):
        if k==0:continue
        ys,xs=np.nonzero(L==k);a,bx=slice(max(ys.min()-2,0),ys.max()+3),slice(max(xs.min()-2,0),xs.max()+3);m=L[a,bx]==k;bb=nd.binary_dilation(m)&~m;q=L[a,bx][bb];q=q[q>0]
        if len(q):L[a,bx][m]=np.bincount(q).argmax()
u=[k for k in np.unique(L) if k];mp=np.zeros(L.max()+1,'i4');mp[u]=np.arange(1,len(u)+1);L=mp[L];NP=len(u);print('prov',NP)
C=[(np.stack(g2p(p[:,0],p[:,1]),1),l,r) for p,l,r in chains(L,1.3,.42)];print('chains',len(C),sum(len(c[0]) for c in C))
idx=np.arange(1,NP+1);ob=nd.find_objects(L);latc=np.cos(np.radians(LAT1-(np.arange(H)+.5)*G))[:,None]*np.ones((1,W));km2=nd.sum(latc,L,idx)*(G*111.2)**2
mean=lambda f:nd.mean(f,L,idx);hm,gm,rm,sm,hb,nr=mean(h),mean(green),mean(rough),mean(snow),mean(hab),nd.maximum(rk,L,idx)
SS=[];lp=[]
dcoast=nd.distance_transform_edt(land)
for k in idx:   # 聚落落在近水、平緩、離邊界有距離的地方
    s=ob[k-1];m=L[s]==k;d=nd.distance_transform_edt(np.pad(m,1))[1:-1,1:-1];sc=np.minimum(d,16)/16*1.0+near[s]*.7+hab[s]*.6-rough[s]*.5;sc[~m]=-9;j=np.unravel_index(sc.argmax(),sc.shape);lp.append((s[1].start+j[1]+.5,s[0].start+j[0]+.5))
lp=np.array(lp);LL=np.stack([LON0+lp[:,0]*G,LAT1-lp[:,1]*G],1);PX=np.stack(px(LL[:,0],LL[:,1]),1);coast=np.array([dcoast[int(y),int(x)]*G for x,y in lp])
nb=defaultdict(dict);touch=set()
for p,l,r in C:
    if l>0 and r>0:n_=np.hypot(*np.diff(p,axis=0).T).sum();nb[l][r]=nb[l].get(r,0)+n_;nb[r][l]=nb[r].get(l,0)+n_
    elif max(l,r)>0:touch.add(max(l,r))
dist=lambda i,j:math.hypot((LL[i-1,0]-LL[j-1,0])*math.cos(math.radians((LL[i-1,1]+LL[j-1,1])/2)),LL[i-1,1]-LL[j-1,1])*111.2
sea=set();rem=set(int(i) for i in idx);gs=[]
while rem:
    st=[next(iter(rem))];see=set(st)
    while st:
        x=st.pop()
        for y in nb[x]:
            if y not in see:see.add(y);st.append(y)
    gs.append(see);rem-=see
gs.sort(key=len,reverse=True);base=set(gs[0])
while len(gs)>1:   # 島嶼用最短海路接上
    best=None;B_=np.array(sorted(base));
    for i,g in enumerate(gs[1:],1):
        A_=np.array(sorted(g));dd=np.hypot((LL[A_-1,0][:,None]-LL[B_-1,0][None])*.85,LL[A_-1,1][:,None]-LL[B_-1,1][None]);j=np.unravel_index(dd.argmin(),dd.shape)
        if best is None or dd[j]<best[0]:best=(dd[j],int(A_[j[0]]),int(B_[j[1]]),i)
    _,a,b_,i=best;nb[a][b_]=nb[b_][a]=1;sea|={(a,b_),(b_,a)};base|=gs.pop(i)
def ed(i,j):  # 信使日程：平地約 110 公里一日，山地與海路較慢
    return dist(i,j)/110*(1+.55*min(3,max(0,(hm[i-1]+hm[j-1])/2-.4))+.22*(rm[i-1]+rm[j-1])/2)*(1.25 if (i,j) in sea else 1)
def dij(s,f=ed):
    D={s:0};pr={};Q=[(0,s)]
    while Q:
        d,x=heapq.heappop(Q)
        if d>D[x]:continue
        for y in nb[x]:
            q=d+f(x,y)
            if q<D.get(y,1e9):D[y]=q;pr[y]=x;heapq.heappush(Q,(q,y))
    return D,pr
at=lambda lo,la,ok=None:min((int(k) for k in idx if ok is None or ok(k)),key=lambda k:math.hypot((LL[k-1,0]-lo)*.85,LL[k-1,1]-la))
# ---- 漢水：真河線，上游暴雨、下游青渡
han=[np.array(l,'f8')[:,:2] for p,g in RV if p['name']=='Han' for l in lines(g)];han=[q for q in han if q[:,0].min()>106 and q[:,0].max()<115]
seg=sorted(han,key=lambda q:min(q[0,0],q[-1,0]));P=None
for q in seg:
    if q[0,0]>q[-1,0]:q=q[::-1]
    P=q if P is None else np.vstack([P,q])
keep=[0]
for i in range(1,len(P)):
    if P[i,0]>P[keep[-1],0]-.12 and np.hypot(*(P[i]-P[keep[-1]]))>.004:keep.append(i)
P=P[keep];S_=np.stack(px(P[:,0],P[:,1]),1);s_=np.r_[0,np.cumsum(np.hypot(*np.diff(S_,axis=0).T))];T=np.arange(0,s_[-1],.12);stem=np.stack([np.interp(T,s_,S_[:,k]) for k in(0,1)],1);stem=np.stack([nd.gaussian_filter1d(stem[:,k],1.2,mode='nearest') for k in(0,1)],1)
lo_=stem[:,0]/2048*360-180;la_=90-stem[:,1]/1024*180;iv=int(np.argmin(np.hypot(lo_-112.35,la_-31.6)));ih=int(np.argmin(np.hypot(lo_-108.2,la_-32.95)))
def pat(i):
    x,y=int((lo_[i]-LON0)/G),int((LAT1-la_[i])/G);w=L[max(0,y-3):y+4,max(0,x-3):x+4];w=w[w>0];return int(np.bincount(w).argmax())
VP,HD=pat(iv),pat(ih);print('valley',VP,lo_[iv],la_[iv],'head',HD,lo_[ih],la_[ih],'stem',len(stem),iv,ih)
RL=[('瀾南',112.9,28.4,1.1),('玄嶺',106.6,34.3,1.05),('赤垣',115.6,37.2,1.05),('青汜',119.3,30.9,.9),('碧瀛',121.0,23.9,1.5),('雲朔',107.5,44.0,1.5),('丹丘',127.2,37.3,.95),('扶嶼',137.0,35.6,1.1),('椰洲',101.0,15.5,1.0),('鹿鳴',102.3,25.1,1.0),('墨原',126.5,47.5,1.45),('沙磧',83.0,41.5,1.15),('崑墟',92.5,31.5,1.5),('恆洲',79.5,25.0,1.7),('南溟',110.5,-1.0,1.05)]
caps=[]
for n_,lo,la,w in RL:caps.append(at(lo,la,lambda k:k not in caps and k not in(VP,HD)))
own={};Q=[(0,c,r) for r,c in enumerate(caps,1)];heapq.heapify(Q)
while Q:
    d,x,r=heapq.heappop(Q)
    if x in own:continue
    own[x]=r
    for y in nb[x]:
        if y not in own:heapq.heappush(Q,(d+ed(x,y)/RL[r-1][3]*(2.4 if (x,y) in sea and r not in(5,8,15) else 1),y,r))
own[VP]=1;own[HD]=2
for k in nb[VP]:
    if LL[k-1,1]<LL[VP-1,1]+.2 and own[k]!=1 and k not in caps:own[k]=1
for k in idx:
    if (hb[k-1]<.10 or LL[k-1,1]>53) and int(k) not in caps and R.random()<.72:own[int(k)]=0
print('sizes',np.bincount(list(own.values()),minlength=16))
claims={}
for mine,cnt_ in((True,3),(False,14)):
    c=[int(k) for k in idx if own[int(k)] and (own[int(k)]==1)==mine and int(k) not in(VP,HD) and any(own[j]>0 and own[j]!=own[int(k)] and (k,j) not in sea for j in nb[k])];R.shuffle(c)
    for k in c[:cnt_]:claims[k]=next(own[j] for j in nb[k] if own[j]>0 and own[j]!=own[k])
A_='青白玄赤丹素蒼翠朱碧霜露雲霧松柏桐梓蘭芷荻葦石砂潭溪洛汀沅湄淇漪鶴雁鹿鷺琴硯墨簡錦綾陶瓦長安平定寧懷望聽';B_='渡津浦汀洲陂原陵岡嶺崖谷川溪澤塘橋坊屯堡關城丘墟灣渚埠磯';nm={'青渡'};names=[]
real={'洛川','平原','長沙','安平','長安','定安','平定','安定','平谷','定陶','石城','白城','丹陽','青川','長嶺','安溪','平川','白川','長洲','赤城','安陵','石屯','長灣','平城','蘭溪','玄關','平陵','長崎','松原','白洲','長陵','松江','平塘','安丘','懷安','青岡','安塘','長島','朱崖','白城','赤川','石川','平津','青城','雲溪','雲陵','松溪','松陵','沅陵','洛陽','桐城','柏原','長津','丹陵'}
for k in idx:
    while True:
        q=R.choice(A_)+R.choice(B_)
        if q not in nm and q not in real and q[0]!=q[1]:break
    nm.add(q);names.append(q)
names[VP-1]='青渡'
D1=dij(VP)[0];pv=[]
def style(i):
    lo,la=LL[i];g,a=gm[i],hm[i]
    if a>2.6 and la<42:return 4                       # 高原石造
    if la>40 and lo<122 and g<.62:return 3            # 草原氈帳
    if g<.34 and (lo<100 or la>38):return 5           # 旱地土坯
    if la<21.5 and not(lo<90 and la>16):return 2      # 熱帶干欄
    if lo<90:return 5
    if lo>125.5 and la<46 or lo>129:return 6          # 海東木造
    return 0 if la<33.3 else 1                        # 江南粉牆／北地磚院
for k in idx:
    i=k-1;dens=max(.3,27*max(0,hb[i])**2.1*(1.35 if nr[i]>=2 else 1)*(1.15 if coast[i]<.6 else 1))*(.65+R.random()*.7)*(.16 if LL[i,1]>50 else 1.7 if -9.2<LL[i,1]<-5.4 and 104<LL[i,0]<116 else .3 if LL[i,1]<11 and LL[i,0]>94 else 1);p=km2[i]*dens/1000*(1.6 if k in caps else 1)
    food=int(np.clip(112+36*(gm[i]-.6)*2+rng.normal(0,43)-max(0,hm[i]-1)*14,8,240));un=R.random()<.06 and k not in caps and k not in(VP,HD)
    pv.append(dict(n=names[i],o=own[int(k)],c=claims.get(int(k),0),x=[int(PX[i][0]*16),int(PX[i][1]*16)],h=round(float(hm[i]),2),p=None if un else int(max(1,p)),f=None if un or R.random()<.03 else food,d=round(D1[int(k)],1),y=style(i),q=int(coast[i]<.42),km=int(km2[i]),_p=p))
order=sorted(idx,key=lambda k:-pv[k-1]['_p']);
for r_,k in enumerate(order):pv[k-1]['v']=3 if int(k) in caps else 2 if r_<NP*.20 else 1 if r_<NP*.55 else 0
pv[VP-1]['v']=2
for p in pv:p.pop('_p')
al=[k for k in idx if own[int(k)]==1 and int(k) not in(VP,caps[0])];lowf=[k for k in al if pv[k-1]['f'] and pv[k-1]['f']<30]
for k in lowf[1:]:pv[k-1]['f']+=45
if not lowf:pv[R.choice(al)-1]['f']=19
def lab_fit(r):
    m=np.isin(L,[k for k in idx if own[int(k)]==r]);lb,n_=nd.label(nd.binary_dilation(m,iterations=5));c=np.bincount(lb[m]);c[0]=0;m&=lb==c.argmax();ys,xs=np.nonzero(m[::2,::2]);d=nd.distance_transform_edt(m)[::2,::2];w=d[ys,xs]**1.2;X=np.stack(g2p(xs*2.,ys*2.));cx,cy=np.average(X,axis=1,weights=w);X=X-[[cx],[cy]];ev,V=np.linalg.eigh(np.cov(X,aweights=w));v=V[:,1];an=math.atan2(v[1],v[0]);an=an-math.pi if an>math.pi/2 else an+math.pi if an<-math.pi/2 else an
    return [int(cx*16),int(cy*16),round(float(np.clip(an,-.6,.6)),3),int(math.sqrt(ev[1])*2.5*16),int(math.sqrt(ev[0])*2*16)]
rl=[None]+[dict(n=RL[r-1][0],cap=caps[r-1],l=lab_fit(r)) for r in range(1,16)]
# ---- 陸路與海路
def path(a,b,f=ed):
    D,pr=dij(a,f);p=[b]
    while p[-1]!=a:p.append(pr[p[-1]])
    return p[::-1]
road=lambda i,j:ed(i,j)*(3 if (i,j) in sea else 1)
tr=[]
def sm(P,s=4,n=9):P=np.asarray(P,'f8');t=np.arange(len(P));T=np.linspace(0,len(P)-1,(len(P)-1)*n+1);F=np.stack([np.interp(T,t,P[:,c]) for c in(0,1)],1);F=smooth(F,s);return F[dp(F,.06)]
c_=lambda n:caps[[r[0] for r in RL].index(n)]
for a,b,v in((HD,VP,8),(VP,c_('瀾南'),8),(c_('瀾南'),c_('青汜'),7),(c_('玄嶺'),c_('赤垣'),6),(c_('赤垣'),c_('青汜'),7),(c_('玄嶺'),c_('沙磧'),5),(c_('瀾南'),c_('鹿鳴'),4),(c_('鹿鳴'),c_('椰洲'),3),(c_('赤垣'),c_('雲朔'),3),(c_('赤垣'),c_('丹丘'),3),(c_('丹丘'),c_('墨原'),2),(c_('沙磧'),c_('恆洲'),2),(c_('崑墟'),c_('玄嶺'),2)):
    q=path(a,b,road);tr.append(dict(p=I(sm(PX[np.array(q)-1])),v=v,id=[int(k) for k in q],s=0))
g=.25;w_,h_=int((LON1-LON0)/g),int((LAT1-LAT0)/g);sf=cv2.resize(lm,(w_,h_),interpolation=cv2.INTER_AREA);off=nd.distance_transform_edt(sf<.35)
def sroute(a,b):
    s=(int((LL[a-1,0]-LON0)/g),int((LAT1-LL[a-1,1])/g));t=(int((LL[b-1,0]-LON0)/g),int((LAT1-LL[b-1,1])/g));D={s:0};pr={};Q=[(0,s)]
    while Q:
        d,x=heapq.heappop(Q)
        if x==t:break
        if d>D[x]:continue
        for dx in(-1,0,1):
            for dy in(-1,0,1):
                y=(x[0]+dx,x[1]+dy)
                if (dx or dy) and 0<=y[0]<w_ and 0<=y[1]<h_:
                    q=d+math.hypot(dx,dy)*(9 if sf[y[1],y[0]]>=.35 else 1+1.4*math.exp(-off[y[1],y[0]]/1.6))
                    if q<D.get(y,1e9):D[y]=q;pr[y]=x;heapq.heappush(Q,(q,y))
    p=[t]
    while p[-1]!=s:p.append(pr[p[-1]])
    p=p[::-1];return np.stack(px(np.array([LON0+(x+.5)*g for x,_ in p]),np.array([LAT1-(y+.5)*g for _,y in p])),1)
port=lambda lo,la:at(lo,la,lambda k:coast[k-1]<.6)
P1,P2_,P3,P4,P5,P6=port(121.3,30.6),port(118.6,24.8),port(120.8,14.6),port(103.8,1.6),port(135,34.6),port(80.2,13)
for a,b,v in((P1,P5,5),(P1,P2_,6),(P2_,c_('碧瀛'),6),(P2_,P4,7),(c_('碧瀛'),P3,4),(P4,P6,5),(P3,c_('南溟'),2)):
    q=sroute(a,b);F=smooth(q,2.2);F=F[dp(F,.05)];tr.append(dict(p=I(F),v=v,id=[int(a),int(b)],s=1))
for k in(P1,P2_,P3,P4,P5,P6):pv[k-1]['q']=1
# ---- 林木：綠度高且起伏的地方
tr_=[];oc=np.zeros((H,W),'u1');cd=np.stack([rng.integers(4,W-4,60000),rng.integers(4,H-4,60000)],1);town=cKDTree(lp)
for x,y in cd:
    if len(tr_)>2600:break
    if oc[y,x] or not land[y,x] or L[y,x]==0:continue
    v=green[y,x]*(.45+.55*min(1,rough[y,x]))-snow[y,x]
    if rng.random()<np.clip((v-.42)*3,0,1) and town.query((x,y))[0]>13 and near[y,x]<.8:
        la=LAT1-y*G;t=2 if la<21 else 0 if (la>41 or h[y,x]>1.7) else 1;tr_.append((x,y,t,int(rng.integers(0,3))));cv2.circle(oc,(int(x),int(y)),8,1,-1)
tr_.sort(key=lambda q:q[1]);print('forest',len(tr_))
kn=cv2.GaussianBlur(np.isin(L,[k for k in idx if D1[int(k)]<=13]).astype('f4'),(0,0),6);K=np.zeros((1024,2048),'f4');X0,Y1=px(LON0,LAT1);w2,h2=int((LON1-LON0)/360*2048),int((LAT1-LAT0)/180*1024);sea_=cv2.dilate(kn,np.ones((61,61)));kn=np.where(land,kn,cv2.GaussianBlur(sea_,(0,0),16));K[int(Y1):int(Y1)+h2,int(X0):int(X0)+w2]=cv2.resize(kn,(w2,h2),interpolation=cv2.INTER_AREA);cv2.imwrite('out/known.webp',np.clip(cv2.resize(K,(1024,512),interpolation=cv2.INTER_AREA)*255,0,255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,80])
NAME={'Yangtze':'長江','Chang Jiang':'長江','Yellow':'黃河','Huang':'黃河','Han':'漢水','Xi':'西江','Mekong':'湄公河','Ganges':'恆河','Brahmaputra':'布拉馬普特拉河','Indus':'印度河','Amur':'黑龍江','Huai':'淮河','Gan':'贛江','Xiang':'湘江','Salween':'怒江','Red':'紅河','Irrawaddy':'伊洛瓦底江','Chao Phraya':'昭披耶河','Songhua':'松花江','Tarim':'塔里木河','Jialing':'嘉陵江','Wei':'渭河'}
rn={};MINR={'長江':3,'黃河':3,'黑龍江':3,'恆河':3,'印度河':3,'湄公河':3}
for k,q,n_ in rv:
    if n_ in NAME and len(q)>6:
        z_=NAME[n_];m=q[len(q)//2];l_=float(np.hypot(*np.diff(q,axis=0).T).sum())
        if 108<m[1]/1024*180 or True:rn.setdefault(z_,[]).append((l_,m,q[min(len(q)-1,len(q)//2+2)]-q[max(0,len(q)//2-2)],k))
RN=[]
for z_,v in rn.items():
    v.sort(key=lambda t:-t[0])
    for l_,m,d,k in v[:3 if z_ in('長江','黃河') else 1]:RN.append([z_,int(m[0]*16),int(m[1]*16),round(float((math.atan2(d[1],d[0])+math.pi/2)%math.pi-math.pi/2),2),k])
W_=dict(W=2048,H=1024,q=16,src='Natural Earth / NASA Blue Marble / ETOPO1；郡縣、勢力、人口、糧食、聚落為合成示範',F=[*px(LON0,LAT1),(LON1-LON0)/360*2048,(LAT1-LAT0)/180*1024],P=pv,R=rl,C=[[l,r]+I(p) for p,l,r in C],V=[[k]+I(q) for k,q,_ in rv],N=RN,T=tr,O=[[int(v*16) for v in g2p(x+.5,y+.5)]+[t,j] for x,y,t,j in tr_],stem=dict(p=[round(float(v)*16,1) for q in stem for v in q],u=iv,h=ih),vp=VP,head=HD)
json.dump(W_,open('world_raw.json','w'),ensure_ascii=False,separators=(',',':'),default=int);import pickle,os;pickle.dump(dict(stem=stem,nu=iv,vx=0,vy=0),open('w2.pkl','wb'))
print(os.path.getsize('world_raw.json'),'head days',D1[HD],'cap days',D1[caps[0]],'known',sum(p['d']<=13 for p in pv),'styles',np.bincount([p['y'] for p in pv]),'levels',np.bincount([p['v'] for p in pv]),'pop萬',sum(p['p'] or 0 for p in pv)/10)
print('own1',[(p['n'],p['f'],p['c'],p['p']) for p in pv if p['o']==1])
vis=(BASE*255).astype('u1').copy();ov=vis.copy();CO=[(150,160,165)]+[tuple(int(v) for v in rng.integers(50,240,3)) for _ in range(15)]
for k in range(16):ov[np.isin(L,[int(q) for q in idx if own[int(q)]==k])&(L>0)]=CO[k]
vis=cv2.addWeighted(vis,.45,ov,.55,0);e=(L!=np.roll(L,1,0))|(L!=np.roll(L,1,1));vis[e&land]=vis[e&land]*.6
for x,y in lp:cv2.circle(vis,(int(x),int(y)),4,(255,255,255),-1)
for x,y,t,j in tr_:cv2.circle(vis,(int(x),int(y)),2,(20,90,20),-1)
for t in tr:
    q=np.array(t['p'],'f8').reshape(-1,2)/16;cv2.polylines(vis,[np.stack([(q[:,0]/2048*360-180-LON0)/G,(LAT1-(90-q[:,1]/1024*180))/G],1).astype('i4')],False,(0,0,255) if t['s'] else (0,60,160),3)
cv2.imwrite('w.jpg',vis)
