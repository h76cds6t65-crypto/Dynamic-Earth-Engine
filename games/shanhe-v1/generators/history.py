# 示範世界的長時段歷史：技術從發源地沿道路與海路擴散，各地早晚不同，也會失傳；勢力有起落。全部合成，固定種子。
import json,math,heapq,numpy as np,cv2,random
from collections import defaultdict
from scipy import ndimage as nd
d=json.load(open('world.json'));P=d['P'];C=d['C'];n=len(P);R=random.Random(19)
ll=lambda p:(p[0]/32768*360-180,90-p[1]/16384*180)
LL=[ll(p['x']) for p in P]
def km(a,b):
    (x,y),(u,v)=a,b;y,v=math.radians(y),math.radians(v);q=math.sin((v-y)/2)**2+math.cos(y)*math.cos(v)*math.sin(math.radians(u-x)/2)**2;return 12742*math.asin(min(1,math.sqrt(q)))
def rings(C,pred):
    use=[i for i,c in enumerate(C) if pred(c[0])!=pred(c[1])];E=defaultdict(list)
    for i in use:
        c=C[i];E[(c[2],c[3])].append(i);E[(c[-2],c[-1])].append(i)
    done=set();out=[]
    for i in use:
        if i in done:continue
        done.add(i);c=C[i];r=list(zip(c[2::2],c[3::2]))
        while r[0]!=r[-1]:
            q=[j for j in E[r[-1]] if j not in done]
            if not q:break
            j=q[0];done.add(j);p=list(zip(C[j][2::2],C[j][3::2]));r+=p[1:] if p[0]==r[-1] else p[::-1][1:]
        out.append(np.array(r,'f8'))
    return out
RG=[rings(C,lambda k,i=i:k==i+1) for i in range(n)]
# ---------- 每縣放聚落的位置：離縣界越遠越好，半徑保證不出界
Q=7;river=[(v[0],np.array(v[1:],'f8').reshape(-1,2)/16) for v in d['V'] if v[0]>=2];SITE=[]
for i in range(n):
    A=[r/16 for r in RG[i]];mn=np.min([a.min(0) for a in A],0)-1;mx=np.max([a.max(0) for a in A],0)+1;w,h=((mx-mn)*Q).astype(int)+1;m=np.zeros((h,w),'u1');cv2.fillPoly(m,[np.round((a-mn)*Q*16).astype('i4') for a in A],1,cv2.LINE_8,4)
    b=cv2.distanceTransform(cv2.copyMakeBorder(m,1,1,1,1,cv2.BORDER_CONSTANT),cv2.DIST_L2,5)[1:-1,1:-1]/Q;rm=np.ones((h,w),'u1')
    for k,p in river:
        if p[:,0].max()<mn[0] or p[:,0].min()>mx[0] or p[:,1].max()<mn[1] or p[:,1].min()>mx[1]:continue
        cv2.polylines(rm,[np.round((p-mn)*Q*16).astype('i4')],False,0,2,cv2.LINE_8,4)
    rv=cv2.distanceTransform(rm,cv2.DIST_L2,5)/Q if rm.min()==0 else b*0+99
    yy,xx=np.mgrid[0:h,0:w];X=xx/Q+mn[0];Y=yy/Q+mn[1];o=np.array(P[i]['x'])/16
    f=np.minimum(b,rv*1.5+.25);sc=f*(1-.16*np.clip(np.hypot(X-o[0],Y-o[1])/(b.max()*2.2+.1),0,1));j=np.unravel_index(sc.argmax(),sc.shape);inr=float(f[j]);S=[[X[j],Y[j],inr*.89]];free=np.minimum(f,np.hypot(X-X[j],Y-Y[j])-inr*.80)
    for q in range(4):
        j=np.unravel_index(free.argmax(),free.shape);g=float(free[j])
        if g<.62:break
        r=min(g*.86,inr*.52,2.3);S.append([X[j],Y[j],r]);free=np.minimum(free,np.hypot(X-X[j],Y-Y[j])-r-.10)
    SITE.append([int(round(v*16)) if t<2 else max(4,int(v*16)) for s in S for t,v in enumerate(s)])
inr=np.array([s[2]/16 for s in SITE]);print('site r',np.percentile(inr,[1,10,50,90,99]).round(2),'sites',np.bincount([len(s)//3 for s in SITE]))
XY=[(s[0]/16,s[1]/16) for s in SITE];XL=[ll((s[0],s[1])) for s in SITE]
# ---------- 相鄰關係與路
adj=defaultdict(dict);bord={};coast=set()
for c in C:
    a,b=c[0]-1,c[1]-1
    if a<0 or b<0:coast.add(max(a,b));continue
    adj[a][b]=adj[b][a]=km(XL[a],XL[b]);k=(min(a,b),max(a,b));bord.setdefault(k,[]);bord[k]+=list(zip(c[2::2],c[3::2]))
CO=sorted(coast);sea={}
for x,a in enumerate(CO):
    q=sorted((km(XL[a],XL[b]),b) for b in CO if b!=a and b not in adj[a])[:5]
    for D,b in q:
        if D<900:sea[(min(a,b),max(a,b))]=D
def spread(org,speed,rough,seaf,seed,skip=None):
    r=random.Random(seed);D=[1e9]*n;q=[]
    for lo,la,y in org:
        i=min(range(n),key=lambda k:km(LL[k],(lo,la)));D[i]=min(D[i],y);heapq.heappush(q,(y,i))
    W={}
    def ww(a,b):
        k=(min(a,b),max(a,b))
        if k not in W:W[k]=.72+r.random()*.62
        return W[k]
    while q:
        t,i=heapq.heappop(q)
        if t>D[i]:continue
        N=[(j,L,1) for j,L in adj[i].items()]+[(b if a==i else a,L,seaf) for (a,b),L in SEA[i]]
        for j,L,f in N:
            c=L*f*ww(i,j)/speed*(1+rough*(max(0,P[j]['h']-1.2)/1.6+(P[j]['y']==3)*1.1+(P[j]['y']==5)*.5))
            if t+c<D[j]:D[j]=t+c;heapq.heappush(q,(t+c,j))
    return D
SEA=defaultdict(list)
for k,L in sea.items():SEA[k[0]].append((k,L));SEA[k[1]].append((k,L))
# 名稱、發源地、每年公里、地形阻力、海路倍率、從知道到做得出來平均年數、前置
T=[('農耕',[(112,30.5,-5200),(113.5,35.5,-5700),(73,30,-5600),(101,17,-2900),(143,-6,-4300)],.95,.9,2.6,120,[]),
('青銅',[(113,34.8,-2150),(73,29,-2950),(103,17,-1500)],1.9,.7,2.4,170,[0]),
('文字',[(114,35.6,-1350),(72,28,-2450),(80,26,-650)],2.6,.6,1.8,60,[1]),
('鐵器',[(79,25,-1150),(112,36,-720)],3.2,.6,1.8,110,[1]),
('水利',[(104,31,-420),(80,27,-430),(110,34.4,-480)],3.4,1.0,1.6,90,[3]),
('磚瓦',[(109,34.3,-360),(82,25.5,-330)],3.3,.7,1.5,110,[3]),
('造紙印刷',[(112.5,34.6,110)],2.5,.7,1.2,110,[2,5]),
('火藥',[(114.3,34.8,945)],4.6,.8,1.0,60,[3]),
('遠洋帆船',[(118.6,24.9,1010),(76,10,1040)],6,1.7,.5,55,[4]),
('蒸汽機',[(120.6,31.4,1768)],15,.9,.5,20,[3,5]),
('鐵路',[(119.5,32,1834)],15,1.0,.8,16,[9]),
('電力',[(139,36,1881),(118.7,32,1883)],25,.8,.5,14,[9]),
('鋼骨混凝土',[(121,31.2,1908)],21,.8,.6,24,[11]),
('數位網路',[(121.2,24.8,1971),(139.5,35.6,1969)],120,.3,.4,7,[11]),
('太空',[(110.4,19.6,2016)],45,.6,.5,14,[13]),
('生態城',[(121.4,25,2064)],22,.8,.5,14,[13]),
('星際航行',[(110.4,19.6,2440)],12,.4,.5,15,[14])]
K=[];U=[];ore=[R.random() for _ in range(n)]
for t,(nm,org,sp,ro,sf,dl,pre) in enumerate(T):
    k=spread(org,sp,ro,sf,100+t);u=[]
    for i in range(n):
        res=ore[i] if t not in(1,3,9) else R.random();dly=dl*(.25+1.5*res**1.4)*(1.7 if t in(1,3,9) and res>.7 else 1);y=k[i]+dly
        if any(abs(LL[i][0]-lo)<1.6 and abs(LL[i][1]-la)<1.6 for lo,la,_ in org):y=k[i]+dly*.2
        for p in pre:y=max(y,U[p][i]+dl*.12)
        if P[i]['y']==3 and t==0:y=max(y,k[i]+900+R.random()*1500)
        u.append(y)
    K.append([int(round(v)) for v in k]);U.append([int(round(v)) for v in u]);print(nm,np.percentile(u,[0,25,50,75,100]).astype(int))
# 失傳：地區、哪些技術、何時到何時
LOSS=[('西河諸城荒廢',(71,28),760,[1,2,5],-1850,-980),('北境離亂',(108.5,37.5),620,[4,6],316,585),('西域商路斷絕',(81,40),980,[5,6,8],1390,1745),('南原電網崩解',(79,20),760,[15],2128,2205)]
LS=[]
for nm,c,rad,ts,a,b in LOSS:
    ids=[]
    for i in range(n):
        D=km(LL[i],c)/rad
        if D<1:
            e=.5+.5*D;y0=int(a+(b-a)*.30*D*R.random()*1.3);y1=int(b-(b-a)*.45*D*R.random());ids+=[i,y0,y1]
    LS.append(dict(n=nm,t=ts,y=[a,b],c=ids));print(nm,len(ids)//3)
# ---------- 時間刻度與快照：和引擎一樣只有離散版本
AX=[(-4000,0),(-2000,10),(-500,22),(500,33),(1082,43),(1500,51),(1800,60),(1900,68),(2026,80),(2100,88),(2300,94),(3000,100)]
def yr(i):
    for (a,p),(b,q) in zip(AX,AX[1:]):
        if i<=q:
            v=a+(b-a)*(i-p)/(q-p)
            return a if i==p else b if i==q else int(round(v/(100 if v<-500 else 10 if v<1800 else 1))*(100 if v<-500 else 10 if v<1800 else 1))
Y=[yr(i) for i in range(101)];assert all(a<b for a,b in zip(Y,Y[1:])),Y
# ---------- 勢力
capof={i:r['cap']-1 for i,r in enumerate(d['R']) if r};near=lambda lo,la:min(range(n),key=lambda k:km(LL[k],(lo,la)))
POL={i:dict(n=[[-9999,d['R'][i]['n']]],cap=capof[i]) for i in capof}
POL[1]['n']=[[-9999,'瀾邑'],[-650,'瀾國'],[380,'瀾州'],[940,'瀾南']];POL[3]['n']=[[-9999,'赤邑'],[-700,'赤垣']];POL[2]['n']=[[-9999,'玄方'],[-420,'玄嶺']];POL[14]['n']=[[-9999,'恆河諸城'],[-300,'恆洲']];POL[6]['n']=[[-9999,'雲朔諸部'],[1190,'雲朔汗國'],[1420,'雲朔']]
X={16:('大衍',(108.9,34.3)),17:('大昭',(108.9,34.3)),18:('恆室',(85,25.6)),19:('渤山',(126,43.5)),20:('西河諸城',(71,28)),21:('東海聯邦',(121,31)),22:('亞洲協約',(104,1.4) if False else (112,30))}
X.pop(22)
for k,(nm,c) in X.items():POL[k]=dict(n=[[-9999,nm]],cap=near(*c))
KF=[-2600,-1500,-700,-240,200,680,1082,1290,1560,1810,1910,1965,2026,2200,3000]
ST={1:[0,300,520,0,420,0,1,620,820,900,1000,1050,1050,1100,1200],2:[0,260,420,0,460,0,1,420,560,520,0,0,0,0,0],3:[0,420,620,0,620,0,1,300,820,1000,1250,1250,1250,1000,1000],4:[0,0,420,0,440,0,1,520,420,460,0,0,0,0,0],
5:[0,0,0,0,0,0,1,320,380,420,440,460,460,520,560],6:[0,0,0,700,760,900,1,2100,1100,900,800,800,800,800,800],7:[0,0,0,320,480,560,1,520,560,560,560,560,560,600,600],8:[0,0,0,0,420,700,1,900,950,1000,1500,1000,1000,1000,1000],9:[0,0,0,0,560,700,1,900,950,950,900,900,900,900,900],
10:[0,0,0,0,0,560,1,420,0,0,0,0,0,0,0],11:[0,0,0,0,0,620,1,0,820,1300,900,0,0,0,0],12:[0,0,0,0,560,620,1,0,700,650,600,700,700,700,700],13:[0,0,0,0,0,1000,1,700,820,800,800,800,760,760,760],14:[0,0,520,0,560,820,1,900,1500,1600,1700,1700,1700,1700,1700],15:[0,0,0,0,0,900,1,1100,1200,1300,1400,1500,1500,1500,1500],
16:[0,0,0,1900,0,0,0,0,0,0,0,0,0,0,0],17:[0,0,0,0,0,1900,0,0,0,0,0,0,0,0,0],18:[0,0,0,1700,900,0,0,0,0,0,0,0,0,0,0],19:[0,0,0,0,0,700,0,0,0,0,0,0,0,0,0],20:[720,0,0,0,0,0,0,0,0,0,0,0,0,0,0],21:[0,0,0,0,0,0,0,0,0,0,0,0,0,900,1000]}
def field(src,mx):
    D={src:0};q=[(0,src)]
    while q:
        t,i=heapq.heappop(q)
        if t>D[i] or t>mx:continue
        for j,L in list(adj[i].items())+[((b if a==i else a),L*1.5+120) for (a,b),L in SEA[i]]:
            c=t+L*(1+max(0,P[j]['h']-1.5)*.55+(P[j]['y']==3)*(.25))
            if c<D.get(j,1e9):D[j]=c;heapq.heappush(q,(c,j))
    return D
FD={k:field(v['cap'],2600) for k,v in POL.items()};OW=[]
for f,y in enumerate(KF):
    if y==1082:OW.append([p['o'] for p in P]);continue
    o=[0]*n
    for i in range(n):
        if (U[1][i]>y and not(P[i]['y']==3 and y>-400)):continue
        b=min(((FD[k].get(i,1e9)/ST[k][f]*(1 if k!=6 or P[i]['y']==3 else 1.25),k) for k in ST if ST[k][f]),default=(9,0))
        if b[0]<1:o[i]=b[1]
    OW.append(o)
own=[[] for _ in range(n)]
for i in range(n):
    s=[0]*101;ki=[min(range(101),key=lambda q:abs(Y[q]-y)) for y in KF];ki[6]=43
    for f in range(len(KF)):
        a=ki[f];b=ki[f+1] if f+1<len(KF) else 101
        for q in range(a,b):s[q]=OW[f][i]
        if f+1<len(KF) and OW[f][i]!=OW[f+1][i]:
            nw=OW[f+1][i];od=OW[f][i];x=min(1,FD[nw].get(i,2000)/ST[nw][f+1]) if nw and KF[f+1]!=1082 else (min(1,FD[nw].get(i,2000)/900) if nw else R.random())
            sw=a+1+int((b-a-1)*(.12+.80*x))
            for q in range(min(sw,b),b):s[q]=nw
    if True:
        for q in(42,43,44):s[q]=OW[6][i]
    pr=None
    for q in range(101):
        if s[q]!=pr:own[i]+=[q,s[q]];pr=s[q]
print('owner changes',sum(len(o)//2 for o in own))
# ---------- 路網：最小生成樹加上大城之間的捷徑
par=list(range(n))
def fr(x):
    while par[x]!=x:par[x]=par[par[x]];x=par[x]
    return x
E=sorted((L*(1+max(0,P[a]['h']-1.5)*.5),a,b) for a in adj for b,L in adj[a].items() if a<b);ro=[]
for L,a,b in E:
    if fr(a)!=fr(b):par[fr(a)]=fr(b);ro.append((a,b))
    elif P[a]['v']+P[b]['v']>=3 and R.random()<.55:ro.append((a,b))
ROAD=[]
for a,b in ro:
    A=np.array(SITE[a][:2],'f8');B=np.array(SITE[b][:2],'f8');q=np.array(bord[(min(a,b),max(a,b))],'f8');m=q[np.argmin(np.hypot(*(q-A).T)+np.hypot(*(q-B).T))];u=np.linspace(0,1,7)[:,None];w=np.array([R.random()-.5,R.random()-.5])*np.hypot(*(B-A))*.10;p=(1-u)**2*A+2*u*(1-u)*(2*m-(A+B)/2)+u*u*B+np.sin(u*np.pi*2)*w;ROAD.append([a,b]+[int(round(v)) for v in p.ravel()])
print('roads',len(ROAD))
# ---------- 河谷：每塊田裡能放房子的位置，與開墾先後
def segd(p,q):
    a,b=p[:-1],p[1:];e=b-a;t=np.clip(((np.array(q)-a)*e).sum(1)/np.maximum((e*e).sum(1),1e-9),0,1);return np.hypot(*(a+e*t[:,None]-q).T)
V=d['valley'];VR=[rings(V['C'],lambda k,i=i:k==i+1) for i in range(len(V['plots']))];Hs=54;SL=[];ctr=[]
for i,p in enumerate(V['plots']):
    r=max(VR[i],key=len) if VR[i] else np.zeros((3,2));mn=r.min(0)-8;w,h=(r.max(0)-mn+16).astype(int);m=np.zeros((h,w),'u1');cv2.fillPoly(m,[np.round(r-mn).astype('i4')],1);b=cv2.distanceTransform(cv2.copyMakeBorder(m,1,1,1,1,cv2.BORDER_CONSTANT),cv2.DIST_L2,5)[1:-1,1:-1];L=np.hypot(*(np.roll(r,-1,0)-r).T);e=int(L.argmax());a=math.atan2(*(np.roll(r,-1,0)-r)[e][::-1]);ca,sa=math.cos(a),math.sin(a);best=[]
    j=np.unravel_index(b.argmax(),b.shape);ctr.append([int(j[1]+mn[0]),int(j[0]+mn[1]),int(b.max())])
    for ox in range(0,150,30):
        for oy in range(0,150,30):
            o=[]
            for gx in range(-9,10):
                for gy in range(-9,10):
                    X0=gx*Hs*2.16+ox+(gy%2)*Hs*.6;Y0=gy*Hs*2.0+oy;x=j[1]+X0*ca-Y0*sa;y=j[0]+X0*sa+Y0*ca
                    if 0<=x<w and 0<=y<h and b[int(y),int(x)]>=Hs*1.02:o.append([int(x+mn[0]),int(y+mn[1])])
            if len(o)>len(best):best=o
    best=[q for q in best if all(np.min(segd(np.array(l,'f8').reshape(-1,2),q))>Hs+26 for l in V['roads']+[V['bridge']])]
    SL.append([v for q in best for v in q])
vil=[i for i,p in enumerate(V['plots']) if p['t']==5];va,vb=V['va'],V['vb'];hh=[p['h'] for p in V['plots']]
rk=sorted(range(len(ctr)),key=lambda i:min(math.hypot(ctr[i][0]-va[0],ctr[i][1]-va[1]),math.hypot(ctr[i][0]-vb[0],ctr[i][1]-vb[1])*1.28+260)-(1500 if i in vil else 0)+max(0,1.2-hh[i])*260-(300 if len(SL[i])>=6 else 0))
fo=sorted(range(len(ctr)),key=lambda i:min(math.hypot(ctr[i][0]-va[0],ctr[i][1]-va[1]),math.hypot(ctr[i][0]-vb[0],ctr[i][1]-vb[1]))*(.7+R.random()*.6)+abs(hh[i]-1.2)*330)
def inside(x,y):
    for i,r in enumerate(VR):
        for q in r:
            if q[:,0].min()<=x<=q[:,0].max() and q[:,1].min()<=y<=q[:,1].max() and cv2.pointPolygonTest(q.astype('f4').reshape(-1,1,2),(float(x),float(y)),False)>=0:return i
    return -1
TP=[inside(t[0],t[1]) for t in V['trees']];print('slots',np.percentile([len(s)//2 for s in SL],[0,25,50,75,100]),'trees in plots',sum(t>=0 for t in TP))
# ---------- 森林：照真實地表的綠度加密，避開聚落位置
g=cv2.imread('out/fbase.webp').astype('f4')/255;X0,Y0,FW,FH=d['F'];gw,gh=g.shape[1],g.shape[0];g=cv2.GaussianBlur(g,(0,0),3);gr=(g[...,1]-g[...,2])*3.2+(.46-g.mean(2))*1.6;O0=np.array(d['O']).reshape(-1,5);FO=[];cell=defaultdict(list);sx=np.array([[s[i]/16,s[i+1]/16,s[i+2]/16] for s in SITE for i in range(0,len(s),3)]);seat=np.array([i==0 for s in SITE for i in range(0,len(s),3)]);sidx=np.array([i//3 for s in SITE for i in range(0,len(s),3)]);own_=np.repeat(np.arange(n),[len(s)//3 for s in SITE]);cen=np.array(XY)
for _ in range(90000):
    x=X0+R.random()*FW;y=Y0+R.random()*FH;v=gr[min(gh-1,int((y-Y0)/FH*gh)),min(gw-1,int((x-X0)/FW*gw))]
    if v<.16+R.random()*.22:continue
    c=(int(x/4),int(y/4))
    if any(math.hypot(a-x,b-y)<2.4 for i in(-1,0,1) for j in(-1,0,1) for a,b in cell[(c[0]+i,c[1]+j)]):continue
    q=np.hypot(sx[:,0]-x,sx[:,1]-y)-sx[:,2]*.80;q0=q[seat].min();j=int(q.argmin())
    if q0<1.1 or q[j]>14:continue
    conf=0 if q[j]>1.0 else sidx[j]
    pid=int(np.argmin(np.hypot(cen[:,0]-x,cen[:,1]-y)));k=int(np.argmin(np.hypot(O0[:,0]/16-x,O0[:,1]/16-y)));
    if not any(cv2.pointPolygonTest(r.astype('f4').reshape(-1,1,2),(x*16,y*16),False)>0 for r in RG[pid]):continue
    cell[c].append((x,y));FO.append([int(x*16),int(y*16),int(O0[k,2]),R.randrange(3),pid+1,R.randrange(100)*10+int(conf)])
print('forest',len(FO))
inv=lambda o:[o.index(i) for i in range(len(o))]
H=dict(forest=[v for f in sorted(FO,key=lambda f:f[1]) for v in f],Y=Y,now=80,case=43,ax=AX,site=SITE,tech=[dict(n=t[0],pre=t[6]) for t in T],K=K,U=U,loss=LS,own=own,pol={str(k):dict(n=v['n'],cap=v['cap']+1) for k,v in POL.items()},road=ROAD,slot=SL,ctr=ctr,vrank=inv(rk),frank=inv(fo),tp=TP)
json.dump(H,open('history.json','w'),ensure_ascii=False,separators=(',',':'));import os;print(os.path.getsize('history.json')//1024,'KB')
