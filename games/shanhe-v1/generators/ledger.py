# 示範世界的帳：誰往來多、什麼時候開始記數、記貨、記人，什麼時候寫字。規則在 ledger_rules_candidate.py。
# 讀 world、history、culture 三個 json，寫 ledger.json，並把「文字」這一項學會的年份改寫進 history.json。固定種子，可重現。
# base_writing.json 是改寫以前的年份：機器時代以後才有學校的地方，仍用那時的年份當最晚的期限。
import json,os,sys,math
from collections import Counter,defaultdict
import numpy as np
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import ledger_rules_candidate as LD, flow as FL, faith as FW
from flow import P,D,H,C,F,Y,NQ,n,h01,used,LL,MK as GD,P_
if os.environ.get('SNAP'):json.dump(dict(K2=H['K'][2],U2=H['U'][2],U6=H['U'][6]),open(HERE_+'/base_writing.json','w'),separators=(',',':'));print('已把 history.json 現在的年份存成起點');sys.exit()   # 只在剛跑完 history.py 之後用
B0=json.load(open(HERE_+'/base_writing.json'));H['U'][2]=list(B0['U2']);H['K'][2]=list(B0['K2']);_ty=next((p for p in(HERE_+'/tech_years.json',HERE_+'/tech_years.json') if os.path.exists(p)),None);B0['U6']=json.load(open(_ty))['U6'] if _ty else B0['U6'];H['U'][6]=list(B0['U6'])   # 每次都從同一份起點算；印書的年份由科技機制決定
DL=FL.DL;DL.use('ledger',LD);SCALE=FL.SCALE;SHUF=bool(os.environ.get('SHUFFLE'))
def lag(mean,*a):return int(-math.log((h01(*a)+1)/1001)*mean)
def rle(a,q,w=2):
    v=None
    for i in range(0,len(a),w):
        if a[i]<=q:v=a[i+1]
        else:break
    return v
own=[[rle(H['own'][c],q) or 0 for q in range(NQ)] for c in range(n)];LG=np.array([[rle(C['L'][c],q) for q in range(NQ)] for c in range(n)])
cap={int(k):v['cap']-1 for k,v in H['pol'].items()};SC=C['sc']
def tribes0():
    """最早那一版的部落，用來數「和幾群人來往」。"""
    import marks as MX
    MX.first();return list(MX.MB)
adjw=defaultdict(dict)
for c in D['C']:
    if c[0] and c[1]:adjw[c[0]-1][c[1]-1]=adjw[c[1]-1][c[0]-1]=620
for r in H['road']:adjw[r[0]][r[1]]=adjw[r[1]][r[0]]=1000
FA=FW.wave(adjw,F,P,h01)
def run():
    T0=tribes0();ST=[LD.fresh(Y[0]) for _ in range(n)];PR=[[] for _ in range(n)];LOG=[[] for _ in range(n)];WR=[None]*n;TT=[];TOP=[];perm=np.random.RandomState(7).permutation(n) if SHUF else None
    lastq=None;EE=[]
    for q in range(NQ):
        T,f,E,thru=FL.flows(q,SCALE,True)
        S0=np.maximum(f.sum(1),1);groups=[len({T0[j] for j in np.nonzero(f[c]>=.02*S0[c])[0]}|({T0[j] for j in range(n) if own[j][q]==own[c][q]} if own[c][q] and cap.get(own[c][q])==c else set())) for c in range(n)]
        # 國家的倉庫：管轄的縣每年繳糧繳布到都城，都城的帳就多
        for k_,v_ in cap.items():
            if own[v_][q]!=k_:continue
            for c in range(n):
                if own[c][q]==k_ and c!=v_:g_=FL.pop(c,q)/1000*LD.P['TITHE'];f[v_,c]+=g_;f[c,v_]+=g_;T[v_]+=g_;T[c]+=g_
        TT.append(T);EE.append(E);S=np.maximum(f.sum(1),1)
        if SHUF:T=T[perm]
        tongue=[int(1000*f[c][LG[:,q]!=LG[c,q]].sum()/S[c]) for c in range(n)]
        goods=[len({g for j in np.nonzero(f[c]>=.02*S[c])[0] for g in GD[j][:1]}|set(GD[c])) for c in range(n)]
        TOP.append((groups,tongue,goods));bp=[int(x) for x in f.argmax(1)]
        for c in range(n):
            if f[c].max()>0 and (not PR[c] or PR[c][-1]!=bp[c]):PR[c]+=[q,bp[c]]
        y1=Y[q];y0=Y[q-1] if q else y1;k=max(1,math.ceil((y1-y0)/30))
        for i in range(1,k+1):
            y=y0+(y1-y0)*i//k;T_=T if not q or SHUF else TT[q-1]+(T-TT[q-1])*i/k;act=[]
            for c in range(n):
                s=ST[c]
                if s['stage']==4:continue
                t=int(T_[c]);X=[];o=own[c][q]
                w=LD.wants(s['stage'],t,goods[c],groups[c])
                if w:X.append(dict(cause=w,ref={'many':dict(loads=t),'kinds':dict(goods=goods[c]),'strangers':dict(groups=groups[c])}[w],more=lag(DL.v('led.STEP'),'st',c,s['stage'])))
                if s['stage']<3:
                    j=max((j for j in np.nonzero(f[c]>=.03*S[c])[0] if ST[j]['stage']>s['stage']),key=lambda j:f[c,j],default=None)
                    if j is not None and t>=LD.P['LOADS'][s['stage']]*.6:X.append(dict(cause='copy',ref=dict(via=int(j)),more=lag(DL.v('led.COPY'),'cp',c,s['stage'])))
                if s['stage'] and t<LD.P['LOADS'][s['stage']-1]*LD.P['FADE']//1000:X.append(dict(cause='fade',ref=dict(loads=t),more=lag(DL.v('led.FADE'),'fd',c,s['stage'])))
                can=used_w(c,y)                                       # 城邦荒廢的那幾百年，學了也留不住
                v=[int(j) for j in np.nonzero(f[c]>0)[0] if WR[j] is not None and used_w(j,y)]
                if can and not v and LD.coins(s['stage'],s['at'],y,t,tongue[c],groups[c],o or c in FL.CITY and y<FL.CITY[c]):X.append(dict(cause='names',ref=dict(tongue=tongue[c],groups=groups[c],since=s['at']),more=lag(DL.v('led.NAMES'),'nm',c)))
                if can and v and s['stage']>=2:
                    sh=1000*sum(f[c,j] for j in v)/S[c];j=max(v,key=lambda j:f[c,j])
                    if sh>=LD.P['SHARE']:
                        same=any(SC[j]==SC[c] for j in v);X.append(dict(cause='learn' if same else 'idea',ref=dict(via=max((j for j in v if SC[j]==SC[c]),key=lambda j:f[c,j],default=j)),more=lag((DL.v('led.LEARN') if same else DL.v('led.IDEA'))*max(.35,min(3.,(LD.P['LOADS'][2]*2.5/max(t,1))**.5)),'ln',c)))
                k_=cap.get(o)
                if can and o and k_ is not None and k_!=c and own[k_][q]==o and WR[k_] is not None and used_w(k_,y):X.append(dict(cause='rule',ref=dict(realm=o),more=lag(DL.v('led.RULE'),'rl',c)))
                if can and c in FA and FA[c][1]>=0 and y>=FA[c][0] and WR[FA[c][1]] is not None:X.append(dict(cause='faith',ref=dict(via=FA[c][1]),more=lag(DL.v('led.FAITH'),'fa',c)))
                if y>=B0['U2'][c] and y>=1750:X.append(dict(cause='school',ref=dict(year=y)))
                ST[c],e=LD.step(s,y,X)
                if e:e['q']=q;LOG[c].append(e);act.append((c,e))
            for c,e in act:
                if e['to']==4:WR[c]=y;known[SC[c]]=True
    return LOG,WR,TT,EE,TOP,PR
known=defaultdict(bool)
# ---------- 數字的記法：五個地方各有一套，拼法是同一份規則 ----------
# 方字的數字照甲骨文的樣子畫（1 到 4 橫畫疊起來）；其他四套是自創的，做法參考真實世界的刻痕、泥丸印、點槓和繩結
SYS={0:dict(n='疊橫畫',kind='mult',base=10,bare=1,how='一到四橫畫疊起來，五以後另有記號；先寫幾個，再寫百、千'),
1:dict(n='點和槓',kind='add',base=20,signs=[[1,'點'],[5,'槓'],[20,'圈'],[100,'雙圈'],[400,'葉'],[8000,'花']],how='一點是一，一槓是五，二十進一圈'),
2:dict(n='繩結',kind='place',base=10,how='繩上分段打結，越前面的段單位越大；空一段就是沒有'),
3:dict(n='泥丸印',kind='add',base=60,signs=[[1,'錐'],[10,'丸'],[60,'大錐'],[600,'大錐帶丸'],[3600,'大丸']],how='小錐是一，圓丸是十，六十換大錐'),
4:dict(n='刻痕',kind='add',base=10,signs=[[1,'劃'],[5,'叉口'],[10,'叉'],[50,'叉劃'],[100,'框'],[500,'半框'],[1000,'滿框']],how='一劃一個，五個刻開口，十個刻叉')}
ZERO=dict(n='位值和零',kind='place',base=10,digits=1,zero=1,how='十個記號，擺在哪一位就是多少，空位寫零')
def save(LOG,WR,TT,EE,TOP,PR):
    REF=[];RI={};WR=[9999 if w is None else w for w in WR]                                  # 9999：到最後都沒有學會寫字（數字改得很極端才會）
    def ref(d):
        k=json.dumps(d,sort_keys=True,ensure_ascii=False)
        if k not in RI:RI[k]=len(REF);REF.append(d)
        return RI[k]
    ck=list(LD.CAUSES);keys=sorted({e for E in EE for e in E});cls=[]
    for q in range(NQ):
        v=np.array([EE[q].get(e,0.) for e in keys]);z=np.sort(v)[::-1];m=len(z);t=[max(z[int(m*x)],LD.P['LOADS'][0]*y) for x,y in((.03,1.5),(.09,1),(.2,.5),(.42,.2))];cls.append((v[:,None]>=np.array(t)[None,:]).sum(1))
    cls=np.array(cls).T;ed=[]
    for i,(a,b) in enumerate(keys):
        o=[]
        for q in range(NQ):
            if not o or o[-1]!=cls[i][q]:o+=[q,int(cls[i][q])]
        if any(o[1::2]):ed.append([a,b,2 if (a,b) in FL.road else 1 if (a,b) in FL.sea else 0]+o)
    born={}
    for s in range(5):
        c=min((c for c in range(n) if SC[c]==s),key=lambda c:WR[c]);e=LOG[c][-1] if WR[c]<9999 else dict(cause='school',ref={});born[s]=dict(c=c,y=WR[c],cause=e['cause'],via=e['ref'].get('via',-1))
    tot=Counter(e['cause'] for L in LOG for e in L);q0=Y.index(-1000);o=np.argsort(-TT[q0],kind='stable');k=n//5;W=np.array(WR);from scipy.stats import spearmanr
    J=dict(good=FL.GOOD,g=[''.join(x) for x in GD],stage=LD.STAGES,cause=[[k_,v[0],-1 if v[1] is None else v[1]] for k_,v in LD.CAUSES.items()],P=LD.P,sys=SYS,zero=ZERO,
        t=[''.join(chr(35+min(90,round(3*math.log2(max(1,TT[q][c]))))) for q in range(NQ)) for c in range(n)],pr=PR,
        log=[[[e['q'],e['year'],e['old'],e['to'],ck.index(e['cause']),ref(e['ref']),e['since']] for e in L] for L in LOG],ref=REF,edge=ed,born=born,
        stat=dict(by=dict(tot),fifth=[int(np.median(W[o[i*k:(i+1)*k]])) for i in range(5)],rho=round(float(spearmanr(TT[q0],W).statistic),2),old=[int(np.median(np.array(B0['U2'])[o[i*k:(i+1)*k]])) for i in range(5)],
        ctrl=json.load(open(HERE_+'/ledger_control.json')) if os.path.exists(HERE_+'/ledger_control.json') else None))
    x=json.dumps(J,ensure_ascii=False,separators=(',',':'));open(P_+'ledger.json','w').write(x);print('ledger.json',len(x.encode())//1024,'KB 路段',len(ed),J['stat'])
    H['U'][2]=[int(w) for w in WR];H['K'][2]=[int(LOG[c][-1]['since']) if WR[c]<9999 else 9999 for c in range(n)];H['U'][6]=[min(9999,max(a,w+13)) for a,w in zip(B0['U6'],WR)]
    json.dump(H,open(P_+'history.json','w'),ensure_ascii=False,separators=(',',':'))
def used_w(c,y):return not any(a<=y<b for a,b in FL.LOSS[2][c])
if __name__=='__main__':
    # BASE=1 只把 history.json 的文字年份還原成起點；SHUFFLE=1 把往來多寡打亂，當對照，寫 ledger_control.json；DRY=1 只算不寫
    if os.environ.get('BASE'):json.dump(H,open(P_+'history.json','w'),ensure_ascii=False,separators=(',',':'));print('已還原');sys.exit()
    LOG,WR,TT,EE,TOP,PR=run();tot=Counter(e['cause'] for L in LOG for e in L);print(dict(tot));print('稽核',sum(len(LD.audit(L)) for L in LOG),'沒有文字',sum(w is None for w in WR))
    for s in range(5):
        c=min((c for c in range(n) if SC[c]==s and WR[c] is not None),key=lambda c:WR[c]);e=LOG[c][-1];print('字',s,P[c]['n'],c,'F',F[c],WR[c],e['cause'],e['ref'],[round(x) for x in LL[c]],'T',int(TT[e['q']][c]),[(z['year'],z['to'],z['cause']) for z in LOG[c]])
    U0=np.array(B0['U2']);W=np.array([9999 if w is None else w for w in WR]);print('舊',np.percentile(U0,[0,5,10,25,50,75,90]).astype(int),'新',np.percentile(W,[0,5,10,25,50,75,90]).astype(int))
    for f in range(7):
        z=[c for c in range(n) if F[c]==f];print(f,'舊',int(np.median(U0[z])),min(U0[z]),'新',int(np.median(W[z])),min(W[z]))
    for y in(-3500,-3000,-2500,-2000,-1500,-1000,-500,0,500,1000):
        st=[max([0]+[e['to'] for e in L if e['year']<=y][-1:]) for L in LOG];print(y,Counter(st))
    q0=Y.index(-1000);t=TT[q0];o=np.argsort(-t);k=n//5;print('往來最多的五分之一到最少：寫字年份中位數',[int(np.median(W[o[i*k:(i+1)*k]])) for i in range(5)]);from scipy.stats import spearmanr;print('等級相關',spearmanr(t,W).statistic, '舊',spearmanr(t,U0).statistic)
    if SHUF:json.dump(dict(fifth=[int(np.median(W[o[i*k:(i+1)*k]])) for i in range(5)],rho=round(float(spearmanr(t,W).statistic),2)),open(HERE_+'/ledger_control.json','w'))
    elif not os.environ.get('DRY'):save(LOG,WR,TT,EE,TOP,PR)
