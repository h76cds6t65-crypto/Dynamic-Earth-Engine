import numpy as np,cv2,math,json,pickle,subprocess,random
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from lib import noise,smooth,dp,chains
rng=np.random.default_rng(4);R=random.Random(3)
from collections import defaultdict
w=pickle.load(open('w2.pkl','rb'));st=w['stem'];nu=w['nu'];c=st[nu];WN=16.;x0,y0=c[0]-WN/2,c[1]-WN/2;N=1024
P=(st-[x0,y0])/WN;i0=nu
while i0>0 and -.12<P[i0][0]<1.12 and -.12<P[i0][1]<1.12:i0-=1
i1=nu
while i1<len(P)-1 and -.12<P[i1][0]<1.12 and -.12<P[i1][1]<1.12:i1+=1
Q=P[i0:i1+1];s=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))];T=np.arange(0,s[-1],.002);C=np.stack([np.interp(T,s,Q[:,k]) for k in (0,1)],1);C=np.stack([nd.gaussian_filter1d(C[:,k],16,mode='nearest') for k in (0,1)],1)
t=np.gradient(C,axis=0);t/=np.hypot(*t.T)[:,None];nrm=np.stack([-t[:,1],t[:,0]],1)
mea=.020*np.sin(T*24+1)+.012*np.sin(T*41+2.2);C=C+nrm*mea[:,None];C=np.stack([nd.gaussian_filter1d(C[:,k],5,mode='nearest') for k in (0,1)],1)
print('len',s[-1],C[0],C[-1])
tn=np.gradient(C,axis=0);tn/=np.hypot(*tn.T)[:,None];nr=np.stack([-tn[:,1],tn[:,0]],1);S=np.r_[0,np.cumsum(np.hypot(*np.diff(C,axis=0).T))]
g=(np.arange(N)+.5)/N;X,Y=np.meshgrid(g,g);d,i=cKDTree(C).query(np.stack([X.ravel(),Y.ravel()],1),workers=2);d=d.reshape(N,N);i=i.reshape(N,N)
side=np.sign((X-C[i][...,0])*nr[i][...,0]+(Y-C[i][...,1])*nr[i][...,1]);side[side==0]=1;ss=S[i]
bw=.0125
f=lambda a,b:.155+.05*np.sin(a*9+b)+.03*np.sin(a*17+b*2)
wn=noise((N,N),330,31,2);wd=np.where(side>0,.200,.150)*(1+wn*.75);n1=noise((N,N),160,3,5);n2=noise((N,N),40,8,4)
u=np.clip((d-bw)/wd,0,None)*(1+n1*.35)
hand=np.where(d<bw,0,.25+2.9*np.clip(u,0,1.25)**1.25+n2*1.25*np.clip(u*3,0,1))
hill=np.clip(u-1,0,None);z0=hand+hill*30*(.75+.9*(n1+.5))+hill**.5*7*np.clip(n2+.35,0,None)*2
z0=np.where(d<bw,-.2,np.maximum(z0,.05)).astype('f4')
z=z0.copy();m=u>1;(np.where(m,z0*8,np.where(d<bw,-1,z0*8))).astype('f4').tofile('vz.bin')
subprocess.run(['./erode',str(N),str(N),'30','.016','vz.bin','vo.bin'],check=True)
e=np.fromfile('vo.bin','f4').reshape(N,N)/8;k=np.clip((u-1)/.12,0,1);k=k*k*(3-2*k);z=z0*(1-k)+e*k;z=np.maximum(z,0)
hand=np.where(d<bw,0,np.maximum(z,.06))
big=cv2.resize(z,(2048,2048),interpolation=cv2.INTER_CUBIC);fl=cv2.resize(k.astype('f4'),(2048,2048));dt=noise((2048,2048),14,5,3)*.35*fl
v=big*(.55+.45*fl)+dt;v=cv2.GaussianBlur(v,(0,0),1.0);gx,gy=np.gradient(v,axis=1),np.gradient(v,axis=0);kk=2.0*(.6+fl*.4)
def hs(az):
    q=np.array([math.sin(az),-math.cos(az)]);n=1/np.sqrt(1+(kk*gx)**2+(kk*gy)**2);return n*.72+(gx*q[0]*-1+gy*q[1]*-1)*kk*n*.69
sh=.65*hs(math.radians(315))+.2*hs(math.radians(270))+.15*hs(0)-.72
cv2.imwrite('vshade.png',np.clip(128+sh*150,0,255).astype('u1'))
# hand signed: .5 +- , full scale 8 m
H8=np.clip(hand/8,0,1)**.7;cv2.imwrite('vhand.png',np.clip(127.5+127.5*side*H8,0,255).astype('u1'))
cv2.imwrite('velev.png',np.clip(255*np.sqrt(np.clip(z/42,0,1)),0,255).astype('u1'))
# levee on side>0
L0,L1=S[-1]*.24,S[-1]*.80;dl=.046;ii=np.flatnonzero((S>L0)&(S<L1));top=C[ii]+nr[ii]*dl
def out(ix,dirn):
    o=[]
    for q in np.linspace(dl,.27,18)[1:]:o.append(C[ix]+nr[ix]*q+tn[ix]*dirn*(q-dl)*.55)
    return np.array(o)
A=out(ii[0],-1)[::-1];B=out(ii[-1],1);lev=np.vstack([A,top,B]);q_=np.r_[0,np.cumsum(np.hypot(*np.diff(lev,axis=0).T))];lev=np.stack([np.interp(np.linspace(0,q_[-1],500),q_,lev[:,k]) for k in (0,1)],1);lev=np.stack([nd.gaussian_filter1d(lev[:,k],11,mode='nearest') for k in (0,1)],1)
uu=u[np.clip((lev[:,1]*N).astype(int),0,N-1),np.clip((lev[:,0]*N).astype(int),0,N-1)];g_=np.flatnonzero(uu<1.12);lev=lev[g_[0]:g_[-1]+1]
far=[C[j]+nr[j]*.42 for j in (ii[-1],ii[len(ii)//2],ii[0])];poly=np.vstack([lev,far]);pm=np.zeros((N,N),'u1');cv2.fillPoly(pm,[np.round(poly*N*16).astype('i4')],255,cv2.LINE_AA,4)
pm=np.where(side>0,pm,0).astype('u1');cv2.imwrite('vprot.png',cv2.resize(pm,(512,512),interpolation=cv2.INTER_AREA))
# plots
mg=.034+.03*(noise((N,N),70,77,2)+.4);ok=(d>bw+.006)&(u<1.06)&(hand<4.4)&(X>mg)&(X<1-mg)&(Y>mg)&(Y<1-mg);sd=[]
for sg in (1,-1):
    for a_ in np.arange(.02,S[-1]-.02,.050):
        for j,b_ in enumerate(np.arange(.026,.30,.047)):
            q=a_+(.025 if j%2 else 0)+rng.normal(0,.006);ix=min(len(C)-1,int(np.searchsorted(S,q)));p=C[ix]+nr[ix]*sg*(b_+bw+rng.normal(0,.004));
            if 0<=p[0]<1 and 0<=p[1]<1 and ok[int(p[1]*N),int(p[0]*N)]:sd.append((q,sg*(b_+bw),p[0],p[1]))
sd=np.array(sd);
_,lb=cKDTree(np.stack([sd[:,2]*1.0,sd[:,3]*1.0],1)).query(np.stack([(X+noise((N,N),60,21,2)*.010).ravel(),(Y+noise((N,N),60,22,2)*.010).ravel()],1),workers=2);lb=(lb.reshape(N,N)+1)
sgn=np.sign(sd[:,1])[lb-1];lb=np.where(ok&(sgn==side),lb,0)
for q in range(1,len(sd)+1):
    m_=lb==q
    if m_.sum()<260:lb[m_]=0
    else:
        l2,n_=nd.label(m_)
        if n_>1:
            cc=np.bincount(l2.ravel());cc[0]=0;lb[m_&(l2!=cc.argmax())]=0
uq=[q for q in np.unique(lb) if q];mp=np.zeros(lb.max()+1,'i4');mp[uq]=np.arange(1,len(uq)+1);lb=mp[lb];NQ=len(uq);print('plots',NQ)
ch=chains(lb,1.2,.5);print(len(ch),sum(len(c_[0]) for c_ in ch))
mh=nd.mean(hand,lb,np.arange(1,NQ+1));lo=nd.minimum(hand,lb,np.arange(1,NQ+1));ct=nd.center_of_mass(np.ones((N,N)),lb,np.arange(1,NQ+1));pr=nd.mean(pm/255.,lb,np.arange(1,NQ+1));sm=nd.mean(side,lb,np.arange(1,NQ+1));ar=np.bincount(lb.ravel())[1:]
sa=nd.mean(ss,lb,np.arange(1,NQ+1));da=nd.mean(d,lb,np.arange(1,NQ+1))
# villages
def near(sg,fr,dd):
    ix=int(np.searchsorted(S,S[-1]*fr));return C[ix]+nr[ix]*sg*dd,ix
va,ia=near(1,.50,.125);vb,ib=near(-1,.62,.105)
CT=np.array(ct)[:,::-1]/N
ty=[]
for q in range(NQ):
    p=CT[q];da_=np.hypot(*(p-va));db=np.hypot(*(p-vb));r=R.random()
    ty.append(5 if da_<.078 or db<.052 else (1 if mh[q]<1.5 and r<.82 else 2 if r<.55 else 3 if r<.85 else 4))
hs_=[]
def put(p,t,sz,gap):
    if not(.03<p[0]<.97 and .03<p[1]<.97) or any(np.hypot(p[0]-q[0],p[1]-q[1])<max(gap,q[4]) for q in hs_):return False
    if d[int(p[1]*N),int(p[0]*N)]<(.034 if t<20 else 0):return False
    hs_.append((float(p[0]),float(p[1]),t,sz,gap));return True
for v_,n_,rr,g_ in ((va,17,.074,.0285),(vb,9,.050,.0285)):
    put(v_+np.array([.0,-.004]),10 if n_>10 else 11,1.25,.036)
    if n_>10:put(v_+np.array([.045,.030]),12,1.1,.034);put(v_+np.array([-.050,.034]),13,1.2,.036)
    k_=0
    for _ in range(9000):
        if k_>=n_:break
        a_=R.random()*6.283;r_=rr*math.sqrt(R.random())
        if put(v_+np.array([math.cos(a_),math.sin(a_)*1.05])*r_,R.choice([0,0,1,1,2,3,4]),round(.92+R.random()*.16,2),g_):k_+=1
for f_ in (.12,.24,.36,.66,.80,.90):
    for sg_ in (1,-1):
        p_,_i=near(sg_,f_+R.random()*.03,.075+R.random()*.055);put(p_,R.choice([1,2,3,4]),1.,.04)
bm,ibm=near(1,.40,.021);hs_.append((float(bm[0]),float(bm[1]),14,1.25,.03))
dk,idk=near(1,.485,.0135);hs_.append((float(dk[0]),float(dk[1]),15,1.2,.03))
for f_,sg_ in ((.30,.002),(.47,-.003),(.62,.003),(.78,-.002),(.90,.001)):
    b_,_i=near(1,f_,sg_);hs_.append((float(b_[0]),float(b_[1]),20+R.randint(0,1),.9,.0))
hs_.sort(key=lambda q:q[1])
print('houses',len(hs_))
# road: along right bank terrace, bridge near .56
ix=int(np.searchsorted(S,S[-1]*.56));br=[C[ix]-nr[ix]*.030,C[ix]+nr[ix]*.030]
def sp(pts,n=60):
    pts=np.array(pts);T_=np.linspace(0,len(pts)-1,n);F=np.stack([np.interp(T_,np.arange(len(pts)),pts[:,k]) for k in (0,1)],1);return np.stack([nd.gaussian_filter1d(F[:,k],4,mode='nearest') for k in (0,1)],1)
al=[C[j]+nr[j]*(.118+.012*math.sin(j*.03)) for j in range(0,len(C),40)]
rd1=sp(al,110);rd2=np.vstack([sp([va,(va+br[1])/2+[.004,0],br[1]],20),sp([br[0],(vb+br[0])/2,vb],20)]);bl=[C[j]-nr[j]*(.10+.012*math.sin(j*.025)) for j in range(ib+90,len(C),40)];rd3=sp([vb]+bl,60)
Iq=lambda P_,q=8192:[int(round(v_*q)) for p in P_ for v_ in p]
# trees
tr=[];occ=np.zeros((N,N),'u1');fr=noise((N,N),110,17,4);cand=np.stack([rng.integers(6,N-6,30000),rng.integers(6,N-6,30000)],1)
hsum=np.zeros((N,N),'u1')
for p in hs_:cv2.circle(hsum,(int(p[0]*N),int(p[1]*N)),22,1,-1)
for x_,y_ in cand:
    if occ[y_,x_] or hsum[y_,x_]:continue
    q=(fr[y_,x_]>-.10 and u[y_,x_]>1.08) or (R.random()<.012 and .03<d[y_,x_] and u[y_,x_]<1)
    if q:
        tr.append((x_/N,y_/N,R.choice([0,0,0,1,1,2]) if u[y_,x_]>1.08 else R.choice([0,2,2]),R.randint(8,13)));cv2.circle(occ,(int(x_),int(y_)),11,1,-1)
    if len(tr)>1150:break
tr.sort(key=lambda q:q[1]);print('trees',len(tr))
k2=dp(C*N,.35)
V=dict(x=[x0,y0,WN],q=8192,river=Iq(C[k2]),plots=[dict(x=[int(CT[q][0]*8192),int(CT[q][1]*8192)],h=round(float(mh[q]),2),lo=round(float(lo[q]),2),t=ty[q],pr=int(pr[q]>.5),sd=int(sm[q]>0),a=round(ar[q]/N/N*3600,1)) for q in range(NQ)],C=[[l,r]+[int(round(v_*8)) for p in P_ for v_ in p] for P_,l,r in ch],houses=[[int(a_*8192),int(b_*8192),t_,c_] for a_,b_,t_,c_,_g in hs_],va=Iq([va]),vb=Iq([vb]),roads=[Iq(r_[dp(r_*N,.4)]) for r_ in (rd1,rd2,rd3)],bridge=Iq(br),levee=Iq(lev[dp(lev*N,.35)]),trees=[[int(a_*8192),int(b_*8192),c_,e_] for a_,b_,c_,e_ in tr],bw=bw)
for lv in (1.0,1.6,2.0,2.4,2.8,3.2):
    n0=sum(p['h']<lv for p in V['plots']);n1_=sum((p['h']<lv+.2) and not p['pr'] for p in V['plots']);print(lv,n0,n1_,sum(p['h']<lv and p['t']==5 for p in V['plots']))
W_=json.load(open('world_raw.json'));W_['valley']=V
W_['valley']['km']=3.4;json.dump(W_,open('world_v.json','w'),ensure_ascii=False,separators=(',',':'),default=int)
vis=cv2.cvtColor(cv2.imread('vshade.png',0),cv2.COLOR_GRAY2BGR).astype('f4')/128*np.array([150,200,190])
fl_=cv2.resize((hand<2.4).astype('u1'),(2048,2048))>0;vis[fl_]=vis[fl_]*.4+np.array([200,140,60])*.6;vis=vis.clip(0,255).astype('u1')
for c_ in ch:cv2.polylines(vis,[np.round(c_[0]*2*8).astype('i4')],False,(60,60,60),1,cv2.LINE_AA,3)
cv2.polylines(vis,[np.round(lev*2048*8).astype('i4')],False,(0,0,230),4,cv2.LINE_AA,3)
for r_ in (rd1,rd2,rd3):cv2.polylines(vis,[np.round(r_*2048*8).astype('i4')],False,(240,250,255),4,cv2.LINE_AA,3)
for p in hs_:cv2.circle(vis,(int(p[0]*2048),int(p[1]*2048)),8,(40,40,200),-1)
cv2.imwrite('v3.png',cv2.resize(vis,(1200,1200),interpolation=cv2.INTER_AREA))
import os;print(os.path.getsize('world_v.json'))

for k,q in (('vshade',80),('vhand',101),('velev',90),('vprot',90)):cv2.imwrite(f'out/{k}.webp',cv2.imread(f'{k}.png',0),[cv2.IMWRITE_WEBP_QUALITY,q])
