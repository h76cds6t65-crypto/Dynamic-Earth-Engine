# 示範世界的部落、徽記和最早的地名。規則在 mark_rules_candidate.py，圖在 pics.py；這裡只把世界的條件餵進去。
# 讀 world、history、culture、han、packs，寫 marks.json。固定種子，可重現；不改動文字、口語、傳說。
import json,os,sys,re,math,hashlib,random
from collections import defaultdict,Counter,deque
import numpy as np
from scipy.optimize import linear_sum_assignment as hung
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import mark_rules_candidate as MR, script_rules_candidate as SR, pics as PX, scr, dials_candidate as DL
DL.use('mark',MR);DL.use('script',SR)
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));D,H,C,J,PK=map(rd,('world.json','history.json','culture.json','han.json','packs.json'))
SEED=int(os.environ.get('SEED','41'));P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y);F=C['F'];LOOK=PX.LOOK;TAIL=PX.TAIL;XS=scr.Scr(C,H,F)
def h01(*a):return int(hashlib.sha256(repr((SEED,)+a).encode()).hexdigest()[:8],16)%1000
def lag(mean,*a):return int(-math.log((h01(*a)+1)/1001)*mean)
def rle(a,q,w=2):
    v=None
    for i in range(0,len(a),w):
        if a[i]<=q:v=a[i+1:i+w]
        else:break
    return v
own=[[(rle(H['own'][c],q) or [0])[0] for q in range(NQ)] for c in range(n)];LG=[[rle(C['L'][c],q)[0] for q in range(NQ)] for c in range(n)]
LOSS=[[[] for _ in range(n)] for _ in range(17)]
for l in H['loss']:
    for i in range(0,len(l['c']),3):
        for t in l['t']:LOSS[t][l['c'][i]].append((l['c'][i+1],l['c'][i+2]))
def used(t,c,y):return y>=H['U'][t][c] and not any(a<=y<b for a,b in LOSS[t][c])
adj=defaultdict(dict)
for e in D['C']:
    if e[0] and e[1]:adj[e[0]-1][e[1]-1]=adj[e[1]-1][e[0]-1]=1.
for r in H['road']:adj[r[0]].setdefault(r[1],.7);adj[r[1]].setdefault(r[0],.7)
def hops(c,k):
    d={c:0};f=deque([c])
    while f:
        x=f.popleft()
        if d[x]==k:continue
        for j in adj[x]:
            if j not in d:d[j]=d[x]+1;f.append(j)
    return d
NEAR=[hops(c,5) for c in range(n)];POP=[P[c]['p'] or 60 for c in range(n)];big=lambda a,b:(POP[a],-a)>(POP[b],-b)
STEM=[p['n'][0] for p in P];TL=[p['n'][1:] for p in P]
LAND=[TAIL.get(t) and t or ('山' if h01('ld',c)<P[c]['h']*700 else '川丘原澤'[h01('le',c)%4]) for c,t in enumerate(TL)]
TAIL.setdefault('山','山')
cap={int(k):v['cap']-1 for k,v in H['pol'].items()};capn={k:v['n'][0][1] for k,v in ((int(k),v) for k,v in H['pol'].items())}
REF=[];RI={}
def ref(d):
    k=json.dumps(d,sort_keys=True,ensure_ascii=False)
    if k not in RI:RI[k]=len(REF);REF.append(d)
    return RI[k]
tot=Counter()
# ---------- 地名：從一張圖開始 ----------
PM=[None]*n;PL_=[[] for _ in range(n)];NAME=[None]*n                     # 狀態、紀錄、現在的叫法
def note(L,e,**x):L.append(dict(e,**x));tot[e['cause']]+=1
for c in range(n):
    PM[c],e=MR.fresh([LOOK[STEM[c]][0]],Y[0],STEM[c]);NAME[c]=STEM[c];note(PL_[c],e,name=NAME[c],q=0)
def places(y,q):
    B=[MR.reach(used(1,c,y),used(3,c,y)) for c in range(n)];sig=[tuple(PM[c]['pics']) for c in range(n)]
    for c in range(n):
        s=PM[c]
        if s['done']:
            # 有了文字以後，名字才補滿；記號本身不再動
            L=PL_[c]
            if NAME[c]!=P[c]['n']:
                k='town' if TL[c] in PX.BUILT else 'record';ok=own[c][q] or used(6,c,y) or used(5,c,y) if k=='town' else True
                w=REC.setdefault(c,None)
                if not ok:REC[c]=None
                elif w is None:REC[c]=y
                elif y-w>=90+lag(DL.v('mrk.RECORD'),'rec',c):
                    NAME[c]=P[c]['n'];note(L,dict(year=y,pics=list(s['pics']),cause=k,ref=dict(realm=own[c][q],unit=XS.unit(c,H['U'][2][c])) if k=='town' else dict(unit=XS.unit(c,H['U'][2][c])),since=w),name=NAME[c],q=q)
            continue
        X=[]
        # 自己沒有文字，但管他的國家有：簿冊上先有了完整的名字，當地畫的記號就不再改
        if own[c][q] and not used(2,c,y) and used(2,cap[own[c][q]],y):
            if NAME[c]!=P[c]['n']:
                w=REC.setdefault(c,y)
                if y-w>=90+lag(DL.v('mrk.RECORD'),'rec',c):NAME[c]=P[c]['n'];note(PL_[c],dict(year=y,pics=list(s['pics']),cause='town',ref=dict(realm=own[c][q]),since=w),name=NAME[c],q=q)
            continue
        if NAME[c]==P[c]['n'] and not used(2,c,y) and PL_[c][-1]['cause']=='town':continue
        if used(2,c,y):X.append(dict(pics=s['pics'],cause='sign',ref=dict(unit=XS.unit(c,H['U'][2][c]),fam=XS.fam(c,H['U'][2][c]))))
        else:
            near=[j for j,d in NEAR[c].items() if 0<d<=B[c]]
            j=next((j for j in near if STEM[j]==STEM[c] and NAME[j]==NAME[c] and big(j,c)),None)
            if j is not None and len(NAME[c])==1:X.append(dict(pics=MR.add(s['pics'],[TAIL[LAND[c]]]),cause='same',ref=dict(**{'with':j},land=LAND[c]),more=lag(DL.v('mrk.CLASH'),'sm',c)))
            j=next((j for j in near if STEM[j]!=STEM[c] and sig[j]==sig[c] and big(j,c)),None)
            if j is not None and len(LOOK[STEM[c]])>1:X.append(dict(pics=MR.add(s['pics'],LOOK[STEM[c]][1]),cause='clash',ref={'with':j},more=lag(DL.v('mrk.CLASH'),'cl',c)))
        PM[c],e=MR.step(s,y,X)
        if e:
            if e['cause']=='same':NAME[c]=STEM[c]+LAND[c]
            note(PL_[c],e,name=NAME[c],q=q)
REC={}
# ---------- 部落 ----------
T=[];MB=[-1]*n;ML=[[] for _ in range(n)];ANC=[-1]*n
def band(k,core,y,q,pics=None,cause='own',rf=None,pa=-1):
    s,e=MR.fresh(pics or [LOOK[k][0]],y,k)
    t=dict(k=k,c=core,y=y,q=q,pa=pa,end=None,st=s,log=[],id=len(T),w={},f=F[core])
    if cause!='own':e=dict(year=y,pics=list(s['pics']),cause=cause,ref=rf,since=y)
    note(t['log'],e,q=q);T.append(t);return t
def put(c,i,q):
    if MB[c]==i:return
    MB[c]=i
    if i>=0:ANC[c]=i
    if ML[c] and ML[c][-1][0]==q:ML[c][-1][1]=i
    else:ML[c].append([q,i])
def late(c,y):return used(6,c,y) or used(9,c,y) or used(2,c,y) and y>1000    # 有了印刷或機器，或有文字又過了一千年：論地方，不論部落
def mem():
    m=defaultdict(list)
    for c in range(n):
        if MB[c]>=0:m[MB[c]].append(c)
    return m
def close(t,y,q,why,rf=None):t['end']=[y,q,why,rf]
def near_same(k,c,d=4,skip=-1):return any(t['end'] is None and t['k']==k and t['id']!=skip and t['c'] in NEAR[c] and NEAR[c][t['c']]<=d for t in T)
def first():
    # 每個後來會建國的地方，先有一個同名的部落；其他部落的名字取自住在中心的那一群人
    force={}
    for k in sorted(cap):
        q=next(q for q in range(NQ) if any(own[c][q]==k for c in range(n)))
        if cap[k] not in force and Y[q]<900 and capn[k][0] in LOOK and own[cap[k]][q-1]==0:force[cap[k]]=capn[k][0]
    core=list(force)
    for c in sorted(range(n),key=lambda c:-(POP[c]**.5)*(300+h01('co',c))):
        if any(NEAR[c].get(j,9)<=1 for j in core):continue
        if any(force.get(j,STEM[j])==STEM[c] and NEAR[c].get(j,9)<=5 for j in core):continue
        core.append(c)
    core=core[:int(n/DL.v('mrk.SIZE'))] if len(core)>n/DL.v('mrk.SIZE') else core
    TT=[band(force.get(c,STEM[c]),c,Y[0],0) for c in core]
    import heapq;best={};h=[(0,h01('b',c),c,i) for i,c in enumerate(core)];heapq.heapify(h)
    while h:
        d,r,c,i=heapq.heappop(h)
        if c in best:continue
        best[c]=i
        for j,w in adj[c].items():
            if j not in best and F[j]==F[core[i]]:heapq.heappush(h,(d+1/w+h01('e',c,j)/900,h01('b2',j),j,i))
    for c in range(n):
        if c not in best:best[c]=band(STEM[c],c,Y[0],0)['id']
        put(c,best[c],0)
    return force
def tribes(y,q,dt):
    m=mem()
    # 國家來了：核心縣歸了國，部落就變成國家或併進去；沒歸的人還在，推新的中心
    for t in T:
        if t['end']:continue
        L=m.get(t['id'],[]);lost=[c for c in L if own[c][q]]
        if not lost:continue
        o=own[t['c']][q]
        for c in lost:put(c,-1,q)
        L=[c for c in L if not own[c][q]]
        if o:
            born=cap[o]==t['c'] and o not in FOUND
            if born:FOUND[o]=t['id']
            if born or not L:close(t,y,q,'found' if born else 'absorb',ref(dict(realm=o)))
        if L and not own[t['c']][q]:continue
        if L:
            c=max(L,key=lambda c:POP[c])
            if t['end']:                                              # 老家建了國，外面的人另立一支，記號加上自己的
                z=band(t['k'] if not near_same(t['k'],c,skip=t['id']) else STEM[c],c,y,q,MR.add(t['st']['pics'][:1],[LOOK[STEM[c]][0],*LOOK[t['k']][1:]])[:2],'split',{'from':t['id']},t['id'])
                for j in L:put(j,z['id'],q)
            else:t['c']=c;t.setdefault('mv',[]).append([q,c])
        elif not t['end']:close(t,y,q,'absorb',ref(dict(realm=own[t['c']][q] or o)))
    for t in T:
        if t['end'] is None and late(t['c'],y):
            for c in m.get(t['id'],[]):put(c,-1,q)
            close(t,y,q,'settle')
    # 國家退了：回到還在的老部落，不然跟鄰居，再不然自己立
    for c in range(n):
        if own[c][q] or MB[c]>=0 or late(c,y):continue
        a=ANC[c];i=a if a>=0 and T[a]['end'] is None else next((MB[j] for j in sorted(adj[c],key=lambda j:-POP[j]) if MB[j]>=0 and LG[j][q]==LG[c][q]),-1)
        if i<0:i=band(STEM[c],c,y,q,pa=a)['id']
        put(c,i,q)
    m=mem();live=[t for t in T if t['end'] is None]
    for t in live:
        if not m.get(t['id']):close(t,y,q,'gone')
    live=[t for t in live if t['end'] is None]
    # 分家
    for t in live[:]:
        L=m[t['id']];W=t['w'];odd=[c for c in L if LG[c][q]!=LG[t['c']][q]]
        go=None
        if odd:
            W.setdefault('odd',y)
            if y-W['odd']>=90+lag(DL.v('mrk.ODD'),'odd',t['id'],len(L)):go=odd
        else:W.pop('odd',None)
        if not go and len(L)>=MR.P['BAND']:
            W.setdefault('fat',y)
            if y-W['fat']>=90+lag(DL.v('mrk.FAT'),'fat',t['id'],len(L)):
                far=max(L,key=lambda c:(NEAR[t['c']].get(c,9),POP[c]));go=[c for c in L if c!=t['c'] and NEAR[far].get(c,9)<NEAR[t['c']].get(c,9)]
        else:
            if len(L)<MR.P['BAND']:W.pop('fat',None)
        if go and len(go)<len(L):
            c=max(go,key=lambda c:POP[c]);comp={c};st=[c]
            while st:
                x=st.pop()
                for j in adj[x]:
                    if j in go and j not in comp:comp.add(j);st.append(j)
            k=next((STEM[x] for x in sorted(comp,key=lambda x:-POP[x]) if not near_same(STEM[x],x)),STEM[c]);c=next(x for x in sorted(comp,key=lambda x:-POP[x]) if STEM[x]==k)
            z=band(k,c,y,q,MR.add(t['st']['pics'][:1],[*LOOK[k]])[:2],'split',{'from':t['id']},t['id'])
            for j in comp:put(j,z['id'],q)
            t['w']={};m=mem();live.append(z)
    # 合併
    pair=Counter()
    for c in range(n):
        for j in adj[c]:
            if c<j and MB[c]>=0 and MB[j]>=0 and MB[c]!=MB[j]:pair[tuple(sorted((MB[c],MB[j])))]+=1
    seen=set()
    for (a,b),k in sorted(pair.items()):
        A,B=T[a],T[b]
        if A['end'] or B['end'] or a in seen or b in seen or LG[A['c']][q]!=LG[B['c']][q] or k<2 or len(m[a])+len(m[b])>MR.P['BAND']-1:JOIN.pop((a,b),None);continue
        JOIN.setdefault((a,b),y);br=used(1,A['c'],y)
        if y-JOIN[a,b]<90+lag(DL.v('mrk.JOINB') if br else DL.v('mrk.JOIN'),'jn',a,b):continue
        pa_,pb=sum(POP[c] for c in m[a]),sum(POP[c] for c in m[b])
        if pa_<pb:A,B,pa_,pb=B,A,pb,pa_
        share=1000*pb//pa_;pic=MR.merge(A['st']['pics'],B['st']['pics'],share);seen|={a,b}
        if pic!=A['st']['pics']:
            A['st'],e=MR.step(A['st'],y,[dict(pics=pic,cause='ally',ref={'with':B['id']})])
            if e:note(A['log'],e,q=q)
        else:tot['ally0']+=1
        for c in m[B['id']]:put(c,A['id'],q)
        close(B,y,q,'ally',ref(dict(tribe=A['id'])))
    # 撞圖
    live=[t for t in T if t['end'] is None];at={t['c']:t for t in live}
    for t in live:
        if t['st']['done']:continue
        c=t['c'];R=MR.reach(used(1,c,y),used(3,c,y))+1
        if used(2,c,y):X=[dict(pics=t['st']['pics'],cause='sign',ref=dict(unit=XS.unit(c,H['U'][2][c]),fam=XS.fam(c,H['U'][2][c])))]
        else:
            j=next((at[j] for j,d in NEAR[c].items() if 0<d<=min(5,R) and j in at and at[j]['st']['pics']==t['st']['pics'] and big(j,c)),None)
            X=[dict(pics=MR.add(t['st']['pics'],LOOK[t['k']][1:] or [LOOK[STEM[c]][0]]),cause='clash',ref={'with':j['id']},more=lag(300,'tc',t['id']))] if j else []
        t['st'],e=MR.step(t['st'],y,X)
        if e:note(t['log'],e,q=q)
JOIN={};FOUND={}
def run():
    force=first()
    for q in range(NQ):
        y1=Y[q];y0=Y[q-1] if q else y1;k=max(1,math.ceil((y1-y0)/30))
        for i in range(1,k+1):
            y=y0+(y1-y0)*i//k;tribes(y,q,0);places(y,q)
    return force
# ---------- 字母從哪裡來 ----------
def poly(prims):
    """圖拆成一條一條的線：平滑的補點，實心的取邊。"""
    o=[]
    for k,w,*v in prims:
        p=[tuple(v[i:i+2]) for i in range(0,len(v)-1,2)]
        if k=='o':a=[(v[0]+v[2]*math.cos(t*math.pi/6),v[1]+v[3]*math.sin(t*math.pi/6)) for t in range(13)]
        elif k=='d':a=[(v[0]+v[2]*.6*math.cos(t*math.pi/3),v[1]+v[2]*.6*math.sin(t*math.pi/3)) for t in range(7)]
        elif k in 'lLp':a=p+(p[:1] if k in 'Lp' else [])
        else:
            cl=k in 'Sf';m=len(p);a=[]
            for i in range(m if cl else m-1):
                A,B,C_,D_=(p[(i+j)%m] if cl else p[min(m-1,max(0,i+j))] for j in(-1,0,1,2))
                for t in range(4):
                    t/=4;a.append(tuple(.5*(2*B[z]+(C_[z]-A[z])*t+(2*A[z]-5*B[z]+4*C_[z]-D_[z])*t*t+(3*B[z]-A[z]-3*C_[z]+D_[z])*t**3) for z in(0,1)))
            a.append(p[0] if cl else p[-1])
        o.append(a)
    return o
def rs(a,k=14):
    a=np.array(a,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(a,axis=0).T))];t=np.linspace(0,d[-1],k);return np.c_[np.interp(t,d,a[:,0]),np.interp(t,d,a[:,1])]
def dense(L):return np.vstack([rs(a,max(3,int(ln(a)/4))) for a in L])
def ln(a):a=np.array(a,float);return float(np.hypot(*np.diff(a,axis=0).T).sum())
def fit(L,M):
    """把圖放進字母的外框，同樣的大小和位置才好比。"""
    a=np.vstack([np.array(x,float) for x in L]);b=np.vstack([np.array(x,float) for x in M]);k=max(np.ptp(b,0).max(),40)/np.ptp(a,0).max();c0=(a.max(0)+a.min(0))/2;c1=(b.max(0)+b.min(0))/2
    return [(np.array(x,float)-c0)*k+c1 for x in L]
TURN=[('',lambda a:a),('轉向左',lambda a:np.c_[a[:,1],100-a[:,0]]),('倒過來',lambda a:100-a),('轉向右',lambda a:np.c_[100-a[:,1],a[:,0]]),('左右相反',lambda a:np.c_[100-a[:,0],a[:,1]])]
def cham(A,B):
    d=np.hypot(A[:,None,0]-B[None,:,0],A[:,None,1]-B[None,:,1]);return (d.min(1).mean()+1.5*d.min(0).mean())
def strokes(sig):return [[(p[i],p[i+1]) for i in range(0,len(p),2)] for p in sig]
def between(L,M):
    """圖到字母中間的兩步：先只剩幾條主線，再往字母的樣子靠。"""
    L=sorted(L,key=lambda a:-round(ln(a),6));K=len(M)
    while len(L)<K:
        a=rs(L[0],24);L=[a[:13],a[12:]]+L[1:];L.sort(key=lambda a:-round(ln(a),6))
    top=L[:max(K,min(len(L),6))];A=[rs(a) for a in top];B=[rs(b) for b in M]
    cost=np.array([[round(float(min(np.hypot(*(a-b).T).mean(),np.hypot(*(a[::-1]-b).T).mean())),6) for b in B] for a in A]);i,j=hung(cost);o=[]
    for t in(.0,.5):
        f=[]
        for x,y_ in zip(i,j):
            a,b=A[x],B[y_];V=[a,a[::-1]]
            if np.hypot(*(a[0]-a[-1]))<6:V=[np.roll(v[:-1],-k,0) for v in V for k in range(len(a)-1)];V=[np.vstack([v,v[:1]]) for v in V]
            a=min(V,key=lambda v:round(float(np.hypot(*(v-b).T).mean()),6))
            f.append(a*(1-t)+b*t)
        if t==0:f+=[A[x] for x in range(len(A)) if x not in i]
        o.append([SR.thin([int(round(v)) for p in a for v in p],3) for a in f])
    return o
PIL_={k:poly(PX.prim(v['t'])) for k,v in PX.PIC.items()}
def spell(rng,first):
    V='aaiiuueo';K='ptkbdgmnslrhwy';s='' if first in 'aiueo' else first
    s+=first if first in 'aiueo' else rng.choice(V)
    for _ in range(rng.choice([1,1,2])):s+=rng.choice(K)+rng.choice(V)
    return s+(rng.choice('nmtkslr') if rng.random()<.4 else '')
def roots(give):
    """每個語系給每樣東西一個叫法。give：哪個字的第一個音已經定了。"""
    W=[{} for _ in range(7)];con=C['con']
    for f in range(1,7):
        seen=set()
        for k in dict.fromkeys([*LOOK,*PX.PIC]):
            if k in con and con.index(k)<12 and (f,k) not in give:W[f][k]=C['proto'][f][con.index(k)];continue
            rng=random.Random(f'{SEED}-{f}-{k}');a=give.get((f,k)) or rng.choice('ptkbdgmnslrhwyaiu')
            while True:
                w=spell(rng,a)
                if w not in seen:break
            seen.add(w);W[f][k]=w
    return W
SRC={}
def letters():
    give={};out={}
    for s in(1,2,3,4):
        L=[c for c in range(n) if XS.fam(c,H['U'][2][c])==s];b=min(L,key=lambda c:H['U'][2][c]);y=H['U'][2][b];f=F[b];q=max(i for i in range(NQ) if Y[i]<=y)
        near=sorted((c for c in L if F[c]==f),key=lambda c:(P[c]['x'][0]-P[b]['x'][0])**2+(P[c]['x'][1]-P[b]['x'][1])**2)
        sg=PK[s-1]['signs'] if isinstance(PK,list) else PK[str(s)]['signs'];ks=[k for k in sg if k!='ŋ']
        # 候選：附近部落的徽記、附近地方的記號、身邊常見的東西
        cand={};liv=[t for t in T if t['f']==f and t['y']<=y and (t['end'] is None or t['end'][0]>=y-600)]
        for t in liv:cand.setdefault(LOOK[t['k']][0],(t['k'],'tribe',t['id']))
        for i,c in enumerate(near):cand.setdefault(LOOK[STEM[c]][0],(STEM[c],'place',c))
        for k in C['con']:cand.setdefault(LOOK[k][0],(k,'thing',-1))
        for k in PX.PIC:
            if k!='點':cand.setdefault(k,(k,'thing',-1))
        PS=list(cand);cost=np.zeros((len(ks),len(PS)));tn={}
        for i,k in enumerate(ks):
            M=strokes(sg[k]);m=dense(M)
            for j,p in enumerate(PS):
                z=[(round(float(cham(dense(fit([g(np.array(a,float)) for a in PIL_[p]],M)),m)),6)+(4 if u else 0),u) for u,(_,g) in enumerate(TURN)];d,u=min(z);x,kind,_=cand[p];fx=x in C['con'] and C['proto'][f][C['con'].index(x)][0]
                w=0 if k=='0' or not fx else (0 if fx==k.strip('+') else 60)
                cost[i,j]=d+w+dict(tribe=0,place=3,thing=6)[kind];tn[i,j]=u
        I,K_=hung(cost);R=[]
        for i,j in zip(I,K_):
            k,p=ks[i],PS[j];x,kind,z=cand[p]
            if (f,x) not in give and k!='0' and not(x in C['con'] and C['proto'][f][C['con'].index(x)][0]==k.strip('+')):give[f,x]=k.strip('+')
            if k=='0':give.setdefault((f,x),'a')
            M=strokes(sg[k]);LL=[a for a in fit([TURN[tn[i,j]][1](np.array(a,float)) for a in PIL_[p]],M)]
            R.append(dict(k=k,x=x,p=p,t=kind,i=z,u=int(tn[i,j]),m=between(LL,M),d=round(float(cost[i,j]),1)))
        if 'ŋ' in sg:R.append(dict(k='ŋ',x='',p='',t='derive',i=-1,u=0,m=[],d=0))
        out[s]=dict(c=b,y=y,f=f,s=R)
    return give,out
def pack_w(W):return W
def save(force):
    give,LT=letters();W=roots(give)
    for s,v in LT.items():
        for r in v['s']:
            if r['x']:r['w']=W[v['f']][r['x']]
    ck=list(MR.CAUSES)
    O=dict(pic={k:[v['n'],PX.prim(v['t'])] for k,v in PX.PIC.items()},look=LOOK,tail=TAIL,cause=[[k,v[0],int(v[1])] for k,v in MR.CAUSES.items()],why=MR.WHY_END,wear=MR.P['WEAR'],turn=[t[0] for t in TURN],
        pm=[[[e['q'],e['year'],e['name'],''.join(e['pics']),ck.index(e['cause']),ref(e['ref']),e['since']] for e in L] for L in PL_],
        tb=[dict(k=t['k'],c=t['c0'],q=t['q'],y=t['y'],pa=t['pa'],end=t['end'],f=t['f'],mv=t.get('mv',[]),log=[[e['q'],e['year'],''.join(e['pics']),ck.index(e['cause']),ref(e['ref']),e['since']] for e in t['log']]) for t in T],
        mb=[[v for x in L for v in x] for L in ML],found={str(k):v for k,v in FOUND.items()},root=W,script=LT,ref=REF,stat=dict(tot))
    s=json.dumps(O,ensure_ascii=False,separators=(',',':'));open(P_+'marks.json','w').write(s);print('marks.json',len(s.encode())//1024,'KB');return O
_b=band
def band(*a,**k):
    t=_b(*a,**k);t['c0']=t['c'];return t
if __name__=='__main__':
    f=run();O=save(f)
    print('改變',dict(tot));bad=[x for L in PL_ for x in MR.audit(L)]+[x for t in T for x in MR.audit(t['log'])];print('稽核',len(bad),bad[:4])
    al=lambda y:[t for t in T if t['y']<=y and (t['end'] is None or t['end'][0]>y)]
    print('部落數',[(y,len(al(y))) for y in(-4000,-3000,-2000,-1000,-500,0,500,1000,1500,2026)],'總共',len(T));print('結局',Counter(t['end'][2] if t['end'] else '還在' for t in T))
    print('建國的',{capn[k]:T[v]['k'] for k,v in FOUND.items()})
    print('第一次兩張圖',Counter(L[1]['cause'] for L in PL_ if len(L)>1));print('名字長度',[(y,Counter(len([e['name'] for e in L if e['year']<=y][-1]) for L in PL_)) for y in(-4000,-2000,-1000,0,1000,2026)])
    print('記號幾張圖',[(y,Counter(len([e['pics'] for e in L if e['year']<=y][-1]) for L in PL_)) for y in(-4000,-3000,-2000,-1400,0)])
    for s,v in O['script'].items():print(s,P[v['c']]['n'],v['y'],Counter(r['t'] for r in v['s']),' '.join(f"{r['k']}←{r['x']}{r['p']}{r.get('w','')}({r['d']})" for r in v['s']))
