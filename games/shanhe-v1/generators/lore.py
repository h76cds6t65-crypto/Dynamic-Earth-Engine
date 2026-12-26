# 示範世界的傳說、信仰、文化史。規則在 lore_rules_candidate.py，事件資料在 facts.py；這裡只把世界的條件餵進去。
# 讀 world、history、culture、han、images 五個 json，寫 lore.json。固定種子，可重現；不改動文字、口語和圖像。
import json,os,sys,re,math,hashlib
from collections import defaultdict,Counter
import numpy as np
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import fast
import lore_rules_candidate as LR, script_rules_candidate as SR, han, facts as FX, faith as FW, scr, dials_candidate as DL
DL.use('lore',LR);DL.use('script',SR)
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));D,H,C,J=map(rd,('world.json','history.json','culture.json','han.json'))
FIRST=bool(os.environ.get('FIRST'))      # 第一趟只算傳說和信仰，給 imagery.py 用；圖像好了再跑第二趟，才算文化
I=None if FIRST else rd('images.json')
SEED=int(os.environ.get('SEED','41'));NOLANG=os.environ.get('NOLANG');P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y);F=C['F'];G=LR.P['GEN'];E=[dict(f) for f in FX.FACT];NE=len(E)
_d=json.load(open(P_+'disaster.json'));_k=[k[0] for k in _d['kind']]
for e in E:                                                                                   # 地動和海嘯：從大災裡挑，那段年代死最多人的一場
    if 'pick' in e:
        k,a,b=e['pick'];i=max((i for i,v in enumerate(_d['ev']) if _k[v['k']]==k and a<=v['y']<b),key=lambda i:(_d['ev'][i]['d'],-i),default=None)
        if i is None:e.update(y=9999,c=0,dis=-1)                                              # 沒有這種災，就沒有這個故事
        else:e.update(y=_d['ev'][i]['y'],c=_d['ev'][i]['c'],dis=i)
    else:e['dis']=next((i for i,v in enumerate(_d['ev']) if v.get('p')==e['k']),-1)
    if e['c']==-2:
        if e['dis']<0:e.update(y=9999,c=0)
        else:e['c']=_d['ev'][e['dis']]['c']
BT=json.load(open(next(p for p in(HERE_+'/base_tech.json',HERE_+'/base_tech.json') if os.path.exists(p))))      # 原本寫好的荒廢和離亂，只用來決定那時候誰逃走
def h01(*a):return int(hashlib.sha256(repr((SEED,)+a).encode()).hexdigest()[:8],16)%1000   # 固定的抽籤，0 到 999
def lag(mean,*a):return int(-math.log((h01(*a)+1)/1001)*mean)                                # 多等幾年：平均 mean 年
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
U={t:[[used(t,c,y) for y in Y] for c in range(n)] for t in (2,3,6,8,9,10,11,13,15)};lit=U[2]
adj=defaultdict(dict)
for c in D['C']:
    if c[0] and c[1]:adj[c[0]-1][c[1]-1]=adj[c[1]-1][c[0]-1]=620
for r in H['road']:adj[r[0]][r[1]]=adj[r[1]][r[0]]=1000
for t in D['T']:
    a,b=t['id'][0]-1,t['id'][-1]-1
    if t['s'] and a!=b:adj[a].setdefault(b,500);adj[b].setdefault(a,500)
NB=[sorted(adj[c].items()) for c in range(n)];cap={int(k):v['cap']-1 for k,v in H['pol'].items()}
def hops(o):
    d=[99]*n;d[o]=0;fr=[o]
    while fr:
        nx=[]
        for c in fr:
            for j,_ in NB[c]:
                if d[j]>d[c]+1:d[j]=d[c]+1;nx.append(j)
        fr=nx
    return d
_e=P_+'econ.json';GR_=json.load(open(_e))['gr'] if os.path.exists(_e) and not os.environ.get('NOECON') else None
def gro(c,q):return 2**((ord(GR_[c][q])-60)/24) if GR_ else 1.                                 # 交通方便的地方長成幾倍，見 econ.py
import dent
DZ,_=dent.load(P_)
def pop(c,q):return int((P[c]['p'] or 60)*C['pi'][F[c]][q]*gro(c,q)*DZ(c,Y[q]))
FQ=[[C['lang'][LG[c][q]]['f'] for q in range(NQ)] for c in range(n)]                         # 現在說的話屬於哪個語系；改過口的地方和祖先不同
XS=scr.Scr(C,H,F);fam=XS.fam                                                                     # 換文字的歷史，見 turn.py
SF=[[fam(c,Y[q]) if lit[c][q] else None for q in range(NQ)] for c in range(n)]
# ---------- 詞：十二個基本詞在這裡、這時候怎麼說。瀾語系查漢語讀音，其他語系照 culture.json 的音變走 ----------
CON=C['con'];KI={k:i for i,k in enumerate(CON)};LEX=[(C['lex'][i],C['lex'][i+1]) for i in range(0,len(C['lex']),2)]
RX=[(re.compile(a),re.sub(r'\$(\d)',r'\\\1',b),0 if a in('l','h') else 1) for a,b in C['rule']]
apm={}
def app(w,r,top=8):
    k=f'{w}{r},{top}';v=apm.get(k)
    if v is None:v=apm[k]=app_(w,r,top)
    return v
def app_(w,r,top):
    a,b,k=RX[r];v=re.sub(r'([aiueo])\1+',r'\1',a.sub(b,w,count=k));return w if len(v)<2 or not re.search('[aiueo]',v) or len(v)>top else v
HC=sorted(set(''.join(J['ch']))|set(''.join(FX.ALIKE_H.values()))|set(CON)|set('川嶺江邑儂太陽娘道霧'));HK=han.build(HC);hv={}
def hst(c,q):
    v=rle(J['s'][c],q);return -1 if v is None else v[0]
def hsay(x,s):
    if (x,s) not in hv:b,t,_=han.say(HK[x],*J['st'][s]);hv[x,s]=(b.split('/')[0],t)
    return hv[x,s]
def hword(c,q,k):
    v=CON[k];a=J['lx'][c]
    for i in range(0,len(a),3):
        if a[i]<=q and a[i+1]==k:v=a[i+2]
    return v
AD=[(re.compile(a),b) for a,b in J['ad']]
adm={}
def adapt(s):
    if s not in adm:adm[s]=adapt_(s)
    return adm[s]
def adapt_(s):
    for a,b in AD:s=a.sub(b,s)
    s=re.sub('[^ptkbdgmnŋslrhwyaiueo]','',s);s=re.sub(r'([aiueo])\1+',r'\1',s);s=re.sub('^([^aiueo])[^aiueowy]+','\\1',s)
    if not re.search('[aiueo]',s):s+='i'
    return (s if len(s)>1 else 'h'+s)[:8]
memo={}
def words(c,q):
    """十二個詞的音。用方字的地方也換成同一套記音，方便互相比。"""
    k=c*NQ+q
    if k in memo:return memo[k]
    s=hst(c,q)
    if s>=0:f=[adapt(''.join(hsay(x,s)[0] for x in hword(c,q,i))) for i in range(12)]
    else:
        f=list(C['proto'][F[c]]) if F[c] else None;a=C['ch'][c];z=0
        for i in range(0,len(a),2):
            if a[i+1]<=q and a[i]<0:z=i
        for i in range(z,len(a),2):
            if a[i+1]>q:break
            x=a[i]
            if x<0:f=list(words(-1-x,a[i+1]))
            elif x>=100:f[LEX[x-100][0]]=LEX[x-100][1]
            else:f=[app(v,x) for v in f]
    memo[k]=f;return f
sg={}
def SN(c,q):
    if c*NQ+q not in sg:sg[c*NQ+q]=[(hword(c,q,i) if hst(c,q)>=0 else CON[i],SR.segs(w)) for i,w in enumerate(words(c,q))]
    return sg[c*NQ+q]
UNIT=C['unit']
def unit(c,q):
    return XS.unit(c,Y[q])
gp={}
def reads(c,q,b):
    """這裡的人讀不讀得懂那本書：同一套字，而且寫下來的話和現在的話沒有差太遠。"""
    if not b or not lit[c][q] or SF[c][q]!=b['f']:return False
    k=f"{b['c']},{b['q']},{b['u']},{c},{q}"
    if k not in gp:gp[k]=SR.gap(b['u'],SN(b['c'],b['q']),SN(c,q))<LR.P['READ']
    return gp[k]
# ---------- 事件 ----------
hz=[i for i in range(n) if any(own[i][q]==16 for q in range(NQ))]
for e in E:
    if e['c']==-16:e['c']=cap[16]
    if e['c']==-1:   # 守關：北境離亂那幾縣外圍，用方字、離亂區最近、人多的一縣
        z={l['c'][i] for l in BT['loss'] if l['n'].startswith('北境') for i in range(0,len(l['c']),3)}
        e['c']=max((c for c in range(n) if F[c]==0 and c not in z and any(j in z for j,_ in NB[c])),key=lambda c:P[c]['p'] or 0)
    e['q']=next((q for q in range(NQ) if Y[q]>=e['y']),NQ-1);e['hop']=hops(e['c'])
    # 考古：發生地進入電力時代以後，某一年挖到
    y=H['U'][11][e['c']]+20+lag(DL.v('lor.DIG'),'dig',e['k']);e['dig']=max(y,e['y']+900)
# ---------- 狀態 ----------
NB_=len(FX.FAITH);NF=NB_+NE;ROOT=range(7);LAMP,OATH,NONE=7,8,9
T=[[None]*NE for _ in range(n)];NM=[[None]*NE for _ in range(n)];AT=[[[] for _ in range(NE)] for _ in range(n)];LOGT=[[[] for _ in range(NE)] for _ in range(n)];SINCE=[[0]*NE for _ in range(n)];FULL=[[[] for _ in range(NE)] for _ in range(n)]
LOOSE=[[None]*NE for _ in range(n)];XT=[[None]*NE for _ in range(n)];NR=[[[] for _ in range(NE)] for _ in range(n)];GONE=[[None]*NE for _ in range(n)]
BOOK=[None]*NE;REF=[];RI={};CI={k:i for i,k in enumerate(LR.CAUSES)};tot=Counter()
def ref(r):
    k=json.dumps(r,ensure_ascii=False,sort_keys=True)
    if k not in RI:RI[k]=len(REF);REF.append(r)
    return RI[k]
S=[[LR.WHOLE if b==F[c] else 0 for b in range(NF)] for c in range(n)]
_w=FW.wave(adj,F,P,h01);FA=[_w.get(c,(9999,-1)) for c in range(n)];assert FIRST or SEED!=41 or [list(x) for x in FA]==I['faith'];FA=FA if FIRST else [tuple(x) for x in I['faith']];OY=780;o0=max((c for c in range(n) if F[c]==4),key=lambda c:P[c]['p'] or 0);OA={o0:(OY,-1)}
MEAN=DL.table('lor.MEAN')
MEAN={k:int(v*DL.v('lor.SLOW')) for k,v in MEAN.items()}
def name0(e,c,q):
    """事情發生時的名字。用方字的地方記兩個字，其他地方記一串音。"""
    a,b=(KI[x] for x in e['name'])
    if hst(c,q)>=0:return ('H',e['name'])
    w=words(c,q);return ('S',w[a]+w[b],len(w[a]))
def carry(m,j,c,q):
    """名字從 j 傳到 c。用方字和不用方字之間，只傳得過聲音。"""
    if m[0]=='H' and hst(c,q)<0:
        x,y=(adapt(hsay(k,hst(j,q))[0]) if hst(j,q)>=0 else k for k in m[1]);return ('S',x+y,len(x))
    return m
def sound(c,q0,q,m):
    """名字留在當地，跟著當地的音變走。兩個詞黏成一個，所以和分開說會越差越遠。"""
    if m[0]=='H':return m
    w,k=m[1],m[2];a=C['ch'][c]
    if hst(c,q)>=0:return m
    for i in range(0,len(a),2):
        if q0<a[i+1]<=q and 0<=a[i]<100:
            v=app(w,a[i],12);k=max(1,min(len(v)-1,k+(len(v)-len(w))//2));w=v
    return ('S',w,k)
def tell(m,c,q):
    if m[0]=='S':return m[1]
    s=hst(c,q);return m[1] if s<0 else m[1]+'（'+' '.join(''.join(hsay(x,s)) for x in m[1])+'）'
def opaque(c,e,q):
    """名字的原意還聽得出來嗎。回傳 (哪個詞, 名字裡的音, 現在的說法)，聽得出來是 None"""
    m=NM[c][e];w=words(c,q);ks=[KI[x] for x in E[e]['name']]
    if m[0]=='H':
        for k in ks:
            v=hword(c,q,k)
            if v!=CON[k]:
                s=hst(c,q);return CON[k],CON[k]+' '+''.join(hsay(CON[k],s)),v+' '+' '.join(''.join(hsay(x,s)) for x in v)
        return None
    now=w[ks[0]]+w[ks[1]]
    if SR.dist(SR.segs(m[1]),SR.segs(now))<=LR.P['WEAR']:return None
    h=(m[1][:m[2]],m[1][m[2]:]);i=max((0,1),key=lambda i:SR.dist(SR.segs(h[i]),SR.segs(w[ks[i]])));return CON[ks[i]],m[1],w[ks[i]]
def heard(c,e,q):
    """名字現在聽起來像哪個別的詞。回傳 (原本的詞, 聽成的詞, 名字的音, 那個詞的音)"""
    m=NM[c][e];o=[];s=hst(c,q)
    if m[0]=='H':
        for x in m[1]:
            for z in FX.ALIKE_H.get(x,''):
                a,b=hsay(x,s),hsay(z,s)
                if a==b:o.append((x,z,''.join(a),''.join(b)))
    else:
        w=words(c,q);h=(m[1][:m[2]],m[1][m[2]:]);sn=SN(c,q);nm=E[e]['name']
        for i,x in enumerate(nm):
            hs=SR.segs(h[i])
            for k in range(12):
                if SR.dist(hs,sn[k][1])<=SR.P['LOAN'] and CON[k] not in nm:o.append((x,CON[k],h[i],w[k]))
    return o[h01('hd',c//1,e)%len(o)] if o else None
dm={};wj_={}
def wj(c,q):
    k=c*NQ+q
    if k not in wj_:wj_[k]=' '.join(words(c,q))
    return wj_[k]
def drift(c,e,q):
    """事情發生那時、那裡的話，和這裡現在的話差多少（千分比）。瀾語系沒有前 1000 年以前的構擬，用每千年 250 補。"""
    f=E[e];a,b=SN(f['c'],f['q']),SN(c,q);k=f"{f['c']},{f['q']},"+wj(c,q)
    if k not in dm:dm[k]=SR.gap('phone',a,b)
    return max(dm[k],(min(Y[q],-1000)-f['y'])//4 if F[f['c']]==0 and f['y']<-1000 else 0)
shift=defaultdict(set)
for c in range(n):
    a=C['ch'][c]
    for i in range(0,len(a),2):
        if a[i]<0:shift[a[i+1]].add(c)
def god(c):                                     # 當地現在最多人信的（不算不拜神和人物祠）
    return max(list(ROOT)+[LAMP,OATH],key=lambda b:S[c][b])
def code(v):
    r=0
    for x in reversed(v):r=r*5+x
    return r
def arrive(c,e,y,q,j):
    v=T[j][e]['v'] if j>=0 else [0]*7;T[c][e]=LR.fresh(v,y);NM[c][e]=(carry(NM[j][e],j,c,q) if j>=0 else name0(E[e],c,q));SINCE[c][e]=y;LOOSE[c][e]=None
    XT[c][e]=list(XT[j][e]) if j>=0 else [None,None,None];AT[c][e].append([q,j,y,len(LOGT[c][e]),code(v)]);FULL[c][e].append((y,list(v),[]))
def imgs(q,memo_={}):
    """每縣每張圖這時候的部件，照 images.json 重播。"""
    def at(c,m,q):
        k=(c,m,q)
        if k in memo_:return memo_[k]
        a=I['at'][c][m]
        if not a or a[0]>q:r=None
        else:
            r=list(I['proto'][m][F[c]] if a[1]<0 else at(a[1],m,a[0]-1));L=I['log'][c][m]
            for i in range(0,len(L),6):
                if L[i]>q:break
                x=I['inv'][L[i+1]][1];r[x>>3]=x&7
        memo_[k]=r;return r
    return [[at(c,m,q) for m in range(len(I['motifs']))] for c in range(n)]
# ---------- 文化：向量化的相似度，和規則裡的 kin(bond()) 逐一相同 ----------
W_=LR.WEIGHT;MP=[len(m['parts']) for m in I['motifs']] if I else []
def pct(s):
    """信仰比例取成整數百分比，零頭歸最多的那一種。頁面用的就是這個數。"""
    o=[x//1000 for x in s];o[o.index(max(o))]+=100-sum(o);return o
class Feat:
    def __init__(s,q):
        s.f=np.array([pct(x) for x in S],dtype=np.int64)*10;s.t=np.array([[x['v'] if x else [9]*7 for x in T[c]] for c in range(n)],dtype=np.int8);s.th=np.array([[x is not None for x in T[c]] for c in range(n)])
        s.l=np.array([LG[c][q] for c in range(n)]);s.fam=np.array(F);im=imgs(q);s.p=[np.array([im[c][m] if im[c][m] else [9]*MP[m] for c in range(n)]) for m in range(len(MP))];s.ph=np.array([[im[c][m] is not None for m in range(len(MP))] for c in range(n)])
        s.s=np.array([-1 if SF[c][q] is None else SF[c][q] for c in range(n)]);s.c={}
    def bond(s,k):
        o,few=fast.alike((s.f,s.t,s.th,s.l,s.fam,s.p,s.ph,s.s),k,LR.P['TALES']);return dict(faith=o[0],tale=o[1],lang=o[2],pic=o[3],script=o[4]),few
    def kin(s,k):
        if k not in s.c:
            o,few=s.bond(k);g={x:W_[x]*(few if x=='tale' else LR.P['TALES'])*(o[x]>=0) for x in o};s.c[k]=(sum(g[x]*o[x] for x in o)//np.maximum(1,sum(g.values())),o)
        return s.c[k][0]
def rowof(c,q):
    im=imgs(q)[c];return dict(faith=[x*10 for x in pct(S[c])],tale=[x['v'] if x else None for x in T[c]],lang=(LG[c][q],FQ[c][q]),pic=im,script=SF[c][q])
CU=[dict(c=max((c for c in range(n) if F[c]==f),key=lambda c:P[c]['p'] or 0),n=['瀾川','朔野','椰海','恆原','沙洲','東嶼','雪原'][f],a=0,b=None,p=-1,f=f) for f in range(7)];CS=[dict(cur=F[c],to=None,since=None) for c in range(n)];CL=[[0,F[c],-1] for c in range(n)];CORE=[[] for _ in CU];near2=[[] for _ in range(n)];twin={};thin={}
CHK=0
def cores(k,q):
    z=sorted((c for c in range(n) if CS[c]['cur']==k),key=lambda c:(-pop(c,q),c));return z[:3]
def culture(y,q,log=True):
    global CHK
    X=Feat(q);live=[k for k,u in enumerate(CU) if u['b'] is None];K={k:cores(k,q) for k in live}
    for k in list(live):
        if not K[k]:CU[k]['b']=q;live.remove(k)
    A={k:sum(X.kin(c) for c in K[k])//len(K[k]) for k in live}
    if CHK<40:   # 抽查：向量化的算法要和規則一字不差
        a,b=h01('a',y)*n//1000,h01('b',y)*n//1000;assert int(X.kin(b)[a])==LR.kin(LR.bond(rowof(a,q),rowof(b,q))),(a,b);CHK+=1
    cnt=Counter(CS[c]['cur'] for c in range(n))
    # 兩個文化的核心已經分不出來，小的併進大的；人太少的也併進最像的
    for k in sorted(live,key=lambda k:sum(pop(c,q) for c in range(n) if CS[c]['cur']==k)):
        o=[j for j in live if j!=k and CU[j]['b'] is None]
        if not o or CU[k]['b'] is not None:continue
        j=max(o,key=lambda j:(sum(int(A[j][c]) for c in K[k])//len(K[k]),-j));v=sum(int(A[j][c]) for c in K[k])//len(K[k])
        small=cnt[k]<LR.P['BAND'];why=v>=LR.P['FUSE'] and y-Y[CU[k]['a']]>=300 or small
        if not why:twin.pop(k,None);continue
        if twin.setdefault(k,(j,y))[0]!=j:twin[k]=(j,y)
        if y-twin[k][1]>=G*LR.P['HOLD']*(1 if small else 2):
            for c in range(n):
                if CS[c]['cur']==k:CS[c]=dict(cur=j,to=None,since=None);CL[c]+=[q,j,6]
            CU[k]['b']=q;CU[k]['m']=j;cnt[j]+=cnt[k];cnt[k]=0
    live=[k for k in live if CU[k]['b'] is None]
    for c in range(n):
        al={k:int(A[k][c]) for k in live};old=CS[c]['cur'];CS[c],moved=LR.settle(CS[c],y,al)
        if moved:
            new=CS[c]['cur'];g={}
            for x in W_:
                p=sum(max(0,int(X.c[k][1][x][c])) for k in K[old])/len(K[old]) if K.get(old) else 0;g[x]=W_[x]*(sum(max(0,int(X.c[k][1][x][c])) for k in K[new])/len(K[new])-p)
            CL[c]+=[q,new,list(W_).index(max(g,key=g.get))]
    # 和誰都不像的地方：夠多、連在一起、彼此又像，才算一個新的文化
    lone={c for c in range(n) if CS[c]['to']=='new' and y-CS[c]['since']>=G*LR.P['HOLD']}
    while lone:
        s=max(lone,key=lambda c:(pop(c,q),-c));v=X.kin(s);g={s};fr=[s]
        while fr:
            c=fr.pop()
            for j,_ in NB[c]:
                if j in lone and j not in g and v[j]>=LR.P['ALIKE']+LR.P['STAY']:g.add(j);fr.append(j)
        lone-=g
        if len(g)<LR.P['BAND']:continue
        par=Counter(CS[c]['cur'] for c in g).most_common(1)[0][0];nm=next((P[c]['n'] for c in sorted(g,key=lambda c:(-pop(c,q),c)) if all(u['n']!=P[c]['n'] for u in CU)),P[s]['n']);CU.append(dict(c=s,n=nm,a=q,b=None,p=par,f=F[s]));CORE.append([]);k=len(CU)-1
        gain={x:W_[x]*(1000-sum(max(0,int(X.c[z][1][x][s])) for z in K[par])/len(K[par])) if K.get(par) else 0 for x in W_}
        for c in g:CS[c]=dict(cur=k,to=None,since=None);CL[c]+=[q,k,list(W_).index(max(gain,key=gain.get))]
    if log:
        live=[k for k,u in enumerate(CU) if u['b'] is None]
        for k in live:
            z=cores(k,q)
            if (CORE[k][-1][1] if CORE[k] else None)!=z:CORE[k].append([q,z])
        for c in range(n):
            me=CS[c]['cur'];o=[(int(X.c[z][0][c]) if z in X.c else 0) for z in ()];al=[(sum(int(X.kin(z)[c]) for z in K[k])//len(K[k]),k) for k in live if k in K and K[k]]
            mine=next((v for v,k in al if k==me),None);b=max([(v,k) for v,k in al if k!=me],default=(0,-1));v=b[1] if mine is not None and b[0]>=mine-40 and b[0]>=LR.P['ALIKE']-60 else -1
            if (near2[c][-1] if near2[c] else -1)!=v:near2[c]+=[q,v]
om={}
def open_(k,c,q):   # 有的地方願意聽，有的地方就是不收：同一國或同一種話的人態度一致。世道每三百年換一次，開過的門不會再關上
    w=own[c][q] or -1-LG[c][q];z=(k,w,Y[q]//300)
    if z not in om:om[z]=max(h01('op',k,w,t) for t in range((-300 if k=='L' else 600)//300,max(z[2],(-300 if k=='L' else 600)//300)+1))*6//10-300+DL.v('lor.OPEN')
    return om[z]
def rate(c,q):   # 這個時代、這個地方，讀得到書的講法走樣慢多少
    return 12 if U[11][c][q] else 6 if U[6][c][q] else 3
WORTHY=('flood','fever','gate','lamp','unite','trek')                       # 朝廷看得上的人
SH=[{} for _ in range(n)];SHL=[];SEA={(t['id'][0]-1,t['id'][-1]-1) for t in D['T'] if t['s']};SEA|={(b,a) for a,b in SEA};PORT=defaultdict(dict)   # 港和港之間：遠洋帆船以前只能沿岸短程，之後才走得遠（單位：全圖寬 32768）
for a in range(n):
    for b in range(n):
        if a!=b and P[a].get('s') and P[b].get('s'):
            r=math.dist(P[a]['s'],P[b]['s'])
            if r<760:PORT[a][b]=r
HADN=[set() for _ in range(n)]
# 祠：哪一縣、哪件事、哪一年、從哪裡分來、怎麼來的
PN=[dict(name=P[c]['n'],last=None,since={}) for c in range(n)];PNL=[[] for _ in range(n)];PLL=[[] for _ in range(n)]
DECREE=[];stats=dict(leg={},god={})
def tick(y,q,dt,first):
    # 1. 事情發生、消息傳開
    for e,f in enumerate(E):
        if y<f['y']:continue
        if T[f['c']][e] is None and not AT[f['c']][e]:arrive(f['c'],e,y,q,-1)
        b=BOOK[e];c0=f['c']
        if b is None:   # 第一次寫成書：可能當時就寫，也可能千年以後才寫，寫下來的是那時候的講法
            z=[c for c in range(n) if T[c][e] and lit[c][q] and f['hop'][c]<=6 and LG[c][q]==LG[c0][q]]
            if z and h01('bk',e,y)<(400 if y-f['y']<90 or level_(c0,e)>=2 else 120)*DL.v('lor.WRITE')*dt//30:
                c=min(z,key=lambda c:(f['hop'][c],c));BOOK[e]=dict(y=y,c=c,q=q,f=SF[c][q],u=unit(c,q),v=list(T[c][e]['v']),nm=tell(NM[c][e],c,q))
        new=[]
        for c in range(n):
            if T[c][e] is not None or GONE[c][e] and y-GONE[c][e]<600:continue
            for j,w in NB[c]:
                if T[j][e] is None:continue
                kin_=900 if LG[c][q]==LG[j][q] else 620 if FQ[c][q]==FQ[j][q] else 100
                if own[c][q] and own[c][q]==own[j][q]:kin_=kin_*115//100
                age=y-SINCE[j][e]
                if h01('go',e,min(c,j),max(c,j))<w*kin_//1000*(1100 if U[6][c][q] else 1000 if lit[c][q] else 850)//1000 and age>=(20 if y-f['y']<90 else 60+h01('w',e,c)//5):new.append((c,j));break
        for c,j in new:arrive(c,e,y,q,j)
    # 2. 信仰
    snap=[list(x) for x in S]
    for c in range(n):
        if (FA[c][0]<=y) and S[c][LAMP]==0 and FA[c][1]!=-2 and not snap[c][LAMP]:seed(c,LAMP,600)
        if c in OA and OA[c][0]<=y and S[c][OATH]==0:seed(c,OATH,600)
        if U[11][c][q] and S[c][NONE]==0:seed(c,NONE,4000)
        w=sum(x for _,x in NB[c]) or 1;o=own[c][q];cp=snap[cap[o]] if o else None;pull=[]
        near_=[0]*NF
        for j,x in NB[c]:
            sj=snap[j]
            for b in range(NF):
                if sj[b]:near_[b]+=sj[b]*x
        for b in range(NF):
            s=S[c][b]
            if not s:pull.append(0);continue
            p=300+near_[b]//w//500+(cp[b]//1000 if cp else 0)          # 鄰縣佔多少、朝廷信什麼
            if b<7:p+=(LR.WHOLE-s)*(LR.WHOLE-S[c][OATH])//LR.WHOLE//450                              # 老信仰越少，守著的人越堅持
            elif b==LAMP:p+=DL.v('lor.LAMP')+open_('L',c,q)-s//120
            elif b==OATH:p+=DL.v('lor.OATH')+open_('O',c,q)
            elif b==NONE:p+=(200 if U[9][c][q] else 0)+(DL.v('lor.NONE') if U[11][c][q] else -500)+(150 if U[13][c][q] else 0)-s//45
            else:
                e=b-NB_;t=T[c][e];p+=(580 if t and t['v'][0]==3 else 420 if t and t['v'][0]==4 else 340 if e in SH[c] else -200)-s//60
            pull.append(p)
        S[c]=LR.turn(S[c],pull,dt)
    # 誓約信仰一代一代往外走：沿路、過海，碰到講別種話的地方慢
    if y>=OY and y<1950:
        for c in sorted(OA):
            for j,w in NB[c]:
                if j not in OA and y-OA[c][0]>=30 and S[c][OATH]>2500 and h01('oa',c,j,y)<w*(420 if LG[c][q]==LG[j][q] else 330 if FQ[c][q]==FQ[j][q] else 240)*DL.v('lor.OATHGO')//1000*dt//30:OA[j]=(y,c)
    # 3. 朝廷封神
    saint={}
    if -600<=y<1900:
        for o,c0 in cap.items():
            if own[c0][q]!=o or not lit[c0][q]:continue
            for e in range(NE):
                t=T[c0][e]
                if t and t['v'][0]<3 and LR.level(t['v'])>=2 and E[e]['k'] in WORTHY and y-E[e]['y']>=120 and S[c0][OATH]<50000 and h01('st',o,e,y)<60*dt//30:saint[o,e]=1;DECREE.append((y,o,e))
    # 4. 講法走樣
    snapT=[[x['v'] if x else None for x in T[c]] for c in range(n)]
    for e,f in enumerate(E):
        gone=y-f['y']
        for c in range(n):
            t=T[c][e]
            if t is None or gone<G*LR.P['LIVE']:continue
            v=t['v'];rdb=reads(c,q,BOOK[e]);firm=rdb and U[6][c][q];dr=0 if NOLANG else drift(c,e,q);m=rate(c,q) if rdb else 1;cs=[];hp=f['hop'][c]
            if U[11][c][q] and f['y']>=1700 and not rdb and lit[c][q]:m=12
            ad=lambda p,to,cause,mean,**r:cs.append(dict(part=p,to=to,cause=cause,ref=r,more=int(lag(MEAN[mean],c,e,p,to,cause)*m)))
            mist=lambda p,to,cause,mean,**r:cs.append(dict(part=p,to=to,cause=cause,ref=dict(r,drift=dr),more=int(lag(LR.patience(MEAN[mean],dr),c,e,p,to,cause)*m))) if dr>=LR.P['CLEAR'] else None
            if v[5]==0 and not firm and y<f['dig']:ad(5,1,'dim','dim',gone=gone)
            if v[0]==0:ad(0,1,'dim','who',gone=gone)
            if v[2]<2 and not firm:ad(2,v[2]+1,'grow','grow' if v[2]==0 else 'most',gone=gone)
            if v[6]==0 and not firm:mist(6,1,'blur','alone')
            if not NOLANG:
                safe=NM[c][e][0]=='H' and rdb                       # 記詞的字把原意留住了
                if v[1]==0 and not safe:
                    z=opq(c,e,q)
                    if z:ad(1,1,'worn','worn',a=z[0],x=z[1],y=z[2])
                if v[1]<2 and not safe:
                    z=hrd(c,e,q)
                    if z:ad(1,2,'heard','heard',a=z[0],b=z[1],x=z[2],y=z[3])
            if v[4]==0 and hp>=3 and not firm and y<f['dig']:ad(4,1,'fit','fit',far=hp)
            g=god(c)
            if v[3]==0:mist(3,1,'awe','awe',god=g)
            if v[3]==1 and S[c][OATH]<50000:mist(3,2,'awe','beast',god=g)
            if v[0]==1 and F[c]==F[f['c']]:mist(0,2,'root','root',kin=f['c'])
            if v[0]==1 and F[c]!=F[f['c']]:mist(0,2,'blur','root')
            if v[0]==2 and (v[3] or v[6]) and S[c][OATH]<50000 and not U[11][c][q]:ad(0,3,'pray','pray',since=next((x[0] for x in reversed(LOGT[c][e]) if x[1]>>3==0),y))
            if e in SH[c] and SH[c][e][1]>=0 and v[0]<3:ad(0,v[0]+1,'bring','bring',via=SH[c][e][1])
            if v[5]==1 and v[3] and gone>=600 and not rdb and y<f['dig']:ad(5,2,'time','time',gone=gone)
            if v[6]==1 and v[0]:
                z=[k for k in range(NE) if k!=e and snapT[c][k] and snapT[c][k][0] and LR.level(snapT[c][k])>=2 and y-E[k]['y']>300]
                if z:k=min(z,key=lambda k:(E[k]['kin']!=f['kin'],h01('jn',c//1,e,k)));ad(6,2,'join','join',**{'with':k})
            # 跟著鄰縣的講法：同一種話的人之間最容易互相拉齊
            for p in range(7):
                o=Counter();who={}
                for j,w in NB[c]:
                    if snapT[j][e]:
                        x=w*(100 if LG[c][q]==LG[j][q] else 45 if FQ[c][q]==FQ[j][q] else 15)//100;o[snapT[j][e][p]]+=x;who.setdefault(snapT[j][e][p],[]).append((x,-j))
                if not o or p in(4,5) and y>=f['dig'] and U[11][c][q] and LG[c][q]==LG[f['c']][q]:continue
                to,x=max(o.items(),key=lambda a:(a[1],-a[0]))
                if to!=v[p] and x>o[v[p]]+700 and not(p in LR.STAIR and to<v[p]) and not(p==1 and to==2) and not(firm and 1<=p<=5 and to!=BOOK[e]['v'][p]):ad(p,to,'learn','learn',via=-max(who[to])[1])
            if rdb and U[6][c][q]:
                for p in (1,2,3,4,5):
                    if v[p]!=BOOK[e]['v'][p]:cs.append(dict(part=p,to=BOOK[e]['v'][p],cause='text',ref=dict(book=BOOK[e]['y']),more=lag(MEAN['text'],c,e,p,'text')))
            if first and c in shift[q] and not NOLANG and v[1]!=1 and not rdb:cs.append(dict(part=1,to=1,cause='told',ref=dict(old=LG[c][q-1],new=LG[c][q])))
            if (own[c][q],e) in saint and v[0]<3 and LR.level(v)>=2:cs.append(dict(part=0,to=3 if v[0]==2 else 2,cause='saint',ref=dict(realm=own[c][q],y=y)))
            if v[0]==3 and S[c][LAMP]>LR.P['FAITH']*100:cs.append(dict(part=0,to=4,cause='faith',ref=dict(god=LAMP)))
            if v[0]==3 and S[c][OATH]>50000:cs.append(dict(part=0,to=2,cause='faith',ref=dict(god=OATH)))
            if y>=f['dig'] and U[11][c][q] and LG[c][q]==LG[f['c']][q]:
                for p in (5,4):
                    if v[p]:cs.append(dict(part=p,to=0,cause='dig',ref=dict(event=f['dig'])))
            T[c][e],lg=LR.step(t,f['y'],y,cs)
            for x in lg:
                k=x['cause'];tot['big' if LR.CAUSES[k][1] else 'slow']+=1;tot[k]+=1
                LOGT[c][e].append((q,x['part']<<3|x['to'],CI[k],ref(x['ref']),x['since'],y));FULL[c][e][-1][2].append(x)
                # 講法裡要填的空：名字聽成什麼、和哪件事併在一起、說是誰的旨意
                p,r=x['part'],x['ref'];src=XT[r['via']][e] if k=='learn' and XT[r['via']][e] else [None]*3
                if p==1:XT[c][e][0]=r.get('b') if k=='heard' else None
                if p==6:XT[c][e][1]=r['with'] if k=='join' else src[1]
                if p==3:XT[c][e][2]=r['god'] if k=='awe' else src[2] if src[2] is not None else god(c)
                if x['part']==0 and x['to']==3:
                    if e not in SH[c]:shrine(c,e,y,q,-1,'own')
                    if not S[c][NB_+e]:seed(c,NB_+e,1200)
    # 分祠：神跟著人走。道路和海路先到，鄰村慢；路通了、船能出遠海了才走得遠
    for c in range(n):
        for e in list(SH[c]):
            f=E[e];s=S[c][NB_+e]
            if S[c][OATH]>60000:close(c,e,y);continue
            if s<3000:continue
            for j,w in NB[c]+[(j,-r) for j,r in sorted(PORT[c].items())]:
                if e in SH[j] or S[j][OATH]>50000 or y>=2200:continue
                by='sea' if w<0 or (c,j) in SEA else 'road' if w==1000 else 'near'
                far=w<0 and w<-260 and not(U[8][c][q] and U[8][j][q])
                if far:continue
                go=DL.v('lor.SHNEAR') if by=='near' else (1000 if U[8][c][q] and U[8][j][q] else 200)*(3 if f['kin']=='水' else 1)*DL.v('lor.SHSEA')//1000 if by=='sea' else (1000 if U[6][c][q] or U[10][c][q] else 450 if U[3][c][q] else 150)*DL.v('lor.SHROAD')//1000
                go=go*(1000 if LG[c][q]==LG[j][q] else 520 if FQ[c][q]==FQ[j][q] else 200)//1000
                if h01('sh',e,c,j,y)<max(1,go*dt//30):
                    if T[j][e] is None:arrive(j,e,y,q,c)
                    shrine(j,e,y,q,c,by);seed(j,NB_+e,800)
    # 地名
    for c in range(n):
        # 名字裡的故事還有人講，就不會換成別的故事
        old=PN[c]['name'];g=P[c]['n'][-1];cs=[];e0=PNL[c][-1] if PNL[c] else None;e0=REF[e0[4]].get('tale',-1) if e0 else -1;held=e0>=0 and T[c][e0] is not None;slow=4 if U[11][c][q] else 2 if U[6][c][q] else 1
        ad=lambda nm,cause,mean,**r:cs.append(dict(name=nm,cause=cause,ref=r,more=lag(mean*DL.v('lor.NAME'),'pn',c,nm,cause)*slow)) if nm not in HADN[c] else None
        for e,f in enumerate(E):
            t=T[c][e]
            if not t or held:continue
            v=t['v'];nm=f['name']+g;k_=FX.KEY[f['k']]      # 發生地用全名；祠用大家對神的稱呼；朝廷用吉字
            if LR.level(v)>=2 and (c==f['c'] or v[4]==1 and h01('ho',c,e)<60):ad(nm,'home',900,tale=e)
            if e in SH[c] and S[c][NB_+e]>=11000 and h01('ps',c,e)<330:ad(k_+('公' if f['s']=='他' else '娘')+g,'shrine',900,tale=e,since=SH[c][e][0])
            if (own[c][q],e) in saint and (c==f['c'] or e in SH[c] and h01('ct',c,e)<160):ad('嘉安寧定'[int(h01('cn',c,e)*4//1000)%4]+k_+g,'court',0,tale=e,realm=own[c][q])
        if S[c][LAMP]>=42000 and h01('tw',c)<110 and len(old)==2 and e0<0:ad(old[0]+'塔','tower',800,god=LAMP)
        if S[c][OATH]>=60000 and h01('st',c)<160:ad('白石'+g,'tower',500,god=OATH)
        z=hst(c,q)
        if z>=0 and '路' in old[:-1] and not(lit[c][q] and U[6][c][q]):
            for x in '鹿露鷺':
                if hsay('路',z)==hsay(x,z) and h01('rs',c,x)<400:ad(old[:-1].replace('路',x)+old[-1],'respell',500,a='路',b=x);break
        PN[c],lg=LR.rename(PN[c],y,cs,P[c]['v'])
        if lg:
            HADN[c].add(lg['old']);e=lg['ref'].get('tale',-1);PNL[c].append([q,y,lg['new'],list(LR.TOPO).index(lg['cause']),ref({k:v for k,v in lg['ref'].items() if not isinstance(v,str)} if lg['cause']!='respell' else lg['ref']),lg['since']])
            if hst(c,q)<0:PLF[c]=[NM[c][e][1] if e>=0 and NM[c][e] and NM[c][e][0]=='S' else '',q]
            else:PLF.pop(c,None)
    # 5. 忘掉：沒有地方可看、沒有書、沒有人拜、也不是自家祖先，過很多代就沒人講了
    for e,f in enumerate(E):
        for c in range(n):
            t=T[c][e]
            if t is None:continue
            v=t['v'];keep=f['hop'][c]<=3 or v[0]>=3 or v[0]==2 and F[c]==F[f['c']] or reads(c,q,BOOK[e]) or U[6][c][q]
            if keep or e in SH[c]:LOOSE[c][e]=None
            elif LOOSE[c][e] is None:LOOSE[c][e]=y
            elif y-LOOSE[c][e]>=150+lag(DL.v('lor.FORGET'),'fg',c,e):T[c][e]=None;GONE[c][e]=y;AT[c][e].append([q,-2,y,len(LOGT[c][e]),0]);LOOSE[c][e]=None
PLF={}
def shrine(c,e,y,q,via,by):SH[c][e]=(y,via,by);SHL.append([e,c,y,via,('own','road','sea','near').index(by),None])
def close(c,e,y):
    del SH[c][e]
    for x in reversed(SHL):
        if x[0]==e and x[1]==c:x[5]=y;break
def level_(c,e):return LR.level(T[c][e]['v']) if T[c][e] else 0
def seed(c,b,k):
    m=max(range(NF),key=lambda x:S[c][x])
    if S[c][m]>k*2:S[c][m]-=k;S[c][b]+=k
oc=[[None]*NE for _ in range(n)];hc=[[None]*NE for _ in range(n)]
def opq(c,e,q):
    z=oc[c][e];m=NM[c][e]
    if z is None or z[0]!=q or z[1] is not m:z=oc[c][e]=(q,m,opaque(c,e,q))
    return z[2]
def hrd(c,e,q):
    z=hc[c][e];m=NM[c][e]
    if z is None or z[0]!=q or z[1] is not m:z=hc[c][e]=(q,m,heard(c,e,q))
    return z[2]
SNAPT=[];SNAPB=[];SNAPC=[];lastc=None
def run():
    global lastc
    for q in range(NQ):
        y1=Y[q];y0=Y[q-1] if q else y1
        if q:
            for c in range(n):
                for e in range(NE):
                    if T[c][e]:NM[c][e]=sound(c,q-1,q,NM[c][e])
        k=max(1,math.ceil((y1-y0)/30))
        for i in range(1,k+1):
            y=y0+(y1-y0)*i//k;dt=y-(y0+(y1-y0)*(i-1)//k)
            tick(y,q,dt,i==1)
            if not FIRST and (lastc is None or y-lastc>=30 or i==k and y-lastc>=8):culture(y,q,i==k);lastc=y
        for c in range(n):
            for e in range(NE):
                if T[c][e]:
                    l=LR.level(T[c][e]['v'])
                    for a,b in (('leg',2),('god',3)):
                        if l>=b:stats[a].setdefault((c,e),y1-E[e]['y'])
        for c in range(n):
            for e in range(NE):
                if T[c][e]:
                    z=[tell(NM[c][e],c,q)]+XT[c][e]
                    if not NR[c][e] or NR[c][e][-1][1:]!=z:NR[c][e].append([q]+z)
        # 改過名、又不用方字的地方，當地人嘴上怎麼叫：神的名字接上當地的「城」，跟著音變走
        for c,z in PLF.items():
            if z[0]:
                if z[1]<q:z[0]=sound(c,q-1,q,('S',z[0],len(z[0])//2))[1]
                w=words(c,q)[3] if hst(c,q)<0 else '';m=re.findall('[^aiueo]*[aiueo]+',z[0])[:3]+re.findall('[^aiueo]*[aiueo]+[^aiueo]*$',w)[:1];x=''.join(m)
                if not PLL[c] or PLL[c][-1][1]!=x:PLL[c].append([q,x])
        SNAPT.append([[tuple(x['v']) if x else None for x in T[c]] for c in range(n)]);SNAPB.append([pct(S[c]) for c in range(n)]);SNAPC.append([s['cur'] for s in CS])
        if os.environ.get('VERB'):print(y1,'cult',len(set(SNAPC[-1])),flush=True)
def save():
    N=[];NI={}
    def nm(s):
        if s not in NI:NI[s]=len(N);N.append(s)
        return NI[s]
    keys=('k','n','y','q','c','name','gloss','s','role','geo','at','ev','cause','deed','size','dig','dis')
    O=dict(fact=[dict({k:f[k] for k in keys},book=BOOK[e],key=FX.KEY[f['k']]) for e,f in enumerate(E)],faith=[list(x) for x in FX.FAITH],cause=[[k,v[0],int(v[1])] for k,v in LR.CAUSES.items()],part=LR.PARTS,opts=LR.OPTS,level=LR.LEVEL,P=LR.P,W=LR.WEIGHT,heard=FX.HEARD,alike=FX.ALIKE_H,ref=REF,
        at=[[[z for x in AT[c][e] for z in x] for e in range(NE)] for c in range(n)],
        log=[[[z for x in LOGT[c][e] for z in x] for e in range(NE)] for c in range(n)],nr=[[[z for x in NR[c][e] for z in (x[0],nm(x[1]),nm(x[2] or ''),-1 if x[3] is None else x[3],-1 if x[4] is None else x[4])] for e in range(NE)] for c in range(n)],names=N,
        b=[{b:''.join(chr(35+SNAPB[q][c][b]) for q in range(NQ)) for b in range(NF) if any(SNAPB[q][c][b] for q in range(NQ))} for c in range(n)],
        pn=PNL,pl=PLL,sh=SHL,topo=[[k,v[0],int(v[1])] for k,v in LR.TOPO.items()],
        cu=[dict(c=u['c'],n=u['n'],a=u['a'],b=u['b'],p=u['p'],f=u['f'],**({'m':u['m']} if 'm' in u else {})) for u in CU],cl=CL,core=CORE,near=near2,
        fa=[FA[c][:2] for c in range(n)],oa=[list(OA.get(c,(9999,-1))) for c in range(n)],dec=[list(x) for x in DECREE],stat=dict(slow=tot['slow'],big=tot['big'],by={k:tot[k] for k in LR.CAUSES if tot[k]}))
    s=json.dumps(O,ensure_ascii=False,separators=(',',':'));open(P_+'lore.json','w').write(s);print('lore.json',len(s.encode())//1024,'KB','名字',len(N),'憑據',len(REF))
if __name__=='__main__':
    run();save()
