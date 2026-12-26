# 把世界的底（人口、來往、技術、疆域、危險的地方）整理成天災機制讀的一個檔。Python 和網頁讀同一份。
# 讀 world、history、culture 三個 json 和 hazard.json，寫 page/haz_world.json。全部是整數；人口和貨是「沒有大災、也沒有交通帶來的成長」的底。
import base64,json,os,sys,math,zlib
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
os.environ['NOECON']='1';os.environ['NODZ']='1'
P_=os.environ.get('PAGE','../page/')
if 'snap' in sys.argv:                                                       # 改了 history.py 以後：把現在的疆域存成新的起點
    H=json.load(open(P_+'history.json'));json.dump(dict(own=H['own'],pol=H['pol']),open(HERE_+'/base_own.json','w'),ensure_ascii=False,separators=(',',':'));sys.exit()
if 'reset' in sys.argv:                                                      # 把疆域改回沒有天災的樣子，重跑整條鏈以前先做
    f=P_+'history.json';H=json.load(open(f));B_=json.load(open(next(p for p in(HERE_+'/base_own.json',HERE_+'/base_own.json') if os.path.exists(p))));H['own'],H['pol']=B_['own'],B_['pol'];b=json.load(open(next(p for p in(HERE_+'/base_tech.json',HERE_+'/base_tech.json') if os.path.exists(p))));H['U'],H['K'],H['loss']=b['U'],b['K'],b['loss'];H['U'][2]=b['W'];open(f,'w').write(json.dumps(H,ensure_ascii=False,separators=(',',':')));sys.exit()
import numpy as np,flow as FL
from flow import P,D,H,C,Y,NQ,n,LL,P_
f_=lambda k:next(p for p in(HERE_+'/'+k,HERE_+'/'+k,HERE_+'/'+k) if os.path.exists(p))
B9=json.load(open(f_('base_tech.json')));H['U'][:],H['K'][:],H['loss'][:]=B9['U'],B9['K'],B9['loss'];H['U'][2]=B9['W']      # 人口和貨的底照原本寫好的技術年份；機制算出來的年份在 disaster.py 才寫進去
FL.LOSS[:]=[[[] for _ in range(n)] for _ in range(17)]
for l_ in H['loss']:
    for i_ in range(0,len(l_['c']),3):
        for t_ in l_['t']:FL.LOSS[t_][l_['c'][i_]].append((l_['c'][i_+1],l_['c'][i_+2]))
BO=json.load(open(f_('base_own.json')))                                      # 沒有天災時的疆域；history.json 的疆域會被天災改掉
HZ=json.load(open(HERE_+'/hazard.json'));TT=dict(water=4,brick=5,paper=6,ship=8,steam=9,rail=10,electric=11,net=13)
e1=lambda v:chr(35+max(0,min(89,int(v))));e2=lambda v:e1(int(v)//90)+e1(int(v)%90)
def code(v):
    """整數存成兩個字，三位有效數字。小於一百原樣，其餘 100 加上（前三位減一百）加上九百乘位數"""
    v=int(v)
    if v<100:return e2(v)
    s=str(v);return e2(100+int(s[:3])-100+900*(len(s)-3))
ED=sorted({(min(a,b),max(a,b)) for a,b in list(FL.land)+list(FL.sea)});EI={e:i for i,e in enumerate(ED)}
VT=[0]+[round(2*10**(k/13)) for k in range(89)];VA=np.array(VT)
B=[];T=[];E=[];LK=[]
for q in range(NQ):
    t,f,e,_=FL.flows(q,.3,True);pp=np.array([int(FL.pop(c,q)) for c in range(n)]);B.append(''.join(code(max(1,v)) for v in pp));T.append(''.join(code(v) for v in t))
    x=[0]*len(ED)
    for k,v in e.items():x[EI[k]]=v
    E.append(''.join(e1(int(np.abs(VA-v).argmin()) if v>=1 else 0) for v in x));r=np.argsort(np.argsort(t/np.maximum(pp,1)**.6));LK.append(''.join(str(int(v)*10//n) for v in r))
CO=HZ['co'];cll=np.array([(HZ['pt'][c][0]/32768*360-180,90-HZ['pt'][c][1]/16384*180) for c in range(n)])
xyz=lambda lo,la:np.stack([np.cos(np.radians(la))*np.cos(np.radians(lo)),np.cos(np.radians(la))*np.sin(np.radians(lo)),np.sin(np.radians(la))],-1)*6371
rain=[min(1000,round(c['gr']*760)) for c in CO];steep=[c['st'] for c in CO];low=[round(c['low']*1000) for c in CO];shelf=[round(c['shelf']*1000) for c in CO]
north=[min(1000,round(abs(cll[c][1])*16+max(0,CO[c]['z'])/6)) for c in range(n)];ONR={}
for i,r in enumerate(HZ['riv']):
    for k,c in enumerate(r['c']):ONR.setdefault(c,[]).append((i,k))
plain=[round(max(0,min(1,(14-steep[c])/12))*600) if c in ONR else 0 for c in range(n)]
marsh=[int(c in ONR and max(HZ['riv'][i]['silt'] for i,_ in ONR[c])>=2 and steep[c]<5 and 180<=rain[c]<=950 or low[c]>=150 and 300<=rain[c]<=950 and steep[c]<4) for c in range(n)]
adj=[set() for _ in range(n)]
for a,b in list(FL.land)+[k for k,d in FL.sea.items() if d<400]:adj[a].add(b);adj[b].add(a)
PT=np.concatenate([np.array(p,float).reshape(-1,2) for p in HZ['pt']]);PX=xyz(PT[:,0]/32768*360-180,90-PT[:,1]/16384*180);b_=HZ['b'];CELL=[]
for x,y,r,mx,az,la in HZ['cell']:
    w=round(r*10**(-b_*.5)*1000) if mx>=65 else 0                                      # 一百萬年幾次，六點五級以上
    if w:CELL+=[x,y,mx,az,la,min(9999,int(np.sqrt(((PX-xyz(x/32768*360-180,90-y/16384*180))**2).sum(1).min()))),w]
b1082=[FL.pop(c,min(range(NQ),key=lambda i:abs(Y[i]-1082))) for c in range(n)];dw=[round(max(1,b1082[c])**.35*(1300-min(1000,abs(rain[c]-430)*1.6))) for c in range(n)]
import facts
f0={f['k']:f for f in facts.FACT};fc=lambda k:(f0[k]['y'],f0[k]['c']);v_=[v[0] for v in HZ['vol']].index('白頭山');CAST=[]
y,c=fc('flood');CAST.append(dict(y=y,k='flood',c=c,size=2,cast='flood'))
CAST.append(dict(y=fc('ash')[0],k='erupt',vol=v_,c=int(((xyz(cll[:,0],cll[:,1])-xyz(HZ['vol'][v_][1]/32768*360-180,90-HZ['vol'][v_][2]/16384*180))**2).sum(1).argmin()),vei=6,cast='ash'))
y,c=fc('trek');CAST.append(dict(y=y-6,k='drought',c=c,size=3,years=6,R=900,cast='trek'))
y,c=fc('empty');CAST.append(dict(y=y,k='flood',c=c,size=3,cast='empty'));y,c=fc('fever');CAST.append(dict(y=y,k='plague',c=c,fresh=0,cast='fever'))
CAST.append(dict(y=1082,k='flood',c=D['vp']-1,size=1,cast='case'));y,c=fc('cut');CAST.append(dict(y=y,k='solar',c=c,force=3,cast='cut'))
W=dict(v=1,Y=Y,B=B,T=T,E=E,EV=VT,ed=[v for e in ED for v in (*e,round(FL.km(*e)))],lk=LK,pt=HZ['pt'],co=[[rain[c],round(steep[c]*10),low[c],shelf[c],plain[c],marsh[c],north[c],int(CO[c]['sea']>0),P[c]['km'],dw[c]] for c in range(n)],adj=[sorted(a) for a in adj],
    riv=[[r['n'],r['silt'],r['c']] for r in HZ['riv']],cell=CELL,b=round(b_*1000),trk=[r[1:] for r in HZ['trk']],ty=HZ['ny'],vol=HZ['vol'],mask=dict(HZ['mask'],d=base64.b64encode(zlib.decompress(base64.b64decode(HZ['mask']['d']))).decode()),tech={k:H['U'][t] for k,t in TT.items()},
    loss=[[k,l['c'][i],l['c'][i+1],l['c'][i+2]] for k,t in TT.items() for l in H['loss'] if t in l['t'] for i in range(0,len(l['c']),3)],own=BO['own'],pol={k:[v['n'],v['cap']] for k,v in BO['pol'].items()},
    chill=[[-2200,-1900],[-1100,-700],[300,600],[1300,1850]],cast=CAST,hold=[[16,-300,-180],[1,1040,1140],[17,480,540]])
import ore
W['tw']=ore.build(HZ,D,C,cll,FL)
s=json.dumps(W,ensure_ascii=False,separators=(',',':'));open(P_+'haz_world.json','w').write(s);print('haz_world.json',len(s.encode())//1024,'KB',{k:len(json.dumps(v,ensure_ascii=False))//1024 for k,v in W.items()},'路',len(ED),'格',len(CELL)//7,'每年六點五級以上',sum(CELL[6::7])/1e6)
