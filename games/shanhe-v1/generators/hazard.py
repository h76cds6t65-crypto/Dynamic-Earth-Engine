# 災害從哪裡來：真實的地震、颱風路徑、板塊、河流、地勢，整理成各縣的條件。寫 hazard.json，給 disaster.py 用
# 原始檔放在 SRC：usgs_m6.csv、storms.csv、plates.csv。check_isc.csv 只拿來檢查，沒有也能跑。火山表是自己整理的地名和座標，不是抄資料庫
import csv,json,math,os,sys,collections,numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
HERE_=os.path.dirname(os.path.abspath(__file__));P_=os.environ.get('PAGE','../page/');SRC=os.environ.get('SRC',HERE_+'/haz_src/')
D=json.load(open(P_+'world.json'));H=json.load(open(P_+'history.json'));P=D['P'];n=len(P);Z=np.load(HERE_+'/raster.npz');L=Z['L'];z=Z['z'];LON0,LON1,LAT0,LAT1,G=55.,160.,-14.,60.,.05;HH,WW=L.shape
px=lambda lo,la:(round((lo+180)/360*32768),round((90-la)/180*16384));ll=lambda x,y:(x/32768*360-180,90-y/16384*180)
def km(lo,la,LO,LA):
    lo,la,LO,LA=map(np.radians,(lo,la,LO,LA));q=np.sin((LA-la)/2)**2+np.cos(la)*np.cos(LA)*np.sin((LO-lo)/2)**2;return 12742*np.arcsin(np.minimum(1,np.sqrt(q)))
xyz=lambda lo,la:np.stack([np.cos(np.radians(la))*np.cos(np.radians(lo)),np.cos(np.radians(la))*np.sin(np.radians(lo)),np.sin(np.radians(la))],-1)*6371
rng=np.random.default_rng(7)
# ---------- 每縣二十個有人住的點：低、平、綠、靠河的地方多抽 ----------
land=L>0;sea=~land&(z<0);lon=LON0+(np.arange(WW)+.5)*G;lat=LAT1-(np.arange(HH)+.5)*G
import cv2
BM=cv2.imread(HERE_+'/bm/mpl_toolkits/basemap_data/bmng.jpg');bh,bw=BM.shape[:2];mx,my=np.meshgrid((lon+180)/360*bw-.5,(90-lat)/180*bh-.5);b=cv2.remap(BM,mx.astype('f4'),my.astype('f4'),cv2.INTER_AREA if 0 else cv2.INTER_LINEAR).astype('f4')
green=cv2.GaussianBlur(np.clip((b[...,1]-b[...,2])/(b.sum(2)+20)*14+.5,0,1.4),(0,0),5);bright=cv2.GaussianBlur(b.mean(2),(0,0),5)
gz=np.hypot(*np.gradient(cv2.GaussianBlur(z,(0,0),2)))/(G*111);steep=cv2.GaussianBlur(gz,(0,0),4)      # 公尺每公里
geo=json.load(open(HERE_+'/ne_10m_rivers_lake_centerlines.geojson'))['features']
SYS=[('黃河','Huang Yellow',3),('長江','Yangtze Tongtian Tuotuo',1),('恆河','Ganges Yamuna',2),('布拉馬普特拉河','Brahmaputra Dihang Damqogkanbab',2),('印度河','Indus Shiquan Chenab Sutlej',2),('湄公河','Mekong Za',1),('伊洛瓦底江','Irrawaddy Irrawaddy_Delta Nmai',1),('怒江','Nu Salween',1),
 ('西江','Xi Xun Hongshui Nanpan',1),('紅河','Red',2),('黑龍江','Amur Ergun Hailar',1),('松花江','Sungari',1),('遼河','Liao Xiliao Xar_Moron',2),('淮河','Huai',2),('漢水','Han',1),('贛江','Gan',1),('湘江','Xiang',1),('嘉陵江','Jialing',1),('渭河','Wei',3),('塔里木河','Tarim Yarkant Konqi',2),
 ('阿姆河','Amu__Darya Panj',2),('錫爾河','Syr__Darya Naryn',1),('昭披耶河','Chao_Phraya',1),('戈達瓦里河','Godävari',1),('克里希納河','Krishna',1),('納爾馬達河','Narmada',1),('默哈訥迪河','Mahäna_Nadï',1),('卡普阿斯河','Kapuas',1),('巴里托河','Barito',1),('馬哈坎河','Mahakam',1),('塞皮克河','Sepik',1),('弗萊河','Fly',1)]
def lines(names):
    names={s.replace('_',' ') for s in names.split(' ')};o=[]
    for f in geo:
        if f['geometry'] and (f['properties'].get('name_en') or f['properties'].get('name')) in names and f['properties']['scalerank']<=8:
            g=f['geometry'];o+=[np.array(l)[:,:2] for l in(g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]) if len(l)>1]
    return [l for l in o if ((l[:,0]>66)&(l[:,0]<152)&(l[:,1]>-12)&(l[:,1]<57)).any()]
dsea=nd.distance_transform_edt(~cv2.erode(sea.astype('u1'),np.ones((3,3),'u1')).astype(bool))*G*111
RIV=[];allr=np.zeros((HH,WW),'u1')
for nm,ns,silt in SYS:
    m=np.zeros((HH,WW),'u1');Ls=lines(ns)
    for l in Ls:cv2.polylines(m,[np.round(np.stack([(l[:,0]-LON0)/G,(LAT1-l[:,1])/G],1)).astype('i4')],False,1,1)
    if nm=='漢水':m[:, :int((104-LON0)/G)]=0;m[:, int((116-LON0)/G):]=0       # 名字相同的別條河不要
    if nm=='贛江':m[:, :int((113-LON0)/G)]=0
    if not m.any():print('找不到',nm);continue
    ys,xs=np.nonzero(cv2.dilate(m,np.ones((3,3),'u1')));w=np.zeros((HH,WW),bool);w[ys,xs]=1;lb,k=nd.label(w,np.ones((3,3)));c=np.bincount(lb.ravel());c[0]=0;w=lb==c.argmax();ys,xs=np.nonzero(w)
    sc=np.where(dsea[ys,xs]<120,dsea[ys,xs],1e4+z[ys,xs]);i=sc.argmin();dist=np.full((HH,WW),1e9);dist[ys[i],xs[i]]=0;Q=collections.deque([(ys[i],xs[i])])
    while Q:
        y,x=Q.popleft()
        for dy,dx in((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            Y,X=y+dy,x+dx
            if 0<=Y<HH and 0<=X<WW and w[Y,X] and dist[Y,X]>dist[y,x]+1:dist[Y,X]=dist[y,x]+1;Q.append((Y,X))
    allr|=m;cs=[]
    ym,xm=np.nonzero(m&(dist<1e8));kk=L[ym,xm]
    for c in np.unique(kk[kk>0]):
        s=kk==c
        if s.sum()>=8:cs.append((float(np.median(dist[ym[s],xm[s]]))*G*111,int(c)-1,float(np.median(z[ym[s],xm[s]])),float(np.median(steep[ym[s],xm[s]]))))
    cs.sort();RIV.append(dict(n=nm,silt=silt,c=[c for _,c,_,_ in cs],km=[round(a) for a,_,_,_ in cs],z=[round(e) for _,_,e,_ in cs],st=[round(s,1) for *_,s in cs]))
dr=nd.distance_transform_edt(~allr.astype(bool))*G*111
score=(np.clip(green,.05,1.2)+.5*np.exp(-dr/25))*np.exp(-np.maximum(z,0)/1800)*np.exp(-steep/14)
PT=[];CO=[]
for c in range(n):
    ys,xs=np.nonzero(L==c+1);w=score[ys,xs]+1e-4;k=min(20,len(ys));o=np.argsort(-np.log(np.clip(rng.random(len(ys)),1e-9,1))*-1/w*-1)[:k] if 0 else np.argsort(np.log(np.clip(rng.random(len(ys)),1e-9,1))/w)[::-1][:k]
    p=[px(lon[x],lat[y]) for y,x in zip(ys[o],xs[o])];s=H['site'][c];sy,sx=(90-0,0);p=[tuple(s[:2])]*3+p     # 主聚落住的人多，算三份
    PT.append(p);X=np.array([ll(*q) for q in p]);j=np.clip(((LAT1-X[:,1])/G).astype(int),0,HH-1);i=np.clip(((X[:,0]-LON0)/G).astype(int),0,WW-1)
    near=dsea[j,i]<30;lowp=(z[j,i]<15)&(dsea[j,i]<60)
    ye,xe=int((LAT1-X[0,1])/G),int((X[0,0]-LON0)/G);box=z[max(0,ye-30):ye+30,max(0,xe-30):xe+30];sb=sea[max(0,ye-30):ye+30,max(0,xe-30):xe+30];shelf=float(((box>-60)&sb).sum()/max(1,sb.sum())) if near.any() else 0
    m=L==c+1;CO.append(dict(z=round(float(np.median(z[j,i]))),st=round(float(np.median(steep[j,i])),1),sea=round(float(near.mean()),2),low=round(float(lowp.mean()),2),shelf=round(shelf,2),gr=round(float(green[m].mean()),2)))
g_=np.array([c['gr'] for c in CO]);print('綠度分位',np.percentile(g_,[5,25,50,75,95]).round(2))
for nm,lo,la in(('西安',108.9,34.3),('新德里',77.2,28.6),('曼谷',100.5,13.7),('雅加達',106.8,-6.2),('喀什',76,39.4),('大同',113.3,40.1),('東京',139.7,35.7),('海德拉巴',78.5,17.4),('武漢',114.3,30.6),('大馬士革外',68.2,25.3)):
    c=L[int((LAT1-la)/G),int((lo-LON0)/G)]-1;print(nm,P[c]['n'],CO[c])
for r in RIV:print(r['n'],len(r['c']),r['km'][:3],r['km'][-1],r['z'][:6],[P[c]['n'] for c in r['c'][:4]])
# ---------- 地震：用 1973 年以後的真實紀錄推哪裡常震，再用更早的紀錄檢查 ----------
EQ=[(float(r['longitude']),float(r['latitude']),float(r['depth_km'] or 0),float(r['magnitude']),int(r['year'])) for r in csv.DictReader(open(SRC+'usgs_m6.csv'))];EQ=[e for e in EQ if e[2]<=70 and e[4]>=1973];A=np.array(EQ);print('1973 年以後的淺層強震',len(A))
S=.5;gx=np.arange(60,156,S)+S/2;gy=np.arange(-13,58,S)+S/2;GX,GY=np.meshgrid(gx,gy);cell=xyz(GX.ravel(),GY.ravel());area=np.cos(np.radians(GY.ravel()))*(S*111)**2
V=xyz(A[:,0],A[:,1]);T=cKDTree(V);d3=T.query(V,k=4)[0][:,3];sg=np.clip(d3,40,260)
def smooth(V,sg):
    r=np.zeros(len(cell))
    for v,s in zip(V,sg):
        d2=((cell-v)**2).sum(1);k=np.exp(-d2/(2*s*s));r+=k/k.sum()
    return r/len(V)
ks=smooth(V,sg)
pb=[{k:v if k=='STEPCLASS' else float(v) for k,v in f.items()} for f in csv.DictReader(open(SRC+'plates.csv'))];pl=np.zeros(len(cell));SW=dict(SUB=1.,CCB=.8,OCB=.6,CTF=.5,OTF=.25,CRB=.12,OSR=.05);sub=[];az=[]
for s in pb:
    lo,la=(s['STARTLONG']+s['FINALLONG'])/2,(s['STARTLAT']+s['FINALLAT'])/2
    if not(55<lo<160 and -16<la<60):continue
    v=xyz(np.array(lo),np.array(la));d2=((cell-v)**2).sum(1);k=np.exp(-d2/(2*70.**2));pl+=k/k.sum()*s['STEPLENGTH']*s['VELOCITYLE']*SW.get(s['STEPCLASS'],.1);az.append((v,s['AZIMUTHCEN']))
    if s['STEPCLASS'] in('SUB','OCB','CCB'):sub.append((v,s['STEPCLASS']))
pl/=pl.sum();gi=np.clip(((GX.ravel()-LON0)/G).astype(int),0,WW-1);gj=np.clip(((LAT1-GY.ravel())/G).astype(int),0,HH-1);un=area/area.sum()
chk=[(float(r[0]),float(r[1]),int(r[2]),float(r[3])) for r in csv.reader(open(SRC+'check_isc.csv'))] if os.path.exists(SRC+'check_isc.csv') else []
def lik(w,sel):
    d=(w[0]*ks+w[1]*pl+w[2]*un)/area;j=[int((la+13)/S)*len(gx)+int((lo-60)/S) for lo,la,y,m in chk if sel(y) and 60<=lo<156 and -13<=la<58];return float(np.mean(np.log(d[j]/(1/area.sum())))),d,j
WT=(.8,.16,.04)                                                           # 用 1904–1949 年的紀錄挑出來的配比，見下面
if chk:
    best=max(((a,b,1-a-b) for a in np.arange(0,1.01,.08) for b in np.arange(0,1.01-a,.08) if 1-a-b>=.02),key=lambda w:lik(w,lambda y:y<1950)[0]);print('用 1904–1949 年挑的配比',np.round(best,2),'得分',round(lik(best,lambda y:y<1950)[0],2))
    for nm,w in(('挑好的',WT),('只看紀錄',(.98,0,.02)),('只看板塊',(0,.98,.02)),('到處一樣',(0,0,1))):
        s,d,j=lik(w,lambda y:1950<=y<=1972);o=np.argsort(-d);cum=np.cumsum(area[o])/area.sum();rk=np.empty(len(d));rk[o]=cum;print(' 檢查 1950–1972',nm,'平均對數得分',round(s,2),'落在最危險兩成面積的地震',round(100*float(np.mean(rk[j]<=.2))),'%',len(j))
rate=(WT[0]*ks+WT[1]*pl+WT[2]*un)*len(A)/(2026-1973+1)*1000      # 每格一千年幾次六級以上
sv=np.array([s[0] for s in sub]);st=cKDTree(sv);ds,di=st.query(cell);AZ=cKDTree(np.array([a[0] for a in az]));da,ia=AZ.query(cell)
cp=np.array([ll(*PT[c][0]) for c in range(n)]);CP=xyz(cp[:,0],cp[:,1])
mm=np.where((ds<220)&np.array([sub[i][1]=='SUB' for i in di]),91,np.where((ds<450)&np.array([sub[i][1]!='OCB' for i in di]),86,np.where(ks/area>np.median(ks/area),80,74)))
nr=cKDTree(CP).query(cell)[0]
keep=np.flatnonzero((rate>.15)&(nr<900));CE=[[*px(GX.ravel()[i],GY.ravel()[i]),round(float(rate[i]),3),int(mm[i]),int(az[ia[i]][1]) if da[i]<500 else -1,int(land[gj[i],gi[i]])] for i in keep];print('震源格',len(CE),'每千年六級以上',round(float(rate.sum())),'留下',round(float(rate[keep].sum())))
bv=np.log10(np.e)/(A[A[:,3]>=6][:,3].mean()-5.95);print('b 值',round(float(bv),2))
# ---------- 颱風：1980 年以後的真實路徑 ----------
TR=collections.defaultdict(list)
for r in csv.DictReader(open(SRC+'storms.csv')):
    if r['wind']:TR[r['track_id']].append((float(r['lon']),float(r['lat']),float(r['wind']),r['time'][11:13],int(r['season'])))
cp=np.array([ll(*PT[c][0]) for c in range(n)]);CP=xyz(cp[:,0],cp[:,1]);csea=np.array([c['sea'] for c in CO]);NS=np.zeros(n);trk=[];yrs=set()
def wind(d,v):return np.where(d<=45,v,v*(45/np.maximum(d,45))**.62)
PTS=[xyz(*np.array([ll(*q) for q in p]).T) for p in PT]
for k,t in sorted(TR.items()):
    t=[p for p in t if 55<p[0]<160 and -15<p[1]<55]
    if len(t)<3 or max(p[2] for p in t)<64:continue
    yrs.add(t[0][4]);q=xyz(*np.array([(p[0],p[1]) for p in t]).T);v=np.array([p[2] for p in t]);d=np.sqrt(((CP[:,None]-q[None])**2).sum(2));w=wind(d,v[None]).max(1);NS+=(w>=64)
    if v.max()>=96 and w.max()>=80:
        s=[p for i,p in enumerate(t) if p[3] in('00','12') or i in(0,len(t)-1)];trk.append([t[0][4]]+[x for p in s for x in(*px(p[0],p[1]),int(p[2]))])
ny=max(yrs)-min(yrs)+1;print('颱風',min(yrs),max(yrs),'強颱路徑',len(trk),'最常被颶風等級掃到的縣（每十年）',[(P[i]['n'],round(NS[i]/ny*10,1),cp[i].round()) for i in np.argsort(-NS)[:5]])
# ---------- 火山：自己整理的清單 [名字, 緯度, 經度, 多活躍, 最大到幾級] ----------
VO=[l.split() for l in '''富士山 35.36 138.73 10 6|淺間山 36.41 138.53 12 5|櫻島 31.59 130.66 16 7|阿蘇山 32.88 131.10 12 6|鬼界 30.79 130.31 8 7|雲仙岳 32.76 130.30 6 5|磐梯山 37.60 140.07 5 5|十和田 40.46 140.92 7 6|有珠山 42.54 140.84 8 5|駒岳 42.06 140.68 9 5|樽前山 42.69 141.38 9 5|摩周 43.57 144.56 6 6|白頭山 41.98 128.08 5 7|漢拏山 33.36 126.53 2 5|鬱陵島 37.50 130.87 2 6|大屯山 25.17 121.52 2 5|龜山島 24.85 121.92 2 5|騰衝 25.23 98.50 1 5|五大連池 48.72 126.12 1 5|雷瓊 19.70 110.10 1 5
皮納圖博 15.13 120.35 7 6|塔爾 14.00 121.00 13 6|馬榮 13.26 123.69 14 5|布盧桑 12.77 124.05 8 5|坎拉翁 10.41 123.13 8 5|帕克 6.11 124.89 5 6|巴布延 19.52 121.94 6 5|希博希博 9.20 124.67 5 5
喀拉喀托 -6.10 105.42 13 7|坦博拉 -8.25 118.00 6 7|林賈尼 -8.42 116.47 8 7|默拉皮 -7.54 110.45 16 5|克盧德 -7.93 112.31 13 5|塞梅魯 -8.11 112.92 14 5|布羅莫 -7.94 112.95 10 5|伊真 -8.06 114.24 8 6|阿貢 -8.34 115.51 9 5|巴杜爾 -8.24 115.38 9 6|加隆貢 -7.25 108.06 8 5|帕潘達延 -7.32 107.73 7 5|錫納朋 3.17 98.39 5 5|葛林芝 -1.70 101.26 9 5|馬拉皮 -0.38 100.47 10 5|登博 -4.03 103.13 7 5|梭普坦 1.11 124.74 9 5|洛孔 1.36 124.79 9 5|阿武 3.69 125.45 8 5|加馬拉馬 0.80 127.33 10 5|杜科諾 1.69 127.89 9 5|班達阿比 -4.52 129.87 8 5|桑格昂 -8.20 119.07 7 5|克里穆圖 -8.77 121.82 5 5|伊里維隆 -8.53 123.57 6 5
馬南 -4.08 145.04 10 5|長島 -5.36 147.12 5 6|拉明頓 -8.95 148.15 4 5|帕戈 -5.58 150.52 6 6|烏拉旺 -5.05 151.33 10 5|巴倫島 12.28 93.86 6 5'''.replace('\n','|').split('|')]
VO=[[a,*px(float(lo),float(la)),int(w),int(m)] for a,la,lo,w,m in VO];print('火山',len(VO))
# ---------- 各縣多久碰到一次，給畫面看 ----------
CX=np.array([ll(c[0],c[1]) for c in CE]);CV=xyz(CX[:,0],CX[:,1])
def quake8(c):
    """這縣主聚落一千年碰到幾次會倒房子的震度（八度以上）"""
    d=np.sqrt(((CV-CP[c])**2).sum(1));r=0.
    for m in np.arange(6.05,9.15,.1):
        R=np.maximum(0,d-10**(.59*m-2.44)*.35);I=1.5*m+3.4-np.log(R**2+225)
        r+=float((np.array([x[2] for x in CE])*(10**-(m-.05-6)-10**-(m+.05-6))*(I>=8)*(m<=np.array([x[3] for x in CE])/10)).sum())
    return r
q8=[quake8(c) for c in range(n)];print('八度以上，幾年一次（10/50/90%）',np.percentile(1000/np.maximum(q8,1e-3),[10,50,90]).astype(int),'最常',[(P[i]['n'],round(1000/q8[i]),cp[i].round()) for i in np.argsort(-np.array(q8))[:5]])
V8=xyz(*np.array([ll(v[1],v[2]) for v in VO]).T);dv=np.sqrt(((CP[:,None]-V8[None])**2).sum(2))
eqs=[[*px(e[0],e[1]),round(e[3]*10),e[4]] for e in EQ if e[3]>=6.5 and 62<e[0]<153 and -13<e[1]<57]
import base64,zlib
MS=.25;mk=np.array([[1 if sea[min(HH-1,int((LAT1-la)/G)),min(WW-1,int((lo-LON0)/G))] else 0 for lo in np.arange(60,156,MS)+MS/2] for la in np.arange(-13,58,MS)+MS/2],np.uint8);MK=dict(w=mk.shape[1],h=mk.shape[0],lo0=60,la0=-13,s=MS,d=base64.b64encode(zlib.compress(np.packbits(mk).tobytes(),9)).decode())
J=dict(mask=MK,pt=[[v for q in p for v in q] for p in PT],co=CO,riv=RIV,cell=CE,b=round(float(bv),2),trk=trk,ny=ny,vol=VO,q8=[round(v,3) for v in q8],ts=[round(v/ny*1000,1) for v in NS],vk=[round(float(v)) for v in dv.min(1)],vi=[int(v) for v in dv.argmin(1)],eq=eqs,span=[1973,2026,int(min(yrs)),int(max(yrs))])
s=json.dumps(J,ensure_ascii=False,separators=(',',':'));open(HERE_+'/hazard.json','w').write(s);print('hazard.json',len(s.encode())//1024,'KB',{k:len(json.dumps(v,ensure_ascii=False))//1024 for k,v in J.items()})
