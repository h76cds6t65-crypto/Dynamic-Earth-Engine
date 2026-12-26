# 示範世界的口語與文字史。口語：音變從一地發生，沿相鄰、道路、海路傳開，傳多遠看接觸；分不分家是結果，不是設定。
# 文字：跟著技術、官府命令和借用走，和口語分開記。固定種子，可重現。
# 瀾語系（用方字的地方）：上古音、中古音、現代方言都用學者的構擬和實際記音，音變是漢語史上真的發生過的；從哪裡開始、傳到哪裡是模擬。
# 其他六個語系全是自創。
import json,random,re,sys,os,hashlib
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import han,scr
import dials_candidate as DL            # 所有可以改的數字都在那裡
import tongue_rules_candidate as TG   # 征服和移民怎麼讓人改口
import script_rules_candidate as SR   # 文字與口音的共用規則，這裡只負責把世界的條件餵進去
DL.use('tongue',TG);DL.use('script',SR)
from collections import defaultdict,Counter
from rapidfuzz.distance import Levenshtein as Lv
LX=DL.v('cul.LX');MU=DL.v('cul.MU');LOST=DL.v('cul.LOST');SND=DL.v('cul.SND');BORDER=DL.v('cul.BORDER');KIN_=DL.v('cul.KIN');HANX=DL.v('cul.HAN');RCH=[DL.v('cul.RCH.'+str(i)) for i in range(6)]
P_=os.environ.get('PAGE','../page/');D=json.load(open(P_+'world.json'));H=json.load(open(P_+'history.json'));P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y)
TH=DL.v('cul.TH');THH=DL.v('cul.THH');CONTACT=DL.v('cul.CONTACT');R=random.Random(int(os.environ.get('SEED','41')))
RULE=[('p([aou])','h$1'),('k([ie])','s$1'),('t(i)','s$1'),('b([aeiou])','w$1'),('([aeiou])d([aeiou])','$1r$2'),('g([aeiou])','y$1'),('s([aou])','h$1'),('l','r'),('r([aeiou])','l$1'),('([aeiou])p([aeiou])','$1b$2'),('([aeiou])t([aeiou])','$1d$2'),('([aeiou])k([aeiou])','$1g$2'),('h',''),('([aeiou].*[^aeiou])[aeiou]$','$1'),('n$','ŋ'),('m$','n'),('[ptk]$',''),('a([ptkbdg])','o$1'),('e([^aeiou])','i$1'),('o([nmŋ])','u$1'),('a([^aeiou]i)','e$1'),('u([lrs])','i$1'),('w([ie])','b$1'),('y([ou])','s$1'),('^([aiueo])','h$1'),('[bdg]$','k'),('i$','e'),('([aeiou])h','$1'),('m([ie])','n$1'),('u$','o'),('e([^aiueo])','ai$1'),('([ptkmn])o','$1au'),('([ptkmnŋs])$','$1u'),('^s','is'),('^([mn])([aiueo])','$1w$2'),('ŋ([aiueo])','ŋg$1'),('^l','r'),('w','m'),('^r','d'),('y([aeiou])$','i$1'),('i([aou])$','e$1')]
LEX=[];SHF=[]
PY=[(re.compile(a),re.sub(r'\$(\d)',r'\\\1',b)) for a,b in RULE]
memo={}
def app(w,r):
    if r>=100:return w
    k=w+str(r);v=memo.get(k)
    if v is None:
        a,b=PY[r];v=a.sub(b,w,count=0 if RULE[r][0] in('l','h') else 1)
        v=re.sub(r'([aiueo])\1+',r'\1',v)
        if len(v)<2 or not re.search('[aiueo]',v) or len(v)>8:v=w
        memo[k]=v
    return v
CON=['水','山','河','城','雨','人','田','日','火','雲','母','路'];TW=[(3,'鐵'),(6,'紙'),(7,'火藥'),(9,'汽'),(11,'電'),(13,'網')]
def step(W_,r):
    if r>=100:
        k,f=LEX[r-100];W_=W_[:];W_[k]=f;return W_
    return [app(w,r) for w in W_]
def coin(k=2):
    s=''.join(R.choice('ptkbdgmnslrhwy')+R.choice('aaiiuueo') for _ in range(k));return s+(R.choice('nmtkslr') if R.random()<.45 else '')
FAMN=['瀾語系','朔語系','椰語系','恆語系','沙語系','東嶼語系','高原語系'];fam_of={0:0,1:0,2:2,3:1,4:6,5:4,6:5}
own=[]
for c in range(n):
    o=H['own'][c];v=[0]*NQ;j=0;cur=0
    for q in range(NQ):
        while j<len(o) and o[j]<=q:cur=o[j+1];j+=2
        v[q]=cur
    own.append(v)
hz=set(i for i in range(n) if any(own[i][q] in(14,18) for q in range(20,60)))
F0=[3 if i in hz else fam_of[P[i]['y']] for i in range(n)]
PROTO=[[coin(R.choice([2,2,3])) for _ in CON] for _ in FAMN]
adj=defaultdict(dict)
for c in D['C']:
    if c[0] and c[1]:adj[c[0]-1][c[1]-1]=.62;adj[c[1]-1][c[0]-1]=.62
for r in H['road']:adj[r[0]][r[1]]=adj[r[1]][r[0]]=1.
sea=[]
for t in D['T']:
    if t['s']:sea.append((t['id'][0]-1,t['id'][-1]-1))
BT=json.load(open(next(p for p in(HERE_+'/base_tech.json',HERE_+'/base_tech.json') if os.path.exists(p))))      # 原本寫好的荒廢和離亂，只用來決定那時候誰逃走
_LS=[[[] for _ in range(n)] for _ in range(17)]
for _l in H['loss']:
    for _i in range(0,len(_l['c']),3):
        for _t in _l['t']:_LS[_t][_l['c'][_i]].append((_l['c'][_i+1],_l['c'][_i+2]))
def used(t,c,y):
    if y<H['U'][t][c]:return False
    for a,b in _LS[t][c]:
        if a<=y<b:return False
    return True
def reach(c,y):
    return RCH[5] if used(13,c,y) else RCH[4] if used(11,c,y) else RCH[3] if used(10,c,y) or used(9,c,y) else RCH[2] if used(6,c,y) else RCH[1] if used(3,c,y) else RCH[0]
# ---------- 歷代人口：各地區的漲落用 HYDE 3.2，縣和縣之間的比例用示範世界。示範世界的人口以 1082 年為準 ----------
import csv,math
HY={}
for r in csv.DictReader(open(HERE_+'/hyde_pop.csv')):HY.setdefault(r['region'],[]).append((int(r['year']),int(r['population'])))
REG=['China','Rest of Asia','Rest of Asia','India','Middle East','Rest of Asia','Rest of Asia']     # 七個語系各對到哪一區
FUT=[(2016,1.),(2026,1.),(2100,.945),(2200,.818),(3000,.818)]                                        # 2016 年以後沒有資料，是假設
def lin(T,y):
    for (a,p),(b,z) in zip(T,T[1:]):
        if y<=b:return math.exp(math.log(p)+(math.log(z)-math.log(p))*(max(y,a)-a)/(b-a))
    return T[-1][1]
def hyde(r,y):return lin(HY[r],min(y,2016))*lin(FUT,max(y,2016))
PI=[[round(1000*hyde(r,y)/hyde(r,1082)) for y in Y] for r in REG]
POPX=DL.v('cul.POPX')                                                              # 核對用：全部人口乘幾倍
# 交通方便的地方會長大，聯盟裡往來多：都在 econ.json。還沒有就當作沒有
_e=P_+'econ.json';EC=json.load(open(_e)) if os.path.exists(_e) and not os.environ.get('NOECON') else None
def gro(c,q):return 2**((ord(EC['gr'][c][q])-60)/24) if EC else 1.
import dent
DZ,RUN=dent.load(P_)                                                                                # 大災：少掉的人、逃到隔壁的人
def pop(c,q):return int((P[c]['p'] or 60)*PI[F0[c]][q]*gro(c,q)*DZ(c,Y[q])*POPX)                                                    # 千人 × 千分比 = 人
CR=[];cw=[1]*n;PC_=[1000]*n                                                                          # 互相往來、講同一種話的人數；變化速度
def crowds(q):
    y=Y[q];lg=lambda c:cur[c] if q else -1-F0[c];o=[]
    for c in range(n):
        seen={c:1.};fr=[c]
        for _ in range(4):
            nx=[]
            for a in fr:
                for j,e in adj[a].items():
                    w=seen[a]*e*reach(a,y)*.5
                    if lg(j)==lg(c) and w>.02 and w>seen.get(j,0):
                        if j not in seen:nx.append(j)
                        seen[j]=w
            fr=nx
        o.append(SR.crowd([(pop(j,q),int(w*1000)) for j,w in sorted(seen.items())]))
    return o
ORG=[]                                                                                               # 每個新說法從哪一縣、哪一版冒出來（核對用）
BR={}                                                                                                # 跟鄰居借來補的詞：詞的編號 → 哪一縣
HC=sorted(set(''.join(json.load(open(han.HERE+'/need.json')).values())+'川嶺江邑儂太陽娘道'));HK=han.build(HC);H0=('H',0,-1)+tuple(CON)
isH=lambda w:w[0]=='H'
W=[list(H0) if F0[c]==0 else PROTO[F0[c]][:] for c in range(n)];CH=[[] for _ in range(n)]
sim_={}
def hsim(a,b):
    d=bin((a[1]^b[1])&han.A_).count('1')*.5+bin((a[1]^b[1])>>han.NA).count('1')+(5.5 if a[2]!=b[2] else 0)+sum(x!=y for x,y in zip(a[3:],b[3:]))
    return max(0.,1-d/16)
def sim(a,b):
    if a==b:return 1.
    if isH(a) or isH(b):return hsim(a,b) if isH(a) and isH(b) else .05
    k=(a,b) if a<b else (b,a);v=sim_.get(k)
    if v is None:v=sim_[k]=sum(1-Lv.normalized_distance(x,y) for x,y in zip(a,b))/len(a)
    return v
SNAP={};SN=[];lang=[];L=[[] for _ in range(n)];B=[[] for _ in range(n)];cur=[-1]*n;died={};LOAN={t:[None]*n for t,_ in TW};snapW=[];written=set();EVT=[];rev=[]
# ---------- 瀾語系的音變：每條規則是一波，一圈一圈傳；邊界一旦擋住就一直擋著，所以會留下同言線 ----------
RH=random.Random(int(os.environ.get('SEED','41'))*7+3);HN=[c for c in range(n) if F0[c]==0];WAVE=[];UE={};DELAY={}
# 方字區有幾塊互不相鄰的地方，靠商路和官差連到最近的一塊
def comps():
    left=set(HN);o=[]
    while left:
        q=[left.pop()];g=set(q)
        while q:
            c=q.pop()
            for j in adj[c]:
                if j in left:left.discard(j);g.add(j);q.append(j)
        o.append(sorted(g))
    return sorted(o,key=len,reverse=True)
LINK=defaultdict(dict);dd=lambda a,b:(P[a]['x'][0]-P[b]['x'][0])**2+(P[a]['x'][1]-P[b]['x'][1])**2
G_=comps()
while len(G_)>1:
    a=G_.pop();rest=[c for g in G_ for c in g];L2=sorted(((dd(i,j),i,j) for i in a for j in rest))[:3]
    for _,i,j in L2:LINK[i][j]=LINK[j][i]=.6
    for g in G_:
        if L2[0][2] in g:g+=a;break
    G_.sort(key=len,reverse=True)
CAP=dict(官=.36,晉=.07,吳=.14,湘=.08,贛=.09,客=.08,粵=.14,閩=.09)
Bset=lambda st:st[1]&~han.A_
def allow(st,w):
    k,i=w['k'],w['i']
    if k=='r':return not st[1]>>i&1 and (i<han.NA or st[2]<0 or han.PROF[st[2]]>>i&1)
    if k=='x':return st[2]<0 and not Bset(st)&~han.PROF[i] and sum(isH(z) and z[2]==i for z in W)<CAP[han.VAR[i][0]]*len(HN)
    return st[3+han.SYN[i][0]]!=han.SYN[i][1]
def put(c,w,q):
    st=W[c];k,i=w['k'],w['i']
    if k=='r':st[1]|=1<<i
    elif k=='x':st[2]=i;st[1]|=han.A_
    else:st[3+han.SYN[i][0]]=han.SYN[i][1]
def start(k,i,y,c,dur):w=dict(k=k,i=i,y=y,dur=dur,fr=[c],n=len(WAVE));WAVE.append(w);return w
deg=lambda c:sum(1 for j in adj[c] if F0[j]==0)
def far(cs,used_):return max(cs,key=lambda c:min([((P[c]['x'][0]-P[u]['x'][0])**2+(P[c]['x'][1]-P[u]['x'][1])**2)**.5 for u in used_] or [RH.random()*1e4])+RH.random()*1500)
XO=[];PLAN=[]
for i,x in enumerate(han.RULES):PLAN.append((x[2]+RH.randint(-50,50),'r',i))
for i,v in enumerate(han.VAR):PLAN.append((v[3],'x',i))
for i,x in enumerate(han.SYN):PLAN.append((x[2]+RH.randint(-120,120),'l',i))
PLAN.sort();DX=dict(官=620,晉=300,吳=420,湘=420,贛=420,客=420,粵=420,閩=400)
def hstep(q,y,dt):
    ch=set()
    while PLAN and PLAN[0][0]<=y:
        _,k,i=PLAN.pop(0);cs=[c for c in HN if isH(W[c])]
        if not cs:continue
        if k=='x':
            v=han.VAR[i];z=[c for c in cs if P[c]['y']==(1 if v[4]=='n' else 0) and W[c][2]<0] or [c for c in cs if W[c][2]<0]
            if not z:continue
            c=max(z,key=lambda c:P[c]['p'] or 0) if v[0]=='官' else far(z,XO);XO.append(c);start(k,i,y,c,int(DX[v[0]]*HANX))
        elif k=='r':
            z=[c for c in cs if P[c]['y']==1] if i>=han.NA else cs;start(k,i,y,RH.choice(z or cs),int(430*HANX))
        else:
            f=han.SYN[i][1];z=[c for c in cs if P[c]['y']==(1 if f=='太陽' else 0)] if f in('太陽','江','儂') else cs;start(k,i,y,RH.choice(z or cs),int(240*HANX))
    # 上古到中古的變化幾乎每個地方都發生過，沒被波及的地方晚一點也會自己走上去；留幾處特別保守的
    for i in range(han.NA):
        m=[c for c in range(n) if isH(W[c]) and not W[c][1]>>i&1]
        if y>=han.RULES[i][2]+130 and y<900 and len(m)>.05*len(HN) and RH.random()<.8:start('r',i,y,max(m,key=lambda c:P[c]['p'] or 30),int(260*HANX))
    # 走上某條韻母路的地方，那條路該有的音變遲早會自己發生
    for x in range(len(han.VAR)):
        z=[c for c in range(n) if isH(W[c]) and W[c][2]==x]
        if not z:continue
        for i in range(han.NA,len(han.RULES)):
            if not han.PROF[x]>>i&1:continue
            d=DELAY.setdefault((x,i),RH.randint(20,260))
            if y>=max(han.RULES[i][2],han.VAR[x][3])+d:
                m=[c for c in z if not W[c][1]>>i&1]
                if m and RH.random()<min(.9,dt/60)*max(PC_[c] for c in m)/SR.P['TOP']:start('r',i,y,max(m,key=lambda c:P[c]['p'] or 30),int(260*HANX))
    for _ in range(max(1,min(8,round(dt/24)))):
        for w in WAVE:
            if y-w['y']>w['dur'] or not w['fr']:continue
            nx=[]
            for c in w['fr']:
                if not isH(W[c]):continue
                if allow(W[c],w):put(c,w,q);ch.add(c)
                elif c not in w.setdefault('s',{c}):continue
                w.setdefault('s',set()).add(c)
                for j,e in list(adj[c].items())+list(LINK[c].items())+[(b if c==a_ else a_,.7) for a_,b in sea if c in(a_,b) and used(8,c,y)]:
                    if j in w['s'] or not isH(W[j]) or not allow(W[j],w):continue
                    u=UE.setdefault((w['k'],w['i'],min(c,j),max(c,j)),RH.randrange(1000))
                    sameX=W[c][2]==W[j][2]
                    p=int(SR.spread(int(reach(c,y)*1000),int(e*1000),own[c][q]==own[j][q],sameX or w['k']!='r')*CONTACT)
                    if u<p:
                        # 人少的地方慢一步：這次沒學會，下次再試
                        if RH.randrange(SR.P['TOP'])<PC_[j]:w['s'].add(j);nx.append(j)
                        else:nx.append(c)
                    else:nx.append(c) if RH.random()<.0 else None
            w['fr']=list(dict.fromkeys(nx))
    if y>1500:   # 還沒定型的地方，跟最多的鄰居走
        for c in range(n):
            if isH(W[c]) and W[c][2]<0:
                m=Counter(W[j][2] for j in list(adj[c])+list(LINK[c]) if isH(W[j]) and W[j][2]>=0 and not Bset(W[c])&~han.PROF[W[j][2]])
                if m and RH.random()<.5:put(c,dict(k='x',i=m.most_common(1)[0][0]),q);ch.add(c)
    return ch
ST={};STL=[];HS=[[] for _ in range(n)]
def sid(st):
    k=(st[1],st[2])
    if k not in ST:ST[k]=len(STL);STL.append(k)
    return ST[k]
HLX=[[] for _ in range(n)]
def note(c,q):
    st=W[c];v=sid(st) if isH(st) else -1
    if (HS[c][-1] if HS[c] else -1)!=v:
        if HS[c] and HS[c][-2]==q:HS[c][-1]=v
        else:HS[c]+=[q,v]
    if isH(st):
        for k in range(12):
            if (next((HLX[c][z+2] for z in range(len(HLX[c])-3,-1,-3) if HLX[c][z+1]==k),CON[k]))!=st[3+k]:HLX[c]+=[q,k,st[3+k]]
TWC=dict(TW)
def spoken(ch,st):return ''.join(han.say(HK[x],st[1],st[2])[0] for x in ch if x in HK)
AD=[('tɕʰ|tɕ|dʑ|ʈʂʰ|ʈʂ|ɖʐ|tʂʰ|tʂ|dʐ|tsʰ|ts|dz|tʃʰ|tʃ|dʒ|[ɕʑʂʐʃʒz]','s'),('[fɸvʋ]','w'),('[xɣɦ]','h'),('[ʈɖ]','t'),('ɲ','n'),('ɳ','n'),('[ɡ]','g'),('[jɥ]','y'),('ʔ|ʰ|ː|ʷ|ˤ|[˥˦˧˨˩]|[\u0300-\u036f]|\\*|\\.',''),('[æɑɐʌ]','a'),('[ɛɘəɤɜ]','e'),('[ɪɨɯʅɿ]','i'),('[ɔɒœøɵ]','o'),('[ʊyʏ]','u')]
def adapt(s):
    for a,b in AD:s=re.sub(a,b,s)
    s=re.sub('[^ptkbdgmnŋslrhwyaiueo]','',s);s=re.sub(r'([aiueo])\1+',r'\1',s);s=re.sub('^([^aiueo])[^aiueowy]+','\\1',s)
    if not re.search('[aiueo]',s):s+='i'
    return (s if len(s)>1 else 'h'+s)[:8]
def kind(q,c):
    y=Y[q];return used(2,c,y)
# ---------- 改口：誰搬來、那種話多好用。規則在 tongue_rules_candidate.py ----------
MX=[{} for _ in range(n)];MR_=[{} for _ in range(n)];MV=[[] for _ in range(n)];SRC=[{} for _ in range(n)];SUBS={};RUL=[(0,0)]*n;GID=[0]
CTRL=os.environ.get('STAY','')                                                                      # 對照：war 征服的人不搬來；move 誰都不搬；空的是照常
famc=lambda c:lang[cur[c]]['f'] if cur[c]>=0 else F0[c]
LLc=[(p['x'][0]/32768*360-180,90-p['x'][1]/16384*180) for p in P]
def km(a,b):
    (x,y),(u,v)=LLc[a],LLc[b];y,v=math.radians(y),math.radians(v);z=math.sin((v-y)/2)**2+math.cos(y)*math.cos(v)*math.sin(math.radians(u-x)/2)**2;return 12742*math.asin(min(1,math.sqrt(z)))
def hh(*a):return int(hashlib.sha256(repr((41,)+a).encode()).hexdigest()[:8],16)%1000
def lge(c,y):
    if not EC:return -1
    r=-1;a=EC['lm'][c]
    for i in range(0,len(a),2):
        if a[i]<=y:r=a[i+1]
    return r
def schl(c,y):return 40+100*used(6,c,y)+250*used(9,c,y)+300*used(11,c,y)+200*used(13,c,y)
def come(c,k,v,cause,ref,y):
    """搬來一群說 k 的人，v 是占原有人口的千分比"""
    if v<=0 or k==cur[c] or CTRL=='move' and cause not in('learn','revive') or CTRL=='war' and cause=='war':return
    MX[c]=TG.arrive(MX[c],k,int(v));r=MR_[c].get(k)
    if r is None:GID[0]+=1;r=MR_[c][k]=dict(id=GID[0],first=y,peak=0,by=Counter(),ref={},said=False)
    r['by'][cause]+=int(v);r['ref'].setdefault(cause,ref);SRC[c][k]=ref['via']
def grid(v):return math.floor(v*1024)/1024                                                             # 取到 1/1024，加起來才不會有尾數的差別
def lead(r):
    a=r['by'].most_common();z=[x for x in a if x[0]!='learn'] or a;return z[0][0]                       # 有人搬來過，就算搬來的
def mix_step(q,y1,y0):
    spk=defaultdict(list)
    for c in range(n):spk[cur[c]].append(c)
    # 家鄉那邊的話漂遠了、換了號，這裡的那群人跟著換號
    for c in range(n):
        for k in [k for k in MX[c] if k!=cur[c] and k not in spk]:
            s=SRC[c].get(k);z=cur[s] if s is not None else None;a=z
            while a is not None and a>=0 and a!=k:a=lang[a]['p']
            if a==k and z!=k:
                v=MX[c].pop(k);MX[c][z]=MX[c].get(z,0)+v;r=MR_[c].pop(k,None);SRC[c][z]=s
                if z!=cur[c] and r and z not in MR_[c]:MR_[c][z]=r
    pp=[pop(c,q) for c in range(n)];cp=[H['pol'][str(o)]['cap']-1 if o else -1 for o in (own[c][q] for c in range(n))];RP=defaultdict(Counter);LGE=[lge(c,y1) if not own[c][q] else -1 for c in range(n)];LP=defaultdict(Counter)
    for c in range(n):
        if own[c][q]:RP[own[c][q]][cur[c]]+=pp[c]
        if LGE[c]>=0:LP[LGE[c]][cur[c]]+=pp[c]
        if own[c][q]!=RUL[c][0]:RUL[c]=(own[c][q],y1)
    near=lambda c,k:min((j for j in spk[k] if j!=c),key=lambda j:(km(c,j),j),default=None)
    TRD=[];AR=[]
    for c in range(n):
        w=Counter()
        for j,e in list(adj[c].items())+[(b if c==a_ else a_,.8) for a_,b in sea if c in(a_,b)]:w[cur[j]]+=grid(max(1,pp[j])**.72*e*(1.6 if LGE[c]>=0 and LGE[j]==LGE[c] else 1))
        w[cur[c]]+=grid(max(1,pp[c])**.72);TRD.append(w)
        # 隔壁地少人多，搬過來開墾
        a=None;d0=pp[c]/max(1,P[c]['km'])
        for j in adj[c]:
            if cur[j]==cur[c]:continue
            r=pp[j]/max(1,P[j]['km'])/max(1e-9,d0)
            if r>=DL.v('cul.DENSE') and (own[j][q]==own[c][q] or not own[c][q]):
                v=DL.v('cul.LAND')*math.log2(r)*(1 if own[j][q]==own[c][q] else .7)*(1.5 if used(3,j,y1) else 1)
                if a is None or v>a[0]:a=(v,j)
        AR.append(a)
    ks=max(1,math.ceil((y1-y0)/TG.P['GEN']))
    # 老家毀了，逃到隔壁
    for l in BT['loss'][:2]:
        for i in range(0,len(l['c']),3):
            c,a=l['c'][i],l['c'][i+1]
            if y0<a<=y1:
                for j in adj[c]:
                    if cur[j]!=cur[c]:come(j,cur[c],min(200,DL.v('cul.FLEE')*pp[c]/max(1,pp[j])),'flee',dict(via=c),y1)
    for y,c,j,s,i in RUN:
        if y0<y<=y1 and s>=10 and cur[j]!=cur[c]:come(j,cur[c],min(200,s),'flee',dict(via=c,dis=i),y)
    WANT=[None]*n
    for c in range(n):
        o,since=RUL[c];ck=cur[cp[c]] if o else -1
        g0,g1=gro(c,q-1),gro(c,q);inc=max(0,1-g0/g1)*1000
        ot=sorted(((v,k) for k,v in TRD[c].items() if k!=cur[c]),reverse=True);tt=sum(TRD[c].values())
        war=None
        if o and ck!=cur[c]:
            s=near(c,ck)
            if s is not None:
                Ps=sum(pp[j] for j in spk[ck] if own[j][q]==o);war=(min(250,DL.v('cul.WAR')*math.sqrt(Ps/max(1,pp[c]))*1000/(1000+km(c,s))),s)
        sc=schl(c,y1);rp=RP[o] if o else LP[LGE[c]] if LGE[c]>=0 else None;rt=sum(rp.values()) if rp else 0
        for g in range(1,ks+1):
            y=y0+(y1-y0)*g//ks
            if war and y-since<=DL.v('cul.WARYEARS'):come(c,ck,war[0],'war',dict(realm=o,via=war[1]),y)
            if AR[c]:come(c,cur[AR[c][1]],AR[c][0],'land',dict(via=AR[c][1]),y)
            if inc>1 and ot:come(c,ot[0][1],inc/ks*ot[0][0]/tt,'work',dict(via=near(c,ot[0][1])),y)
            if o and ck!=cur[c] and war and sc>=140:come(c,ck,sc//DL.v('cul.SCHOOL'),'learn',dict(via=cp[c]),y)
            elif LGE[c]>=0 and ot and ot[0][0]>=.25*tt and rp.most_common(1)[0][0]==ot[0][1]:come(c,ot[0][1],DL.v('cul.LEAGUE'),'learn',dict(via=near(c,ot[0][1])),y)
            U_={}
            for k in MX[c]:
                rv='rv' in lang[k];U_[k]=TG.use(y-since if o and k==ck else 120 if rv else 0,int(1000*rp[k]/rt) if rt else int(1000*TRD[c][k]/tt),int(1000*TRD[c][k]/tt),k in written,sc if o and k==ck or rv else 0)
            old=dict(MX[c]);MX[c]=TG.settle(MX[c],cur[c],U_,sc if o or any('rv' in lang[k] for k in MX[c]) else 0,{k for k in MX[c] if lang[k]['f']==famc(c)})
            for k in list(MX[c]):
                if k==cur[c]:continue
                r=MR_[c].get(k)
                if r is None:GID[0]+=1;r=MR_[c][k]=dict(id=GID[0],first=y,peak=0,by=Counter(),ref={},said=True,old=1)
                if k not in spk and MX[c][k]>450:MX[c][cur[c]]=MX[c].get(cur[c],0)+MX[c][k]-450;MX[c][k]=450   # 沒有地方平常在說的話，學得回來，但過不了半
                r['peak']=max(r['peak'],MX[c][k])
                if not r['said'] and MX[c][k]>=TG.P['FOUND']:
                    r['said']=True;z=lead(r);MV[c].append(dict(kind='come',year=y,q=q,lang=r['id'],l=k,o=cur[c],cause=z,ref=r['ref'][z],share=MX[c][k],since=r['first']))
            for k in [k for k in MR_[c] if k not in MX[c]]:
                r=MR_[c].pop(k)
                if r['said'] and not r.get('old'):
                    z=lead(r);MV[c].append(dict(kind='melt',year=y,q=q,lang=r['id'],l=k,o=cur[c],cause=z,ref=r['ref'][z],share=r['peak'],since=r['first']))
                    if r['peak']>=TG.P['MARK'] and not isH(W[c]):LEAVE.append((c,k,r['peak']))
        WANT[c]=TG.chief(MX[c],cur[c])
    # 過半的地方改口：照最近那個本來就說這種話的縣學
    mv=[c for c in range(n) if WANT[c]!=cur[c]];ms=set(mv);W0=[w[:] for w in W];gave=set()      # gave：這一步有人照著學的縣，這一步先不添新詞
    for c in mv:
        k=WANT[c];s=min((j for j in spk[k] if j not in ms),key=lambda j:(km(c,j),j),default=None)
        if s is None:continue
        r=MR_[c].get(k)
        if r is None:continue
        z=lead(r) if r['by'] else 'learn';old,o_=W0[c],cur[c]
        if not r['said']:MV[c].append(dict(kind='come',year=y1,q=q,lang=r['id'],l=k,o=o_,cause=z,ref=r['ref'].get(z,dict(via=s)),share=MX[c][k],since=r['first']));r['said']=True
        GID[0]+=1;me=GID[0];MV[c].append(dict(kind='shift',year=y1,q=q,lang=r['id'],old=me,l=k,o=o_,cause=z,ref=r['ref'].get(z,dict(via=s)),share=MX[c][k],since=r['first']))
        gave.add(s);W[c]=W0[s][:];CH[c]+=[-1-s,q];cur[c]=k;L[c]+=[q,k];MR_[c].pop(k);MR_[c][o_]=dict(id=me,first=y1,peak=MX[c].get(o_,0),by=Counter(),ref={},said=True,old=1);note(c,q)
        # 換了話，幾個老詞留下來
        if not isH(W[c]):
            for i in sorted(range(len(CON)),key=lambda i:hh('sub',c,q,i))[:1+(MX[c].get(o_,0)>=300)]:
                f=adapt(spoken(old[3+i],old)) if isH(old) else old[i]
                if f!=W[c][i]:LEX.append((i,f));v=99+len(LEX);SUBS[len(LEX)-1]=o_;W[c]=step(W[c],v);CH[c]+=[v,q]
    # 融進去的人，留下一兩個詞
    for c,k,pk in LEAVE:
        s=min(spk.get(k,[]),key=lambda j:(km(c,j),j),default=None)
        if s is None or c in ms or c in gave or isH(W[c]):continue
        for i in sorted(range(len(CON)),key=lambda i:hh('sup',c,q,i))[:1+(pk>=250)]:
            f=adapt(spoken(W0[s][3+i],W0[s])) if isH(W0[s]) else W0[s][i]
            if f!=W[c][i]:LEX.append((i,f));v=99+len(LEX);BR[len(LEX)-1]=s;W[c]=step(W[c],v);CH[c]+=[v,q]
    LEAVE.clear()
LEAVE=[]
for q in range(NQ):
    y=Y[q];dt=(y-Y[q-1]) if q else 0
    # 1. 音變：發生、傳開
    cw=crowds(q);CR.append(cw);PC_=[SR.pace(x) for x in cw]
    N=round(dt/SND*MU) if y<1850 else round(dt/30*MU);NL=round(dt/LX*MU) if y<1850 else round(dt/LX/5*MU)
    for z in range(N+NL):
        s=R.randrange(n)
        if isH(W[s]) or R.randrange(SR.P['TOP'])>=PC_[s]:continue      # 人多的地方，新說法冒出來得快；到上限為止
        if z<N:r=R.randrange(len(RULE))
        else:LEX.append((R.randrange(len(CON)),coin()));r=99+len(LEX)
        ORG.append((s,q));seen={s};fr=[(s,1.)];got=[]
        while fr:
            nx=[]
            for c,a in fr:
                got.append(c);nb=list(adj[c].items())+[(b if c==a_ else a_,.8) for a_,b in sea if c in(a_,b) and used(8,c,y)]
                for j,e in nb:
                    if j in seen or isH(W[j]):continue
                    p=reach(c,y)*e*(1 if own[c][q]==own[j][q] else BORDER)*(1 if F0[c]==F0[j] else KIN_)*a*CONTACT
                    if R.random()<p:seen.add(j);nx.append((j,a*(.95 if r<100 else .93)))
            fr=nx
        for c in got:
            v=step(W[c],r)
            if v!=W[c]:W[c]=v;CH[c]+=[r,q]
    # 人少的地方舊詞丟得快，丟了就跟人多的鄰居借
    for z in range(round(dt/LOST) if y<1850 else round(dt/LOST/3)):
        s=R.randrange(n)
        if isH(W[s]) or R.randrange(1610)>=SR.fade(cw[s]):continue
        k=R.randrange(len(CON));o=[j for j in adj[s] if cw[j]>cw[s] and cur[j]!=cur[s]]
        if not o:continue
        j=max(o,key=lambda j:cw[j]);f=adapt(spoken(W[j][3+k],W[j])) if isH(W[j]) else W[j][k]
        if f==W[s][k]:continue
        LEX.append((k,f));r=99+len(LEX);BR[len(LEX)-1]=j
        for c in [s]+[c for c in adj[s] if cur[c]==cur[s] and cw[c]<=cw[s]*2 and not isH(W[c]) and R.random()<.5]:
            v=step(W[c],r)
            if v!=W[c]:W[c]=v;CH[c]+=[r,q]
    if q:
        for c in sorted(hstep(q,y,dt)):note(c,q)
    else:
        for c in range(n):note(c,q)
    # 2. 搬來的人、官府和買賣讓人改口
    if q:mix_step(q,y,Y[q-1])
    # 3. 分群：和已有語言的代表比，夠像就算同一種話，不夠才另立
    T=[tuple(w) for w in W];alive=[i for i,l in enumerate(lang) if l['q1'] is None];rep={i:Counter(T[c] for c in range(n) if cur[c]==i).most_common(1)[0][0] for i in alive if any(cur[c]==i for c in range(n))}
    new=[-1]*n
    for c in sorted(range(n),key=lambda c:-(P[c]['p'] or 60)):
        best,bs=-1,0
        for i,t in rep.items():
            if lang[i]['f']!=famc(c) and cur[c]!=i:continue                 # 換語系只能靠改口，不能因為碰巧長得像
            s=sim(T[c],t)+(.09 if cur[c]==i else 0)
            if s>bs:best,bs=i,s
        if bs>=(THH if isH(W[c]) else TH*(1 if y<1850 else .62)) and best>=0:new[c]=best
        else:
            par=cur[c];lang.append(dict(c=c,f=famc(c),q0=q,q1=None,p=par));rep[len(lang)-1]=T[c];new[c]=len(lang)-1
    # 太小又緊貼別種話的群，併回像的鄰居
    cnt=Counter(new)
    for c in range(n):
        if cnt[new[c]]<5 and (lang[new[c]]['q0']>=q-3 or cnt[new[c]]<3):
            o=[(sim(T[c],T[j]),j) for j in adj[c] if new[j]!=new[c] and cnt[new[j]]> cnt[new[c]] and famc(j)==famc(c)]
            if o:
                j=max(o)[1]
                if sim(T[c],T[j])>.34:new[c]=new[j]
    for c in range(n):
        if new[c]!=cur[c]:
            L[c]+=[q,new[c]]
            if q:                                                        # 說法漂遠了、重新歸類：主要的那份跟著換號
                m=MX[c];v=m.pop(cur[c],0);m[new[c]]=m.get(new[c],0)+v;MR_[c].pop(new[c],None)
            else:MX[c]={new[c]:1000}
        cur[c]=new[c]
        if kind(q,c):written.add(cur[c])
    live=set(cur)|{t for m in MX for t in m}
    for i,l in enumerate(lang):
        if l['q1'] is None and i not in live:
            l['q1']=q;died[i]=q
            if i in written and Y[l['q0']]<1900 and 1900<=y<=2170:rev.append(i)
    # 4. 復振：有字書留下來的話，才有得學回來
    if y in(2016,2063,2100,2167):
        for i in [i for i in dict.fromkeys(rev) if 'rv' not in lang[i]][:2]:
            cs=[c for c in range(n) if i in L[c][1::2]][:9]
            for c in cs:come(c,i,DL.v('cul.REVIVE')+R.randrange(200),'revive',dict(via=c),y)
            lang[i]['q1']=None;lang[i]['rv']=q;EVT.append((y,i,'rev'))
        rev=[]
    for c in range(n):
        o=sorted(((v,k) for k,v in MX[c].items() if k!=cur[c]),reverse=True);v,k=o[0] if o else (0,-1);s=round(v/50)*5
        a=[k if s else -1,s]
        if (B[c][-2:] if B[c] else [-1,0])!=a:B[c]+=[q]+a
    # 5. 外來詞：東西傳到哪，叫法也傳到哪；約四分之一的地方自己造詞
    for t,_ in TW:
        todo=sorted([c for c in range(n) if LOAN[t][c] is None and H['K'][t][c]<=y],key=lambda c:H['K'][t][c])
        for c in todo:
            pr=[j for j in list(adj[c])+[b if c==a_ else a_ for a_,b in sea if c in(a_,b)] if LOAN[t][j] and H['K'][t][j]<=H['K'][t][c]]
            if isH(W[c]):
                # 用方字的地方：鄰縣也用方字就沿用同一個詞，否則照意思自己造
                j=min((j for j in pr if isH(W[j])),key=lambda j:H['K'][t][j],default=None);LOAN[t][c]=('',q,LOAN[t][j][2] if j is not None else cur[c],0 if j is not None else 1)
            elif pr and R.random()>.02:
                j=min(pr,key=lambda j:H['K'][t][j]);w0,q0,src,_=LOAN[t][j];w=w0
                if isH(W[j]) or not w:w=adapt(spoken(TWC[t],W[j] if isH(W[j]) else H0))
                else:
                    for k in range(0,len(CH[j]),2):
                        if CH[j][k]>=0 and CH[j][k+1]>q0:w=app(w,CH[j][k])
                own_=src!=cur[c] and cur[j]!=cur[c] and R.random()<.12
                LOAN[t][c]=(coin(2),q,cur[c],1) if own_ else (w,q,src,0)
            else:LOAN[t][c]=(coin(2),q,cur[c],1)
    SN.append([[(CON[k] if not isH(W[c]) else W[c][3+k],SR.segs(adapt(spoken(W[c][3+k],W[c])) if isH(W[c]) else W[c][k])) for k in range(12)] for c in range(n)])
    if q in(0,20,43,60,80):SNAP[q]=[[spoken(x,W[c]) for x in W[c][3:]] if isH(W[c]) else list(W[c]) for c in range(n)]
    snapW.append(len(set(cur)));SHF.append((sum(1 for c in range(n) for k in range(0,len(CH[c]),2) if CH[c][k]<0),round(sum(1-m.get(cur[c],0)/1000 for c,m in enumerate(MX))/n,2)))
print('languages alive by snapshot',[(Y[q],snapW[q]) for q in range(0,NQ,8)],'total',len(lang),'shifts',SHF[40::6])
# 文字：各地用哪一套、什麼時候換。階段由頁面依當地技術算
SF={0:0,1:0,2:1,3:2,4:4,5:3,6:0}
SC=[4 if i in hz else SF[P[i]['y']] for i in range(n)]
HJ=[i for i in range(n) if P[i]['y']==6]
STD=dict(y=-225,id=16,n='大衍統一字形');std=[c for c in range(n) if own[c][Y.index(-140)]==16]
HW=dict(y=1395,n='扶嶼頒行環字',c=HJ)
# 寫法定在哪一年：各文字記的東西不同，規則相同（rules/，L2、L3、L5、L9）
UNIT=['word','abugida','phone','consonant','abugida','feature'];RF=[[] for _ in range(n)];GAP=[]
XS=scr.Scr(dict(hw=HW,sc=SC,unit=UNIT),H,F0)                                                       # 換文字的歷史在 turn.json；還沒有就照起點
def unit_(c,y):return XS.row(c,y)[:2]
def school(c,y):return 40+100*used(6,c,y)+250*used(9,c,y)+300*used(11,c,y)+200*used(13,c,y)
def refq(c,q):
    y=Y[q];ad=XS.adopts(c,y)+[Y[CH[c][k+1]] for k in range(0,len(CH[c]),2) if CH[c][k]<0 and CH[c][k+1]<=q]
    pr=H['U'][6][c];z=SR.ref_year(y,max(ad),pr if pr<=y else None,RF[c])
    return max([k for k in range(q+1) if Y[k]<=z],default=0)
for q in range(NQ):
    y=Y[q];G=defaultdict(list);row={}
    for c in range(n):
        if not used(2,c,y):continue
        f,u=unit_(c,y);g=SR.gap(u,SN[refq(c,q)][c],SN[q][c]);row[c]=(u,g);G[(own[c][q] or -1-cur[c],f)].append((c,g,used(6,c,y)))
    for v in G.values():
        if all(x[2] for x in v) and sum(x[1] for x in v)//len(v)>=SR.P['REFORM'] and sum(school(x[0],y) for x in v)//len(v)>=SR.P['SCHOOL']:
            for x in v:RF[x[0]].append(y);row[x[0]]=(row[x[0]][0],0)   # 改完就對得上了
    GAP.append(row)
_q=Y.index(1800);_z=[c for c in HN if used(2,c,1800)];CF=[len(_z)]+[sum(SR.gap(u,SN[refq(c,_q)][c],SN[_q][c]) for c in _z)//len(_z) for u in ('word','consonant','phone','syllable')]   # 同一段歷史換一種文字記，差多少
MK_=list(TG.CAUSES);REFM=[];RIM={}
def refm(d):
    k=json.dumps(d,sort_keys=True)
    if k not in RIM:RIM[k]=len(REFM);REFM.append(d)
    return RIM[k]
MVO=[[[e['q'],e['year'],TG.KINDS.index(e['kind']),e['l'],e['o'],MK_.index(e['cause']),refm(e['ref']),e['share'],e['since']] for e in m] for m in MV]
C=dict(cf=CF,mv=MVO,mc=[[k,v[0]] for k,v in TG.CAUSES.items()],mr=REFM,sb=SUBS,TP=TG.P,pi=PI,cr=[''.join(chr(35+round(3*math.log2(max(1,CR[q][c])))) for q in range(NQ)) for c in range(n)],br=BR,rf=RF,unit=UNIT,con=CON,fam=FAMN,proto=[[]]+PROTO[1:],F=F0,rule=RULE,lex=[v for x in LEX for v in x],ch=CH,lang=[dict(c=l['c'],f=l['f'],a=l['q0'],b=l['q1'],p=l['p'],**({'rv':l['rv']} if 'rv' in l else {})) for l in lang],L=L,B=B,tw=[[t,w] for t,w in TW],loan={t:dict(w=[x[0] if x else '' for x in v],q=[x[1] if x else 0 for x in v],s=[x[2] if x else -1 for x in v],o=[x[3] if x else 0 for x in v]) for t,v in LOAN.items()},sc=SC,std=dict(STD,c=std),hw=HW,rev=[[y,i] for y,i,_ in EVT],written=sorted(written))
if __name__=='__main__' and not os.environ.get('DRY'):
    json.dump(C,open(P_+'culture.json','w'),ensure_ascii=False,separators=(',',':'))
    F_={c:[] for c in HC};enc=lambda i:chr(40+i+(1 if i>=52 else 0));MX=[]
    for mask,X in STL:
        row=''
        for c in HC:
            b,t,l=han.say(HK[c],mask,X);f=f'{l}{b}|{t}'
            if f not in F_[c]:F_[c].append(f)
            row+=enc(F_[c].index(f))
        MX.append(row)
    J=dict(ch=''.join(HC),f=[F_[c] for c in HC],m=MX,st=[list(x) for x in STL],s=HS,lx=HLX,oc=[HK[c].o['raw'] if HK[c].o else '' for c in HC],mc=[HK[c].mraw.replace('\u0361','') for c in HC],d=[[x[0] if x else '' for x in HK[c].d] for c in HC],rule=[list(x) for x in han.RULES],var=[[v[0],v[1]] for v in han.VAR],syn=[x[1] for x in han.SYN],ad=[list(x) for x in AD])
    json.dump(J,open(P_+'han.json','w'),ensure_ascii=False,separators=(',',':'));print('han.json',os.path.getsize(P_+'han.json')//1024,'KB',len(STL),'states, max forms',max(map(len,F_.values())))
    print(os.path.getsize(P_+'culture.json')//1024,'KB','std',len(std),'hw',len(HJ),'revived',C['rev'],'avg changes',sum(len(c) for c in CH)/2/n)
def say(c,q):return SNAP[q][c]
def hat(c,q):
    v=-1
    for i in range(0,len(HS[c]),2):
        if HS[c][i]<=q:v=HS[c][i+1]
    return v
if __name__=='__main__':
    for y in (500,1082,1500,1800,1914,2026,2100):
        q=max(k for k in range(NQ) if Y[k]<=y);m=defaultdict(list)
        for u,g in GAP[q].values():m[u].append(g)
        print(Y[q],'平均落差（千分比）',{u:(sum(v)//len(v),len(v)) for u,v in sorted(m.items())})
    print('改過拼寫的縣',{u:(sum(1 for c in range(n) if unit_(c,2026)[1]==u and any(z<=2026 for z in RF[c])),sum(1 for c in range(n) if unit_(c,2026)[1]==u)) for u in set(UNIT)},'次數最多',max(map(len,RF)),Counter(z for r_ in RF for z in r_).most_common(12))
    for q in [27,29,31,33,35]+list(range(38,101,6)):
        l=defaultdict(int);xs=Counter()
        for c in HN:
            v=-1
            for i in range(0,len(L[c]),2):
                if L[c][i]<=q:v=L[c][i+1]
            l[v]+=1;z=hat(c,q);xs['外' if z<0 else (han.VAR[STL[z][1]][0] if STL[z][1]>=0 else '未'+str(bin(STL[z][0]&han.A_).count('1')))]+=1
        print(Y[q],'瀾語系語言',len(l),sorted(l.values(),reverse=True)[:12],dict(xs))
    if os.environ.get('DBG'):
        for w in WAVE:print(w['k'],w['i'],w['y'],len(w.get('s',())),end='; ')
    # 同一段歷史換一種文字記，落差會差多少（反事實：只換 unit，其他條件不動）
    for nm,cs in (('瀾語系',HN),('其他語系',[c for c in range(n) if F0[c]])):
        for y in (1082,1800):
            q=Y.index(y);z=[c for c in cs if used(2,c,y)];print(nm,y,len(z),'縣',{u:sum(SR.gap(u,SN[refq(c,q)][c],SN[q][c]) for c in z)//len(z) for u in ('word','consonant','syllable','phone')})
