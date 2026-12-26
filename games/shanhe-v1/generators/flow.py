# 每一年各縣經手多少貨、和誰來往。人越多、離得越近、出產不同的東西，貨就越多；路過的貨也要記帳。
import json,os,sys,math,hashlib
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
from collections import defaultdict
import numpy as np
import fast
import dials_candidate as DL
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));D,H,C=map(rd,('world.json','history.json','culture.json'));SEED=int(os.environ.get('SEED','41'))
P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y);F=C['F']
def h01(*a):return int(hashlib.sha256(repr((SEED,)+a).encode()).hexdigest()[:8],16)%1000
LL=[(p['x'][0]/32768*360-180,90-p['x'][1]/16384*180) for p in P]
def km(a,b):
    (x,y),(u,v)=LL[a],LL[b];y,v=math.radians(y),math.radians(v);q=math.sin((v-y)/2)**2+math.cos(y)*math.cos(v)*math.sin(math.radians(u-x)/2)**2;return 12742*math.asin(min(1,math.sqrt(q)))
hi=[max(0,p['h']-1.2) for p in P];land={};coast=set()
for e in D['C']:
    a,b=e[0]-1,e[1]-1
    if a<0 or b<0:coast.add(max(a,b))
    else:land[min(a,b),max(a,b)]=km(a,b)*(1+.7*max(hi[a],hi[b]))*1.35
road={(min(r[0],r[1]),max(r[0],r[1])) for r in H['road']}
ROAD_=DL.v('flow.ROAD')
for k in land:
    if k in road:land[k]*=ROAD_
CO=sorted(coast);sea={}
for a in CO:
    for d,b in sorted((km(a,b),b) for b in CO if b!=a)[:6]:
        if d<900 and (min(a,b),max(a,b)) not in land:sea[min(a,b),max(a,b)]=d
        elif d<900:land[min(a,b),max(a,b)]=min(land[min(a,b),max(a,b)],d*.6)
LOSS=[[[] for _ in range(n)] for _ in range(17)]
for l in H['loss']:
    for i in range(0,len(l['c']),3):
        for t in l['t']:LOSS[t][l['c'][i]].append((l['c'][i+1],l['c'][i+2]))
UY=H['U']
def used(t,c,y):
    if y<UY[t][c]:return False
    for a,b in LOSS[t][c]:
        if a<=y<b:return False
    return True
# 西河諸城荒廢以前，那幾縣是大河邊的城邦，人比後來多得多。world.json 的人口只有後來的樣子，這裡補回來
BT=json.load(open(next(p for p in(HERE_+'/base_tech.json',HERE_+'/base_tech.json') if os.path.exists(p))));L0=BT['loss'][0]['c'];CITY={L0[i]:L0[i+1] for i in range(0,len(L0),3)}
# 交通方便的地方人會變多：econ.py 算出每縣長成幾倍。還沒有 econ.json（或 NOECON=1）就是一倍
_e=P_+'econ.json';GR=json.load(open(_e))['gr'] if os.path.exists(_e) and not os.environ.get('NOECON') else None;NOW_=None
import dent
if os.environ.get('NODZ') and os.path.exists(HERE_+'/base_own.json'):H['own']=json.load(open(HERE_+'/base_own.json'))['own']      # 對照：沒有大災，國家也照原來的樣子
DZ,_=dent.load(P_);TZ=dent.trade(P_)      # 大災以後少掉的人、斷掉的買賣，見 disaster.py
def gro(c,q):return NOW_[c]/1000 if NOW_ else 2**((ord(GR[c][q])-60)/24) if GR else 1.
def pop(c,q):
    v=(P[c]['p'] or 60)*C['pi'][F[c]][q]*gro(c,q)*DZ(c,Y[q])        # 人
    if c in CITY and Y[q]<CITY[c]:v*=1+24*min(1.,max(0.,(Y[q]+3700)/500))
    return v
# 出產：看地勢、靠不靠海、哪個地區，再抽籤。每縣一樣主要的、一樣次要的
GAP=DL.v('flow.GAP');CART,RAIL,SEA_=DL.v('flow.CART'),DL.v('flow.RAIL'),DL.v('flow.SEA');FAR_=[DL.v('flow.FAR.'+str(i)) for i in range(5)];SCALE=DL.v('flow.SCALE')     # 會做的東西差得越多，越有得換
GOOD=dict(穗='糧',魚='魚',鹽='鹽',陶='陶器',帛='布',金='銅料',玉='玉',羊='羊',木='木料',石='石刀')
def produce(c):
    p=P[c];a=[('穗',500),('陶',260),('帛',240),('木',200),('石',150)]
    if c in coast:a+=[('魚',420),('鹽',360)]
    if p['h']>.9:a+=[('玉',200),('金',330),('木',150)]
    elif p['h']>.35:a+=[('金',170)]
    if p['y'] in(3,5):a+=[('羊',900)]
    a.sort(key=lambda x:-x[1]*(200+h01('gd',c,x[0])));o=[]
    for k,_ in a:
        if k not in o:o.append(k)
    return o[:2]
MK=[produce(c) for c in range(n)]
diff=np.array([[1. if MK[i][0]!=MK[j][0] else .45 for j in range(n)] for i in range(n)])
def flows(q,scale=float(os.environ.get('SCALE','1')),edges=False):
    """回傳 (每縣一年經手幾馱, 兩縣之間的貨, 走哪條路, 每縣路過幾馱)。走哪條路只有 edges 才算。"""
    y=Y[q];I=[];J=[];W=[];boat=[1. if used(8,c,y) else .55 if used(3,c,y) else .4 if used(1,c,y) else .25 for c in range(n)];rail=[used(10,c,y) for c in range(n)];iron=[used(3,c,y) for c in range(n)]
    for (a,b),d in land.items():I+=[a,b];J+=[b,a];w=d*(RAIL if rail[a] and rail[b] else CART if iron[a] and iron[b] else 1);W+=[w,w]
    for (a,b),d in sea.items():
        w=d*SEA_/min(boat[a],boat[b])*.5;I+=[a,b];J+=[b,a];W+=[w,w]
    dist,pre=fast.paths(I,J,W,n);flows.dist=dist;m=[pop(c,q)/1000 for c in range(n)]
    L=[FAR_[4] if rail[c] else FAR_[3] if used(8,c,y) else FAR_[2] if iron[c] else FAR_[1] if used(1,c,y) else FAR_[0] for c in range(n)]
    mm=[m[c]*(1.6 if used(1,c,y) and '金' in MK[c] else 1.) for c in range(n)]
    f=fast.gravity(mm,dist,L,diff,[sum(used(t,c,y) for t in(1,3,4,5,6,7)) for c in range(n)],GAP,[TZ(c,y) for c in range(n)],scale)
    thru,E=fast.carry(f,dist,pre,n,edges);return f.sum(1)+thru*.5,f,E,thru
if __name__=='__main__':
    import time
    for y in(-4000,-3000,-2400,-2000,-1400,-1000,-500,0,1082,1800,2026):
        q=min(range(NQ),key=lambda i:abs(Y[i]-y));t=time.time();T,f,E,th=flows(q);top=np.argsort(-T)[:6];print(Y[q],np.percentile(T,[10,25,50,75,90,99]).astype(int),[(P[i]['n'],F[i],int(T[i]),round(LL[i][0]),round(LL[i][1])) for i in top],round(time.time()-t,2))
