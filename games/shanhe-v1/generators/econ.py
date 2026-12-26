# 示範世界的經濟：換東西、串成一圈、結盟、各地的錢、金屬、長大。規則在 econ_rules_candidate.py，這裡只把世界的條件餵進去。
# 讀 world、history、culture 三個 json，寫 econ.json。固定種子，可重現。不看誰說什麼話，只看人數、路、技術和出產，所以可以先算。
import json,os,sys,math
from collections import Counter,defaultdict
import numpy as np
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
os.environ['NOECON']='1'
import econ_rules_candidate as E,flow as FL,fast
from flow import P,D,H,C,F,Y,NQ,n,h01,used,LL,MK as GD,P_,coast
DL=FL.DL;DL.use('econ',E);SCALE=FL.SCALE;STEP=30;NOWAR=os.environ.get('NOWAR');NOPULL=os.environ.get('NOPULL');NOLEAGUE=os.environ.get('NOLEAGUE')      # 對照：沒有戰爭；方便的地方不會長大；沒有聯盟
def lag(mean,*a):return int(-math.log((h01(*a)+1)/1001)*mean)
own=[]
for c in range(n):
    o=H['own'][c];v=[0]*NQ;j=0;cur=0
    for q in range(NQ):
        while j<len(o) and o[j]<=q:cur=o[j+1];j+=2
        v[q]=cur
    own.append(v)
cap={int(k):v['cap']-1 for k,v in H['pol'].items()}
TT=dict(bronze=1,iron=3,paper=6,powder=7,ship=8,steam=9,rail=10,electric=11,net=13,star=16)
def tech(c,y):return frozenset(k for k,t in TT.items() if used(t,c,y))
# ---------- 礦：看地勢，再抽籤。沒有的地方只能用換的 ----------
MT=list(E.METALS);ORE={m:[] for m in MT}
for c in range(n):
    h=P[c]['h'];lat=LL[c][1]
    if '金' in GD[c] and h01('cu',c)<520:ORE['銅'].append(c)
    if h>.45 and h01('au',c)<75:ORE['金'].append(c)
    if h>.45 and h01('ag',c)<85:ORE['銀'].append(c)
    if h>.3 and h01('sn',c)<38:ORE['錫'].append(c)
    if h01('fe',c)<170:ORE['鐵'].append(c)
    if lat<26 and h01('al',c)<90:ORE['鋁'].append(c)
_or=json.load(open(P_+'haz_world.json'))['tw']['ore'];ORE['銅']=[c for c in range(n) if _or[c]&1];ORE['錫']=[c for c in range(n) if _or[c]&2];ORE['金']=[c for c in range(n) if _or[c]>>12&1];ORE['銀']=[c for c in range(n) if _or[c]>>13&1];ORE['鋁']=[c for c in range(n) if _or[c]>>17&1]      # 銅、錫、金、銀（鉛銀礦）、鋁和科技機制同一份（haz/ore.py），才不會地圖上有礦、機制說沒有
YIELD=DL.table('eco.YIELD')                                   # 一座礦一代挖幾兩，技術越好越多
MORE=(('',1),('bronze',10),('iron',22),('paper',40),('ship',70),('steam',600),('electric',5000),('net',26000))
WEAR=DL.table('eco.WEAR')                                                     # 一代磨掉、埋掉、打成別的東西（千分比）
VAL=dict(穗=12,魚=15,鹽=40,陶=20,帛=90,金=120,玉=700,羊=40,木=8,石=30)                                     # 一馱值幾天工
CHEAP=(('',1000),('paper',800),('ship',650),('steam',160),('electric',40),('net',8))                    # 機器讓東西變便宜（千分比）
def best(t,T_):
    r=t[0][1]
    for k,v in t:
        if not k or k in T_:r=v
    return r
val0=np.array([VAL[GD[c][0]] for c in range(n)],float);other=np.array([[1. if GD[i][0]!=GD[j][0] else .3 for j in range(n)] for i in range(n)])
p0=np.array([(P[c]['p'] or 60) for c in range(n)],float);fam=np.array(F)
# ---------- 做買賣的單位：最早的部落 ----------
def units():
    import marks as MX
    MX.first();return list(MX.MB),MX.T
U,T0=units();NU=len(T0);UC=[[c for c in range(n) if U[c]==u] for u in range(NU)]
NB=defaultdict(set)
for a,b in list(FL.land)+list(FL.sea):
    if U[a]!=U[b]:NB[U[a]].add(U[b]);NB[U[b]].add(U[a])
adjc=defaultdict(set)
for a,b in FL.land:adjc[a].add(b);adjc[b].add(a)
def run():
    G=[1000]*n;ST=[E.fresh(Y[0]) for _ in range(n)];LOG=[[] for _ in range(n)];MO=[None]*n;MLOG=[[] for _ in range(n)];TM=[None]*n;TLOG=[[] for _ in range(n)];MW=[{} for _ in range(n)]
    S=np.zeros((n,len(MT)));mined=np.zeros(len(MT));worn=np.zeros(len(MT));LE=[];UL=[-1]*NU;UW={};LM=[[] for _ in range(n)];FOUND=set()
    O=dict(gr=[],mat=[],coin=[],st=[],wo=[],rate=[],grp=[],T=[],hold=[]);WL=Counter()
    def ev(l,y,cause,u,ref):
        assert all(ref.get(k) is not None for k in E.CAUSES[cause][1]),(cause,ref)
        LE[l]['ev'].append([y,cause,u,ref])
    def mem(l):return [u for u in range(NU) if UL[u]==l]
    f0=None
    for q in range(NQ):
        y1=Y[q];y0=Y[q-1] if q else y1;ks=max(1,math.ceil((y1-y0)/STEP));FL.NOW_=G
        T_,f,_,thru=FL.flows(q,SCALE);dist=FL.flows.dist
        pp=np.array([FL.pop(c,q) for c in range(n)]);TE=[tech(c,y1) for c in range(n)]
        # 金屬在各地值多少：最便宜的那座礦，加上路費
        WO=np.full((n,len(MT)),np.nan);SRC=np.full((n,len(MT)),-1)
        for i,m in enumerate(MT):
            js=[j for j in ORE[m] if E.cost(m,TE[j]) is not None]
            if js:
                a=np.array([[E.cost(m,TE[j])] for j in js],float)*(1+dist[js]*E.P['FAR']/1e6);k=a.argmin(0);WO[:,i]=a.min(0);SRC[:,i]=np.array(js)[k]
            if m=='鐵':                                                    # 天上掉下來的鐵，誰都可能撿到，貴得很
                z=float(E.METALS[m]['cost'][0][1]);b=np.isnan(WO[:,i]) | (WO[:,i]>z);WO[b,i]=z;SRC[b,i]=-1
        WO[np.isinf(WO)]=np.nan;WO=np.floor(WO)
        made=np.array([[E.METALS[m]['made'] in TE[c] or (SRC[c,i]>=0 and E.METALS[m]['made'] in TE[SRC[c,i]] and dist[SRC[c,i],c]<2500) for i,m in enumerate(MT)] for c in range(n)]);ok=~np.isnan(WO)&~made
        cheap=np.array([best(CHEAP,t) for t in TE])/1000
        for k in range(1,ks+1):
            y=y0+(y1-y0)*k//ks
            # ---- 同盟免稅、同一種錢省事
            lg=[UL[U[c]] if own[c][q]==0 else -1 for c in range(n)]
            mc={m:i for i,m in enumerate(dict.fromkeys(MO))};mi=[mc[m] if m else -1 for m in MO];f1,S1=fast.favour(f,lg,mi,DL.v('eco.TOLL'),DL.v('eco.SAME'));T=S1+thru*.5
            grp=(fast.pool(f1,U,NU)>=E.P['PARTNER']);grp[np.arange(n),U]=False;gn=grp.sum(1)
            # ---- 聯盟
            if not NOLEAGUE:leagues(y,q,f1,T,pp,TE,UL,UW,LE,ev,mem,FOUND,[s['stage'] for s in ST])
            for c in range(n):
                l=UL[U[c]] if own[c][q]==0 else -1
                if (LM[c][-1][1] if LM[c] else -1)!=l:LM[c].append([y,l])
            # ---- 誰作保：國家，不然是滿了年限的聯盟
            def by(c):
                o=own[c][q]
                if o:return f'r{o}'
                l=UL[U[c]]
                if l>=0:return f'l{l}' if y-LE[l]['y']>=E.P['STANDARD'] else None
                j=int(f1[c].argmax());return f'r{own[j][q]}' if own[j][q] and ST[j]['stage']>=4 and f1[c,j]>=.05*S1[c] else None     # 沒有國家也沒有聯盟的地方，跟著用鄰國的錢
            BY=[by(c) for c in range(n)];hub={f'r{o}':cap[o] for o in cap}
            for l in {b for b in BY if b and b[0]=='l'}:hub[l]=max(UC[LE[int(l[1:])]['u']],key=lambda c:T[c])
            # ---- 對外結帳用哪種金屬
            sv=np.where(np.isnan(WO),0,WO)*S;tot=np.maximum(sv.sum(1),1e-9);tmi=[MT.index(m) if m else -1 for m in TM];sh=fast.pool(f1,tmi,len(MT))/S1[:,None]
            ch=[]
            for c in range(n):
                if ST[c]['stage']<2 or T[c]<E.LOADS[3]*.5:
                    if TM[c] and T[c]<E.LOADS[3]*.3:ch.append((c,None,'fade',dict(loads=int(T[c]))))
                    continue
                cs={m:E.appeal(m,int(1000*sh[c,i]),value=int(WO[c,i]),holding=int(1000*sv[c,i]/tot[c])) for i,m in enumerate(MT) if ok[c,i] and (S[c,i]>0 or sh[c,i]>=.05)}
                now=TM[c]
                if now and not ok[c,MT.index(now)]:ch.append((c,E.pick(cs),'mass',dict(metal=now)) if cs else (c,None,'mass',dict(metal=now)));continue
                b=E.pick(cs,now)
                if b!=now:
                    w=MW[c].setdefault(('t',b),y)
                    if y-w>=90 or now is None:ch.append((c,b,'taken' if now else 'first',dict(share=int(1000*sh[c,MT.index(b)]))))
                else:MW[c]={k_:v for k_,v in MW[c].items() if k_[0]!='t'}
            for c,b,cz,rf in ch:TM[c]=b;TLOG[c].append([y,b,cz,rf]);MW[c]={k_:v for k_,v in MW[c].items() if k_[0]!='t'}
            # ---- 買賣走到第幾步
            for c in range(n):
                te=TE[c];can,lack=E.reach(int(T[c]),int(gn[c]),TM[c],BY[c],used(1,c,y),used(3,c,y),used(2,c,y),used(6,c,y),used(8,c,y) or used(9,c,y),used(13,c,y))
                ref=dict(loads=int(T[c]),groups=int(gn[c]),metal=TM[c],by=BY[c],via=int(f1[c].argmax()) if f1[c].max()>0 else None)
                ST[c],e=E.step(ST[c],y,can,int(T[c]),ref,lack)
                if e:LOG[c].append(e)
            # ---- 用什麼當錢
            coinm={}
            def issue(b,h):
                """作保的人拿什麼鑄錢：手上多、又好分的金屬"""
                if b not in coinm:
                    z={m:E.appeal(m,0,value=int(WO[h,i]),holding=int(1000*sv[h,i]/tot[h]),coin=True) for i,m in enumerate(MT) if ok[h,i] and m not in('錫','鋁') and (S[h,i]>0 or m==TM[h])}
                    old=ISS.get(b);z={k_:v+(300 if k_==old else 0) for k_,v in z.items()};coinm[b]=ISS[b]=max(sorted(z),key=lambda m:z[m]) if z else None
                return coinm[b]
            new=[]
            for c in range(n):
                s=ST[c]['stage'];now=MO[c];b=BY[c];w=MW[c]
                if s<2:
                    if now:new.append((c,None,'fade',dict(loads=int(T[c]))))
                    continue
                if s>=4 and b:
                    h=hub[b];hs=ST[h]['stage'];m=issue(b,h)
                    want=f'數@{b}' if s>=7 else f'紙@{b}' if s>=6 else f'{m}@{b}' if m else None
                    if want and want!=now:
                        t=w.setdefault(('e',want),y)
                        if y-t>=(0 if not now or '@' not in now or now[0]!=want[0] else 30):new.append((c,want,'edict',dict(by=b)));continue
                    elif want:w.pop(('e',want),None)
                    continue
                if now and '@' in now and s>=3 and s!=4 and not b:continue        # 沒有新的官府，舊錢照樣收
                if now and '@' in now:
                    if s>=4:continue
                    m=now[0]
                    if m in MT and ok[c,MT.index(m)]:new.append((c,m,'lost',dict(need='作保的國家或聯盟')));continue
                    now=None
                cs={}
                shr=Counter()
                for j in np.nonzero(f1[c]>=.02*S1[c])[0]:
                    if MO[j]:shr[MO[j][0]]+=f1[c,j]/S1[c]
                for g in set(x for x in GD[c] if x!='金')|({'貝'} if c in coast else set())|{k_ for k_,v in shr.items() if v>=.05}:
                    if g in E.GOODS:cs[g]=E.appeal(g,int(1000*shr[g]),g in GD[c] or g=='貝' and c in coast,habit=h01('hb',U[c],g))
                    elif g in MT and s>=3 and ok[c,MT.index(g)]:cs[g]=E.appeal(g,int(1000*shr[g]),value=int(WO[c,MT.index(g)]))
                if s>=3 and TM[c]:cs[TM[c]]=E.appeal(TM[c],int(1000*(shr[TM[c]]+sh[c,MT.index(TM[c])]*.5)),value=int(WO[c,MT.index(TM[c])]))
                l=UL[U[c]] if own[c][q]==0 else -1
                if l>=0 and y-LE[l]['y']>=E.P['STANDARD']:
                    g=MO[hub[f'l{l}']]
                    if g and '@' not in g and (g in E.GOODS or s>=3 and ok[c,MT.index(g)]):cs[g]=E.appeal(g,int(1000*shr[g]),False,True,value=int(WO[c,MT.index(g)]) if g in MT else None)
                b_=E.pick(cs,now)
                if b_ and b_!=now:
                    t=w.setdefault(('m',b_),y);LG_=f'l{l}' in hub and b_==MO[hub[f'l{l}']]
                    if y-t>=90 or not now:new.append((c,b_,'mass' if now in MT and made[c,MT.index(now)] else 'first' if not now else 'edict' if LG_ and cs[b_]-E.P['EDICT']<cs.get(now,0)+E.P['MARGIN'] else 'taken',dict(share=int(1000*shr[b_]),by=f'l{l}' if l>=0 else None,metal=now)))
            for c,m,cz,rf in new:
                MO[c]=m;MLOG[c].append([y,m,cz,{k_:rf[k_] for k_ in(E.CAUSES[cz][1])}]);MW[c]={k_:v for k_,v in MW[c].items() if k_[0]=='t'}
            # ---- 挖礦、磨損、結帳
            for i,m in enumerate(MT):
                for c in ORE[m]:
                    if E.cost(m,TE[c]) is not None:z=40 if m=='鐵' and 'iron' not in TE[c] else YIELD[m]*best(MORE,TE[c])//10;S[c,i]+=z;mined[i]+=z
                z=S[:,i]*WEAR[m]//1000;S[:,i]-=z;worn[i]+=z.sum()
            w0=np.where(np.isnan(WO),0,WO);S,net=fast.settle(f1,S1,thru,val0*cheap,[s_['stage'] for s_ in ST],S,w0,E.P['BUDGET'])
            mat=(f1/2*val0[None,:]*other).sum(1)*.3*1e6/pp
            # ---- 方便的地方長大
            if not NOPULL:
                hd=T/np.maximum(pp/1000,1e-9)**.72
                for fa in range(7):
                    z=np.nonzero(fam==fa)[0];md=np.median(hd[z])
                    for c in z:G[c]=E.grow(G[c],E.aim(int(1000*hd[c]/max(md,1e-9)),ST[c]['stage'],'rail' in TE[c]))
                    a=(p0[z]*np.array([G[c] for c in z])).sum()/p0[z].sum()
                    for c in z:G[c]=max(300,round(G[c]*1000/a))
        O['gr'].append(list(G));O['mat'].append(mat);O['coin'].append(net/30/pp);O['wo'].append(WO.copy());O['st'].append([s['stage'] for s in ST]);O['grp'].append(gn.copy());O['T'].append(T.copy());O['hold'].append(S.copy())
    return dict(G=G,LOG=LOG,MLOG=MLOG,TLOG=TLOG,LE=LE,LM=LM,O=O,mined=mined,worn=worn,S=S)
ISS={}
def leagues(y,q,f1,T,pp,TE,UL,UW,LE,ev,mem,FOUND,SG):
    free=[own[c][q]==0 for c in range(n)];FF=fast.pool2(f1,U,NU,free,free);allu=fast.pool2(f1,U,NU,free,[1]*n);tu=np.maximum(allu.sum(1)-np.diag(allu),1e-9);B=FF/tu[:,None];np.fill_diagonal(B,0)
    pu=[sum(int(pp[c]) for c in UC[u] if free[c]) for u in range(NU)];Tu=[float(sum(T[c] for c in UC[u] if free[c])) for u in range(NU)];live=[u for u in range(NU) if pu[u]>0];core=[max((c for c in UC[u] if free[c]),key=lambda c:T[c],default=None) for u in range(NU)]
    te=[TE[core[u]] if core[u] is not None else frozenset() for u in range(NU)];pw=[E.strength(int(pu[u]),te[u]) for u in range(NU)]
    sg=[max([SG[c] for c in UC[u] if free[c]] or [0]) for u in range(NU)]                       # 這個部落做買賣走到第幾步
    def wait(k,need):
        t=UW.setdefault(k,y);return y-t>=need
    L=[l for l in range(len(LE)) if LE[l]['end'] is None]
    def out(l,u,cause,ref):UL[u]=-1;ev(l,y,cause,u,ref)
    def stop(l,cause,ref):
        for u in mem(l):UL[u]=-1
        LE[l]['end']=[y,cause,ref]
    # 歸了國家；聯盟的老家建了國，就是聯盟變成國家
    for l in L:
        for u in mem(l):
            if pu[u]>0:continue
            o=own[T0[u]['c']][q] or next((own[c][q] for c in UC[u] if own[c][q]),0);ck=cap.get(o);nw=ck is not None and U[ck]==u and o not in FOUND
            if nw:FOUND.add(o)
            out(l,u,'found' if nw else 'state',dict(realm=o))
        for o,ck in cap.items():
            if o not in FOUND and own[ck][q]==o and UL[U[ck]]==l:FOUND.add(o);ev(l,y,'found',U[ck],dict(realm=o))
        m=mem(l)
        if len(m)<2:stop(l,'empty',{});continue
        if LE[l]['u'] not in m or max(Tu[u] for u in m)>1.6*Tu[LE[l]['u']]:
            LE[l]['u']=max(m,key=lambda u:Tu[u]);LE[l]['mv'].append([y,LE[l]['u']])
    for o,ck in cap.items():
        if own[ck][q]==o:FOUND.add(o)
    # 談不攏，散了。之後往來還在，過幾代可能重新結盟
    for l in L:
        if LE[l]['end']:continue
        m=mem(l)
        if E.feud(y-LE[l]['y'],len(m),len({F[T0[u]['c0']] for u in m}),h01('fd',l,y)):stop(l,'feud',dict(members=len(m)))
    # 往來淡了、管不住了
    for l in L:
        if LE[l]['end']:continue
        m=mem(l);h=LE[l]['u']
        for u in m:
            if u==h:continue
            s=int(1000*sum(FF[u,v] for v in m)/tu[u]);p_=1000*sum(pw[v] for v in m if v!=u and LE[l]['how'].get(v)!='war')//max(1,pw[u])
            if E.stays(LE[l]['how'].get(u,'trade'),s,p_):UW.pop(('out',u),None)
            elif wait(('out',u),90):
                UW.pop(('out',u));w=LE[l]['how'].get(u)=='war';out(l,u,'revolt' if w else 'drift',dict(power=p_) if w else dict(share=s))
        if len(mem(l))<2:stop(l,'empty',{})
    L=[l for l in range(len(LE)) if LE[l]['end'] is None];size=lambda l:len(mem(l));rm=lambda u:E.room('bronze' in te[u],'iron' in te[u],any(used(2,c,y) for c in UC[u]))
    foe=lambda u:max([sum(pp[c] for c in range(n) if own[c][q]==o) for o in {own[j][q] for c in UC[u] if free[c] for j in adjc[c] if own[j][q]}] or [0])
    # 加入
    for u in sorted(live,key=lambda u:-Tu[u]):
        if UL[u]>=0 or sg[u]<1:continue
        c_=[(sum(FF[u,v] for v in mem(l))/tu[u],l) for l in {UL[v] for v in NB[u] if UL[v]>=0}]
        c_=[x for x in c_ if size(x[1])<rm(LE[x[1]]['u'])]
        if c_:
            s,l=max(c_);s=int(1000*s)
            if s>=E.P['GUARD']:
                z=foe(u);th=z>=3*pu[u];k=E.binds(s,th)
                if k and wait(('in',u,l),90 if k=='trade' else 30):
                    UW.pop(('in',u,l));UL[u]=l;LE[l]['how'][u]=k;ev(l,y,k,u,dict(share=s,**{'with':LE[l]['u']}) if k=='trade' else dict(share=s,foe=int(next(own[j][q] for c in UC[u] if free[c] for j in adjc[c] if own[j][q] and sum(pp[x] for x in range(n) if own[x][q]==own[j][q])==z))));continue
            else:UW.pop(('in',u,l),None)
        # 兩個部落自己結盟
        v=max((v for v in NB[u] if UL[v]<0 and pu[v]>0),key=lambda v:B[u,v]+B[v,u],default=None)
        if v is None:continue
        s=int(1000*max(B[u,v],B[v,u]));s2=int(1000*min(B[u,v],B[v,u]))
        if s>=E.P['BIND'] and s2>=E.P['BIND']//4 and max(sg[u],sg[v])>=2 and min(sg[u],sg[v])>=1:
            if wait(('new',min(u,v),max(u,v)),90+lag(DL.v('eco.PACT'),'lg',min(u,v),max(u,v))):
                UW.pop(('new',min(u,v),max(u,v)));a,b=(u,v) if Tu[u]>=Tu[v] else (v,u);l=len(LE);LE.append(dict(u=a,u0=a,y=y,end=None,ev=[],mv=[],how={a:'trade',b:'trade'}));UL[a]=UL[b]=l;ev(l,y,'trade',a,dict(share=int(1000*B[a,b]),**{'with':b}));ev(l,y,'trade',b,dict(share=int(1000*B[b,a]),**{'with':a}))
        else:UW.pop(('new',min(u,v),max(u,v)),None)
    if NOWAR:war=False
    else:war=True
    # 打仗：強的一方想要礦和路口
    prize=np.array([sum(1 for m in ORE for c in ORE[m] if U[c]==u and free[c]) for u in range(NU)]);top=np.percentile([Tu[u] for u in live],80) if live else 0
    if war:
        for u in sorted(live,key=lambda u:-pw[u]):
            l=UL[u]
            if l>=0 and LE[l]['u']!=u or 'bronze' not in te[u]:continue
            side=mem(l) if l>=0 else [u];pa=sum(pw[v] for v in side)
            if len(side)>=rm(u):continue
            for v in sorted({v for x in side for v in NB[x]}-set(side)):
                if pu[v]<=0 or not(prize[v] or Tu[v]>=top):continue
                l2=UL[v]
                if l2>=0 and LE[l2]['u']!=v:continue
                vs=mem(l2) if l2>=0 else [v];pb=sum(pw[x] for x in vs)
                if len(side)+len(vs)>rm(u) or not E.beats(pa,pb):continue
                if h01('wr',u,v,y//90)>=70:continue
                p_=1000*pa//max(1,pb)
                if l<0:
                    l=len(LE);LE.append(dict(u=u,u0=u,y=y,end=None,ev=[],mv=[],how={u:'trade'},war=1));UL[u]=l
                if l2>=0:stop(l2,'war',dict(by=u,power=p_))
                for x in vs:UL[x]=l;LE[l]['how'][x]='war';ev(l,y,'war',x,dict(by=u,power=p_))
                break
    # 兩個老大：第二大的帶著和他比較近的人走
    for l in range(len(LE)):
        if LE[l]['end']:continue
        m=mem(l);h=LE[l]['u'];o_=sorted((u for u in m if u!=h),key=lambda u:-Tu[u])
        if o_ and E.rivals(len(m),int(Tu[o_[0]]),int(Tu[h])):
            r=o_[0]
            if wait(('rv',l),90+lag(DL.v('eco.TWO'),'rv',l,h)):
                UW.pop(('rv',l));go=[u for u in m if u!=h and (u==r or B[u,r]+B[r,u]>B[u,h]+B[h,u])]
                if 2<=len(go)<=len(m)-2:
                    k=len(LE);LE.append(dict(u=r,u0=r,y=y,end=None,ev=[],mv=[],how={u:LE[l]['how'].get(u,'trade') for u in go},pa=l))
                    for u in go:UL[u]=k;ev(k,y,'split',u,{'from':l})
        else:UW.pop(('rv',l),None)
    # 兩個聯盟合起來
    for l in [l for l in range(len(LE)) if LE[l]['end'] is None]:
        if LE[l]['end']:continue
        m=mem(l);w=Counter()
        for u in m:
            for v in NB[u]:
                if UL[v]>=0 and UL[v]!=l:w[UL[v]]+=0
        for k in w:w[k]=sum(FF[u,v] for u in m for v in mem(k))/sum(tu[u] for u in m)
        if not w:continue
        k=max(sorted(w),key=lambda k:w[k]);s=int(1000*w[k])
        if s>=E.P['BIND'] and sum(Tu[u] for u in mem(k))>=sum(Tu[u] for u in m) and len(m)+size(k)<=rm(LE[k]['u']):
            if wait(('mg',l,k),90):
                stop(l,'merge',dict(share=s,**{'with':k}))
                for u in m:UL[u]=k;LE[k]['how'][u]=LE[l]['how'].get(u,'trade');ev(k,y,'merge',u,dict(share=s,**{'with':l}))
        else:UW.pop(('mg',l,k),None)

# ---------- 存檔 ----------
def ch(v,k,b=35):return chr(b+int(round(k)))if v else chr(b)
def save(R):
    O=R['O'];REF=[];RI={};ck=list(E.CAUSES)
    def ref(d):
        d={k_:g2(v) if k_ in('loads','power') else v//10*10 if k_=='share' else v for k_,v in d.items()};k=json.dumps(d,sort_keys=True,ensure_ascii=False)
        if k not in RI:RI[k]=len(REF);REF.append(d)
        return RI[k]
    L2=math.log2;g2=lambda v:int(float('%.2g'%v));g3=lambda v:int(float('%.3g'%v))
    # 金銀銅鐵每一版一個字：35 沒有，其餘是 底價 × 2^((碼−36)/k)；錫、鋁變了一成才記
    wo=[];wk=[]
    for i,m in enumerate(MT):
        a=np.array([O['wo'][q][:,i] for q in range(NQ)]).T
        if m in('金','銀','銅','鐵'):
            lo=float(np.nanmin(a));k=int(86/L2(float(np.nanmax(a))/lo));wk.append([g3(lo),k]);wo.append([''.join(chr(35 if np.isnan(v) else 36+round(k*L2(max(1,v/g3(lo))))) for v in r) for r in a])
        else:
            wk.append(None);o=[]
            for r in a:
                x=[];z=None
                for q,v in enumerate(r):
                    v=None if np.isnan(v) else g3(v)
                    if not x or (v is None)!=(z is None) or v is not None and abs(v-z)>.1*z:x+=[q,-1 if v is None else v];z=v
                o.append(x)
            wo.append(o)
    sv=[np.nan_to_num(O['wo'][q])*O['hold'][q] for q in range(NQ)];pp=[np.array([(P[c]['p'] or 60)*C['pi'][F[c]][q]*O['gr'][q][c]/1000*FL.DZ(c,Y[q]) for c in range(n)]) for q in range(NQ)]
    row=lambda f:[''.join(chr(f(q,c)) for q in range(NQ)) for c in range(n)]
    J=dict(gr=row(lambda q,c:60+round(24*L2(O['gr'][q][c]/1000))),t=row(lambda q,c:35+round(2.2*L2(1+O['T'][q][c]))),gn=row(lambda q,c:35+min(80,int(O['grp'][q][c]))),
        mat=row(lambda q,c:35+round(4*L2(1+O['mat'][q][c]/1e3))),coin=row(lambda q,c:80+(1 if O['coin'][q][c]>=0 else -1)*min(44,round(2*L2(1+abs(O['coin'][q][c])/1e3)))),
        sk=row(lambda q,c:35+min(88,round(3*L2(1+sv[q][c].sum()/pp[q][c]/1e3)))),sm=row(lambda q,c:35+(int(sv[q][c].argmax())+1 if sv[q][c].sum()>0 else 0)),
        metal=[[m,E.METALS[m]['made']] for m in MT],good={k:[v['n'],v['unit'],v['day']] for k,v in E.GOODS.items()},mine=[ORE[m] for m in MT],wo=wo,wk=wk,stage=E.STAGES,loads=E.LOADS,cause=[[k,v[0],v[2]] for k,v in E.CAUSES.items()],P=E.P,
        st=[[[e['year'],e['to'],ck.index(e['cause']),ref(e['ref']),e['since']] for e in l] for l in R['LOG']],mo=[[[y,m,ck.index(cz),ref(rf)] for y,m,cz,rf in l] for l in R['MLOG']],tm=[[[y,m,ck.index(cz),ref(rf)] for y,m,cz,rf in l] for l in R['TLOG']],
        u=U,uk=[t['k'] for t in T0],uc=[t['c'] for t in T0],lm=[[v for x in l for v in x] for l in R['LM']],
        lg=[dict(u=l['u0'],y=l['y'],end=[l['end'][0],ck.index(l['end'][1]),ref(l['end'][2])] if l['end'] else None,mv=l['mv'],ev=[[y,ck.index(cz),u,ref(rf)] for y,cz,u,rf in l['ev']],**({'war':1} if l.get('war') else {}),**({'pa':l['pa']} if 'pa' in l else {})) for l in R['LE']],ref=REF)
    J['stat']=stat(R)
    x=json.dumps(J,ensure_ascii=False,separators=(',',':'));open(P_+'econ.json','w').write(x);print('econ.json',len(x.encode())//1024,'KB',{k:len(json.dumps(v,ensure_ascii=False).encode())//1024 for k,v in J.items()})
def stat(R):
    """頁面說明用的數字"""
    O=R['O'];qa=lambda y:max(i for i in range(NQ) if Y[i]<=y);Z=dict(by=dict(Counter(e['cause'] for l in R['LOG'] for e in l)),lg=dict(Counter(e[1] for l in R['LE'] for e in l['ev'])),end=dict(Counter(l['end'][1] if l['end'] else 'now' for l in R['LE'])))
    def at(a,y):
        r=None
        for x in a:
            if x[0]<=y:r=x
        return r
    Z['stage']={y:[O['st'][qa(y)].count(k) for k in range(8)] for y in(-3000,-2000,-1000,-140,500,1082,1800,2026)}
    def money(y):
        k=Counter()
        for l in R['MLOG']:
            m=(at(l,y) or [0,None])[1]
            if m:k[m if '@' not in m else m[0]+'@']+=1
        return dict(k.most_common())
    Z['money']={y:money(y) for y in(-2000,-1000,-140,500,1082,1800,2026)};Z['kinds']={y:len({(at(l,y) or [0,None])[1] for l in R['MLOG']}-{None}) for y in(-2000,-1000,-140,500,1082,1800,2026)}
    Z['tm']={y:dict(Counter((at(l,y) or [0,None])[1] for l in R['TLOG'] if (at(l,y) or [0,None])[1]).most_common()) for y in(-2000,-1000,-140,500,1082,1800,2026)}
    # 盟裡的人用的錢有多一致：結盟那年、一百五十年後
    same=lambda y,cs:(lambda k:max(k.values())/sum(k.values()) if k else 0)(Counter(m for m in((at(R['MLOG'][c],y) or [0,None])[1] for c in cs) if m))
    A=[];B=[]
    for i,l in enumerate(R['LE']):
        y0=l['y'];y1=y0+150
        if l['end'] and l['end'][0]<y1 or y0>1500:continue
        f=lambda y:[c for c in range(n) if (at(R['LM'][c],y) or [0,-1])[1]==i]
        a,b=f(y0),f(y1)
        if len(a)>2 and len(b)>2 and sum(bool((at(R['MLOG'][c],y0) or [0,None])[1]) for c in a)>2:A.append(same(y0,a));B.append(same(y1,b))
    Z['same']=[round(100*sum(A)/max(1,len(A))),round(100*sum(B)/max(1,len(B))),len(A)]
    life=sorted((l['end'][0] if l['end'] else 3000)-l['y'] for l in R['LE']);Z['life']=[life[len(life)*k//10] for k in(1,5,9)] if life else [];Z['first']=min([l['y'] for l in R['LE']] or [0])
    # 路口和人口：前一千年最方便的五分之一，到後來長成幾倍
    q0=qa(-1000);hd=np.array([O['T'][q0][c]/max((P[c]['p'] or 60)*C['pi'][F[c]][q0]*O['gr'][q0][c]/1e6,1e-9)**.72 for c in range(n)]);k=n//5;o=np.argsort(-hd,kind='stable');Z['fifth']={y:[round(float(np.mean([O['gr'][qa(y)][c] for c in o[i*k:(i+1)*k]]))) for i in range(5)] for y in(-1000,1082,2026)}
    Z['mined']=[int(x) for x in R['mined']];Z['worn']=[int(x) for x in R['worn']];Z['left']=[int(x) for x in R['S'].sum(0)]
    f=HERE_+'/econ_control.json'
    if os.path.exists(f):Z['ctrl']=json.load(open(f))
    return Z
if __name__=='__main__':
    R=run();print('稽核',sum(len(E.audit(l)) for l in R['LOG']),'金屬總帳對得上',E.closed({},dict(zip(MT,R['mined'].tolist())),dict(zip(MT,R['worn'].tolist())),dict(zip(MT,R['S'].sum(0).tolist()))));Z=stat(R);print(json.dumps(Z,ensure_ascii=False))
    k='nodz' if os.environ.get('NODZ') else 'nowar' if NOWAR else 'nopull' if NOPULL else 'noleague' if NOLEAGUE else None
    if k:
        f=HERE_+'/econ_control.json';J=json.load(open(f)) if os.path.exists(f) else {};J[k]=dict(lg=Z['lg'],fifth=Z['fifth'],same=Z['same'],kinds=Z['kinds'],stage=Z['stage'],n=len(R['LE']));json.dump(json.loads(json.dumps(J)),open(f,'w'),ensure_ascii=False,sort_keys=True)
    elif not os.environ.get('DRY'):save(R)
