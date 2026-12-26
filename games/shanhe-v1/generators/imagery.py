# 示範世界的圖像史。規則在 image_rules_candidate.py，圖案資料在 motifs.py；這裡只把世界的條件餵進去。
# 讀 world.json、history.json、culture.json、han.json，寫 images.json。固定種子，可重現；不改動文字與口語資料。
import json,os,sys,re,random,hashlib
from collections import defaultdict,Counter
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import image_rules_candidate as IR, script_rules_candidate as SR, han, motifs as MO, scr, dials_candidate as DL
DL.use('image',IR);DL.use('script',SR)
P_=os.environ.get('PAGE','../page/');D=json.load(open(P_+'world.json'));H=json.load(open(P_+'history.json'));C=json.load(open(P_+'culture.json'));J=json.load(open(P_+'han.json'))
SEED=int(os.environ.get('SEED','41'));TL=DL.v('img.TOOL');ED=DL.v('img.EDGE');P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y);F=C['F'];G=IR.P['GEN'];M=MO.M;K=len(M);MI={m['k']:i for i,m in enumerate(M)};PI=[{p['k']:i for i,p in enumerate(m['parts'])} for m in M]
def h01(*a):return int(hashlib.sha256(repr((SEED,)+a).encode()).hexdigest()[:8],16)%1000   # 固定的抽籤，0 到 999
def rle(a,q,w=2):
    v=None
    for i in range(0,len(a),w):
        if a[i]<=q:v=a[i+1:i+w]
        else:break
    return v
def tl(a,w=2):return [rle(a,q,w) for q in range(NQ)]
own=[[(v or [0])[0] for v in tl(H['own'][c])] for c in range(n)];FQ=[[C['lang'][v[0]]['f'] for v in tl(C['L'][c])] for c in range(n)]      # 現在說的話屬於哪個語系
LOSS=[[[] for _ in range(n)] for _ in range(17)]
for l in H['loss']:
    for i in range(0,len(l['c']),3):
        for t in l['t']:LOSS[t][l['c'][i]].append((l['c'][i+1],l['c'][i+2],l['n']))
def used(t,c,y):return y>=H['U'][t][c] and not any(a<=y<b for a,b,_ in LOSS[t][c])
adj=defaultdict(dict)
for c in D['C']:
    if c[0] and c[1]:adj[c[0]-1][c[1]-1]=adj[c[1]-1][c[0]-1]=620
for r in H['road']:adj[r[0]][r[1]]=adj[r[1]][r[0]]=1000
for t in D['T']:
    if t['s']:
        a,b=t['id'][0]-1,t['id'][-1]-1
        if a!=b:adj[a].setdefault(b,500);adj[b].setdefault(a,500)
sea={(t['id'][0]-1,t['id'][-1]-1) for t in D['T'] if t['s']};SEA=sea|{(b,a) for a,b in sea}
cap={int(k):v['cap']-1 for k,v in H['pol'].items()}
def pn(o,y):
    r=''
    for a,b in H['pol'][str(o)]['n']:
        if a<=y:r=b
    return r
# 做圖的工具：和書寫的工具同一套編號，但不必識字
def stage(c,y):
    u=lambda t:used(t,c,y);z=H['U'][3][c]
    if u(15) or u(16):return 9
    if u(13):return 8
    if u(9):return 7
    if u(6):return 6
    if y>=H['K'][6][c] and u(3):return 5
    if u(3) and (u(5) and y>=z+400 or y>=z+800):return 4
    if u(3) and y>=z+120:return 3
    if u(1):return 2
    if u(0) and y>=H['U'][0][c]+600:return 1
    return 0
ST=[[stage(c,y) for y in Y] for c in range(n)]
HWS=set(C['hw']['c'])
XS=scr.Scr(C,H,F);fam=XS.fam                                                                     # 換文字的歷史，見 turn.py
SCO=[0,2,1,4,6,5]                                   # 六套文字各從哪個源頭來
lit=[[used(2,c,y) for y in Y] for c in range(n)]
# ---------- 詞：瀾語系查漢語讀音，其他語系用自創詞，照同一份音變走 ----------
EX=['日','鳥','獸','獅','樹','魚','富','貴','吉','王','雨']+list(MO.NOUN);R=random.Random(SEED*13+1)
RX=[(re.compile(a),re.sub(r'\$(\d)',r'\\\1',b),0 if a in('l','h') else 1) for a,b in C['rule']]
apm={}
def app(w,r):
    k=w+str(r);v=apm.get(k)
    if v is None:v=apm[k]=app_(w,r)
    return v
def app_(w,r):
    a,b,k=RX[r];v=re.sub(r'([aiueo])\1+',r'\1',a.sub(b,w,count=k))
    return w if len(v)<2 or not re.search('[aiueo]',v) or len(v)>8 else v
def coin(k):return ''.join(R.choice('ptkbdgmnslrhwy')+R.choice('aaiiuueo') for _ in range(k))+(R.choice('nmtkslr') if R.random()<.45 else '')
PW=[None]+[{x:coin(R.choice([1,2,2])) for x in EX} for _ in range(6)]
def hst(c,q):
    v=rle(J['s'][c],q);return -1 if v is None else v[0]
memo={}
def words(c,q):
    if hst(c,q)>=0:return None
    k=(c,q)
    if k in memo:return memo[k]
    f=PW[F[c]];a=C['ch'][c];s=0
    for i in range(0,len(a),2):
        if a[i+1]<=q and a[i]<0:s=i
    for i in range(s,len(a),2):
        if a[i+1]>q:break
        x=a[i]
        if x<0:f=words(-1-x,a[i+1]) or f
        elif x<100:f={w:app(v,x) for w,v in f.items()} if f else f
    memo[k]=f;return f
HK=han.build(sorted({x for p in MO.PUN for x in p[1:3]}))
hv={}
def hsay(x,s):
    k=(x,s)
    if k not in hv:
        b,t,_=han.say(HK[x],*J['st'][s]);hv[k]=(b.split('/')[0],t)
    return hv[k]
def near(a,b,c,q):
    """這時候在這裡，兩個詞唸起來像不像。回傳兩邊的讀音，不像是 None"""
    s=hst(c,q)
    if s>=0:
        if a not in HK or b not in HK:return None
        x,y=hsay(a,s),hsay(b,s);return (''.join(x),''.join(y)) if x==y else None
    w=words(c,q)
    if not w or a not in w or b not in w:return None
    return (w[a],w[b]) if SR.dist(SR.segs(w[a]),SR.segs(w[b]))<=IR.P['LOAN'] else None
# ---------- 信仰：從恆原一座都城出發，沿路一代一代傳 ----------
import faith as FW
FA=FW.wave(adj,F,P,h01)
# ---------- 誰看過實物 ----------
KN=lambda o,c:o['know'] is None or P[c]['y'] in o['know'] or '恆' in o['know'] and F[c]==3 or '沙' in o['know'] and F[c]==4
def swap(o,c):return o['swap'].get(str(P[c]['y']),o['swap'].get('*'))
SHOW=[]                                            # 活獅進貢：[年, 縣, 事由]
for o,y0 in ((17,640),(1,1130)):
    if o in cap:
        c=cap[o];SHOW.append((y0,c,'恆原送來活獅'))
seenY=[min([a for a,c0,_ in SHOW if c==c0]+[10**6]) for c in range(n)];PHOTO=[H['U'][11][c]+60 for c in range(n)]
EMB={}
for o in cap:EMB[o]=[MI['beast'],MI['bird'],MI['lion'],MI['sun'],MI['tree']][[2,1,3,0,4,0,1,3,2,1][(o*7)%10]%5]
for o in (1,16,17):EMB[o]=MI['beast']               # 瀾南、大衍、大昭用水獸當國徽
WK=[P[c]['v']>=2 for c in range(n)]                  # 有像樣作坊的地方
hop=[99]*n;fr=[c for c in range(n) if WK[c]]
for c in fr:hop[c]=0
while fr:
    nx=[]
    for c in fr:
        for j in adj[c]:
            if hop[j]>hop[c]+1:hop[j]=hop[c]+1;nx.append(j)
    fr=nx
# ---------- 傳說：讀 lore.json。同一個故事傳久了，畫圖的人照著故事改 ----------
LO=json.load(open(P_+'lore.json'));FI={f['k']:i for i,f in enumerate(LO['fact'])}
def told(c,e,q):
    """這裡這時候怎麼講第 e 件事：(七個部件, 名字聽成哪個詞)。沒人講是 None"""
    a=LO['at'][c][e];k=None
    for i in range(0,len(a),5):
        if a[i]<=q:k=a[i:i+5]
    if not k or k[1]==-2:return None
    x=k[4];v=[x//5**i%5 for i in range(7)];L=LO['log'][c][e]
    for i in range(k[3]*6,len(L),6):
        if L[i]>q:break
        v[L[i+1]>>3]=L[i+1]&7
    z=LO['nr'][c][e];b=''
    for i in range(0,len(z),5):
        if z[i]<=q:b=LO['names'][z[i+2]]
    return v,b
# ---------- 開跑 ----------
S=[[IR.fresh(MO.PROTO[m['k']][F[c]],Y[0]) if MO.PROTO[m['k']][F[c]] else None for m in M] for c in range(n)]
SRC=[[[F[c]]*len(m['parts']) for m in M] for c in range(n)]      # 每個部件的源頭
NODE=[[[-1]*len(m['parts']) for m in M] for c in range(n)]       # 每個部件是哪一次改變帶來的
INV=[];LOG=[[[] for _ in M] for _ in range(n)];FIRST=[[list(MO.PROTO[m['k']][F[c]]) if MO.PROTO[m['k']][F[c]] else None for m in M] for c in range(n)]
AT=[[(0,-1) if FIRST[c][m] else None for m in range(K)] for c in range(n)]           # 這張圖何時、從哪裡來
HAD={};CI={k:i for i,k in enumerate(IR.CAUSES)};MIS=set();LOSTM=set();BOOK={};SNAPV=[];SNAPS=[];FULL=[[[] for _ in M] for _ in range(n)];litY=[H['U'][2][c] for c in range(n)];ONCE={};DEC={};tot=Counter()
REF=[];RI_={}
def ref(r):
    k=json.dumps(r,ensure_ascii=False,sort_keys=True)
    if k not in RI_:RI_[k]=len(REF);REF.append(r)
    return RI_[k]
for q in range(NQ):
    y=Y[q];V=[[tuple(s['v']) if s else None for s in S[c]] for c in range(n)];N0=[[tuple(x) for x in NODE[c]] for c in range(n)];S0=[[tuple(x) for x in SRC[c]] for c in range(n)];AGE=[[s['last'] if s else None for s in S[c]] for c in range(n)]
    # 書：某個識字滿三代的都城把圖的樣子寫下來，用同一套字的地方都照這本
    for o,c in sorted(cap.items()):
        if own[c][q]!=o or not lit[c][q] or y<litY[c]+90:continue
        f=fam(c,y)
        for m in range(K):
            if (f,m) in BOOK or not V[c][m] or h01('book',f,m,q)>DL.v('img.BOOK'):continue
            v=list(V[c][m]);ps=M[m]['parts'];my=[]
            for a,b in MO.MYTH[M[m]['k']]:
                i=PI[m][a]
                if v[i]!=b and KN(ps[i]['o'][b],c) and h01('myth',f,m,a,b)<DL.v('img.MYTH'):
                    if a=='leg' and M[m]['k']=='sun' and v[PI[m]['in']]!=1:continue
                    my.append(i);v[i]=b
                    if len(my)==(2 if M[m]['k'] in('sun','bird') else 1):break
            BOOK[f,m]=dict(y=y,q=q,c=c,o=o,f=f,m=m,v=[x if ps[i]['name'] and (x or i in my) else None for i,x in enumerate(v)],my=my)
    # 規定：會印刷滿三代、拿水獸當國徽的國家管爪數
    for o,c in cap.items():
        if EMB[o]==MI['beast'] and o not in DEC and own[c][q]==o and used(6,c,y) and y>=H['U'][6][c]+90 and V[c][2] and V[c][2][PI[2]['leg']]:DEC[o]=q
    ev=[]
    for c in range(n):
        o=own[c][q];oc=cap.get(o);oc=oc if oc is not None and own[oc][q]==o else None;f=fam(c,y);L=lit[c][q];hz=hst(c,q)>=0
        press=used(6,c,y)
        for m in range(K):
            ps=M[m]['parts'];km=M[m]['k'];s=S[c][m]
            if s is None:
                # 本來沒有的圖：信仰帶來，或鄰縣有了三代以上
                a=FA.get(c);via=None;cs='faith'
                if a and a[0]<=y and km=='lion':
                    z=a[1]
                    while z>=0 and not V[z][m]:z=FA[z][1]
                    if z>=0:via=z
                if via is None:
                    z=[j for j in sorted(adj[c]) if V[j][m] and AT[j][m] and Y[AT[j][m][0]]<=y-90]
                    if z and h01('new',c,m,q)<DL.v('img.NEW'):via=z[h01('nw',c,m)%len(z)];cs='learn'
                if via is None:continue
                S[c][m]=IR.fresh(V[via][m],y);S[c][m]['last']=y;SRC[c][m]=list(S0[via][m]);NODE[c][m]=list(N0[via][m]);AT[c][m]=(q,via);FIRST[c][m]=list(V[via][m]);tot['new-'+cs]+=1;continue
            v=s['v'];bk=BOOK.get((f,m)) if L and y>=litY[c]+90 else None;named={i for i,x in enumerate(bk['v']) if x is not None} if bk else set()
            A=[]
            def add(i,to,cause,r,inv=None):A.append(dict(part=i,to=to,cause=cause,ref=r,inv=inv))
            meaning=lambda i:not (km=='sun' and ps[i]['k']=='leg' and v[PI[m]['in']]!=1) and not (km=='beast' and ps[i]['k']=='claw' and not v[PI[m]['leg']])
            sg=ST[c][q]
            # 大事
            for i,p in enumerate(ps):
                x=p['o'][v[i]]
                if x['need']>sg and x['down'] is not None and q and ST[c][q-1]>=x['need']:
                    e=next((nm for t in range(17) for a,b,nm in LOSS[t][c] if a<=y<b),None)
                    if e:add(i,x['down'],'lost',dict(event=e))
            if km=='beast' and o in DEC and oc is not None and v[PI[m]['leg']] and Y[DEC[o]]<=y and not used(11,oc,y):
                w=2 if c==oc else 1
                if v[PI[m]['claw']]!=w:add(PI[m]['claw'],w,'decree',dict(realm=o,y=Y[DEC[o]]),('dec',o,w))
            if q and Y[q-1]<C['std']['y']<=y and c in C['std']['c']:
                k=cap[16]
                for i in sorted(range(len(ps)),key=lambda i:h01('un',m,i)):
                    if V[k][m] and N0[k][m][i]>=0 and V[k][m][i]!=v[i] and i not in (PI[m].get('claw'),) and ps[i]['o'][V[k][m][i]]['need']<=sg:add(i,V[k][m][i],'unify',dict(event='大衍統一字形',y=C['std']['y'],via=k),N0[k][m][i])
            if q and o and own[c][q-1]!=o and own[c][q-1] and oc is not None and oc!=c and EMB[o]==m and V[oc][m]:
                for i in sorted(range(len(ps)),key=lambda i:h01('rl',o,i)):
                    if N0[oc][m][i]>=0 and V[oc][m][i]!=v[i] and ps[i]['k']!='claw' and ps[i]['o'][V[oc][m][i]]['need']<=sg:add(i,V[oc][m][i],'realm',dict(realm=o,via=oc),N0[oc][m][i])
            a=FA.get(c)
            if a and (Y[q-1] if q else -9999)<a[0]<=y and a[1]>=0:
                for kk,pp,to in (('sun','in',3),('beast','hold',1),('fish','with',2),('lion','foot',3),('lion','mane',1),('tree','foot',4)):
                    i=PI[m].get(pp) if km==kk else None
                    if i is not None and v[i]!=to and h01('fa',c,kk,pp)<DL.v('img.FAITH') and i not in named and ps[i]['o'][to]['need']<=sg:add(i,to,'faith',dict(via=a[1]),('fa',m,i,to))
            for i,p in enumerate(ps):
                w=p['o'][v[i]]
                if p['k']=='head' and km=='lion' and v[i] in(1,2):
                    if q and Y[q-1]<seenY[c]<=y:add(i,0,'seen',dict(event='恆原送來活獅'))
                    elif q and Y[q-1]<PHOTO[c]<=y and h01('ph',c)<360:add(i,0,'seen',dict(event='看到照片'),('ph',m,i))
            # 慢的
            for i,p in enumerate(ps):
                x=p['o'][v[i]]
                if not KN(x,c) and swap(x,c) is not None and seenY[c]>y and PHOTO[c]>y and (h01('sw',c,m,i)<DL.v('img.LOCAL')):add(i,swap(x,c),'local',dict(seen=v[i]),('lo',m,i,v[i],swap(x,c),F[c]))
                u=x['up']
                if u is not None and WK[c] and meaning(i) and p['o'][u]['need']<=sg and h01('tool',c,m,i,u)<TL:
                    if p['o'][u]['need'] or h01('t0',c,m,i)<500:add(i,u,'tool',dict(stage=sg))
                if bk and bk['v'][i] is not None and bk['v'][i]!=v[i] and p['o'][bk['v'][i]]['need']<=sg and h01('bk',c,m,i)<(820 if i in bk['my'] else 420) and not ((c,m,i) in MIS and not press):add(i,bk['v'][i],'text',dict(book=bk['y'],at=bk['c'],my=int(i in bk['my'])),('b',f,m,i))
                if x['down'] is not None and p['k'] not in('body','pose','trunk','bough') and (c,m,i) not in LOSTM and i not in named and hop[c]>=2 and not WK[c] and h01('cp',c,m,i,v[i])<DL.v('img.COPY'):add(i,x['down'],'copy',dict(far=hop[c],lit=int(L)))
                if x['down'] is None and v[i] and i not in named and hop[c]>=2 and h01('cp',c,m,i,v[i])<DL.v('img.COPY')+4 and p['k'] in('head','num'):add(i,0,'copy',dict(far=hop[c],lit=int(L)))
            for kk,a_,b_,pp,to,mean in (MO.PUN if hz else MO.PUN2):
                if kk!=km:continue
                i=PI[m][pp]
                if v[i]==to or i in named and bk['v'][i]!=to or ps[i]['o'][to]['need']>sg:continue
                z=near(a_,b_,c,q)
                if z and h01('pun',c,kk,b_)<(DL.v('img.PUN') if WK[c] else DL.v('img.PUN')*3//10):add(i,to,'pun',dict(a=a_,b=b_,x=z[0],y=z[1],mean=mean))
            if f==0 and L and hz and sg>=5 and (WK[c] or c==oc):
                for kk,pp,to,ch in (('sun','in',4,'日'),('tree','top',3,'壽'),('fish','with',3,'餘')):
                    if kk==km and v[PI[m][pp]]!=to and h01('sg',c,kk)<170 and (kk!='fish' or near('魚','餘',c,q)):add(PI[m][pp],to,'sign',dict(ch=ch),('sg',m))
            for i_,(tk,cond,val,kk,pp,to) in enumerate(MO.TALE):
                if kk!=km or v[PI[m][pp]]==to or ps[PI[m][pp]]['o'][to]['need']>sg or not KN(ps[PI[m][pp]]['o'][to],c) or PI[m][pp] in named and h01('tb',c,i_)<700:continue
                z=told(c,FI[tk],q)
                if z and (z[1]==val if cond=='b' else z[0][{'who':0,'cause':3}[cond]]>=val) and h01('tale',c,i_)<DL.v('img.TALE'):add(PI[m][pp],to,'tale',dict(tale=FI[tk],how=cond),('ta',i_,F[c]))
            if bk:
                # 讀錯：表意文字換字體時數字少一筆；表音文字是音變讓兩個部件的名字變像
                if f==0 and hop[c]>=1 and not press:
                    for pp,a_,b_,x1,x2 in (('leg','三足','二足',1,0),) if km in('sun','bird') else ():
                        i=PI[m][pp]
                        if bk['v'][i]==x1 and v[i]==x1 and h01('mr',c,m)<150 and sg>=4:add(i,x2,'misread',dict(a=a_,b=b_,how='sign'))
                elif f and h01('mr',c,m)<420:
                    for a_,ka in MO.NOUN.items():
                        for b_,kb in MO.NOUN.items():
                            if ka==kb or ka not in PI[m] or kb not in PI[m]:continue
                            ia,ib=PI[m][ka],PI[m][kb]
                            if bk['v'][ia] and not v[ib] and (z:=near(a_,b_,c,q)):
                                t=ps[ib]['o'][0]['up'] or 1
                                if ps[ib]['o'][t]['need']<=sg:add(ib,t,'misread',dict(a=a_,b=b_,x=z[0],y=z[1],how='sound'))
            if c==oc and press and y>=H['U'][6][c]+90 and L and (c,m) not in ONCE:
                q0=next((k for k in range(q-1,-1,-1) if Y[k]<=y-1100),None)
                if q0 is not None and SNAPV[q0][c][m]:
                    z=[i for i,x in enumerate(SNAPV[q0][c][m]) if x!=v[i] and x and ps[i]['k']!='claw' and meaning(i)]
                    if z and h01('rv',c,m)<600:i=z[h01('rv2',c,m)%len(z)];add(i,SNAPV[q0][c][m][i],'revive',dict(old=Y[q0]))
            # 跟鄰縣或都城學
            js=[(w*(1000 if own[j][q]==o else 860)//1000*(1000 if FQ[j][q]==FQ[c][q] else 550)//1000*(1000 if fam(j,y)==f and lit[j][q] and L else 800)//1000,j) for j,w in adj[c].items()]
            if oc is not None and oc!=c and oc not in adj[c]:js.append((700*(1000 if FQ[oc][q]==FQ[c][q] else 550)//1000,oc))
            for w,j in sorted(js,reverse=True):
                if not V[j][m]:continue
                for i,p in enumerate(ps):
                    t=V[j][m][i];nd=N0[j][m][i]
                    if t==v[i] or nd<0 or nd==NODE[c][m][i] or p['o'][t]['need']>sg:continue
                    if INV[nd]['q']<= (INV[NODE[c][m][i]]['q'] if NODE[c][m][i]>=0 else -1):continue      # 只學比自己新的
                    if bk and bk['v'][i] is not None:continue      # 書上寫明的部件，不跟著鄰縣改
                    if p['k']=='claw' or not meaning(i) and not (km=='sun' and p['k']=='leg'):continue
                    if INV[nd]['cause'] in('copy','lost','misread','revive') and h01('ln2',nd,c)<760:continue
                    if y-HAD.get((c,m,i,t),-99999)<900:continue                       # 剛丟掉的舊樣子，不會馬上又撿回來
                    if INV[nd]['cause']=='tale' and not told(c,INV[nd]['ref']['tale'],q):continue      # 沒聽過那個故事，不會跟著畫
                    if INV[nd]['cause'] in('pun','sign') and (not hz if INV[nd].get('hz') else FQ[c][q]!=FQ[j][q]):continue      # 話不同，諧音就沒有意思
                    if INV[nd]['cause']=='pun' and hz and not near(INV[nd]['ref']['a'],INV[nd]['ref']['b'],c,q):continue
                    if h01('edge',nd,min(c,j),max(c,j))>=w*ED//1000:continue
                    if not KN(p['o'][t],c) and h01('kn',c,m,i)<500:continue
                    add(i,t,'learn',dict(via=j,inv=nd),nd)
            # 同一部件同一樣子只留第一個理由，慢的理由照次序先到先得
            S[c][m],lg=IR.step(s,y,A,named,press)
            for x in lg:
                HAD[c,m,x['part'],x['old']]=y
                if x['cause']=='copy':LOSTM.add((c,m,x['part']))
                if x['cause']=='misread':MIS.add((c,m,x['part']))
                elif x['cause']=='text':MIS.discard((c,m,x['part']))
                a=next(z for z in A if z['part']==x['part'] and z['to']==x['to'] and z['cause']==x['cause']);inv=a['inv'];r=x['ref'];tot[x['cause']]+=1
                via=r.get('via',-1)
                if x['cause']=='learn' or x['cause'] in('unify','realm') and isinstance(inv,int) and inv>=0:nd=inv
                else:
                    if isinstance(inv,tuple) and inv in ONCE:nd=ONCE[inv]
                    else:
                        nd=len(INV);INV.append(dict(m=m,part=x['part'],to=x['to'],q=q,c=c,cause=x['cause'],ref=r,hz=hz,src=(S0[via][m][x['part']] if x['cause'] in('unify','realm') else (F[bk['c']] if x['cause']=='text' else F[c]))) if x['cause']!='faith' else dict(m=m,part=x['part'],to=x['to'],q=q,c=c,cause='faith',ref=r,hz=hz,src=3))
                        if isinstance(inv,tuple):ONCE[inv]=nd
                if x['cause']=='revive':ONCE[c,m]=nd
                NODE[c][m][x['part']]=nd;SRC[c][m][x['part']]=INV[nd]['src']
                FULL[c][m].append(x)
                LOG[c][m]+=[q,nd,via,max(k for k in range(NQ) if Y[k]<=x['since']),CI[x['cause']],-1 if x['cause']=='learn' else ref({k:v_ for k,v_ in r.items() if k not in('via','inv')})]
    SNAPV.append([[tuple(s['v']) if s else None for s in S[c]] for c in range(n)]);SNAPS.append([[tuple(x) for x in SRC[c]] for c in range(n)])
def CIV(c,q):
    y=Y[q];t=[IR.shares(SNAPS[q][c][m],7) for m in range(K) if SNAPV[q][c][m]];z=[]
    if lit[c][q]:
        z=[SCO[fam(c,y)]]
        if c in HWS and y>=C['hw']['y'] and not used(11,c,y):z.append(SCO[0])      # 環字頒行後，官府還用方字
    return IR.belongs(t,z)
if __name__=='__main__':
    CK=list(IR.CAUSES);J0=dict(far=MO.FAR,motifs=[dict(k=m['k'],n=m['n'],parts=[dict(n=p['n'],b=p['name'],o=[o['n'] for o in p['o']]) for p in m['parts']]) for m in M],proto=[MO.PROTO[m['k']] for m in M],
      cause=[[k,IR.CAUSES[k][0],int(IR.CAUSES[k][1])] for k in CK],inv=[[x['m'],x['part']*8+x['to'],x['q'],x['c'],CK.index(x['cause']),ref({k:v for k,v in x['ref'].items() if k!='inv'}),x['src']] for x in INV],
      ref=REF,at=[[list(AT[c][m]) if AT[c][m] else 0 for m in range(K)] for c in range(n)],log=[[LOG[c][m] for m in range(K)] for c in range(n)],book=[[b['y'],b['c'],f,m,b['v'],b['my']] for (f,m),b in sorted(BOOK.items())],
      stat=[sum(not IR.CAUSES[x['cause']][1] for a in FULL for b in a for x in b),sum(IR.CAUSES[x['cause']][1] for a in FULL for b in a for x in b)],faith=[list(FA.get(c,(9999,-1))) for c in range(n)],emb=EMB,dec={o:Y[q] for o,q in DEC.items()},sco=SCO)
    if not os.environ.get('DRY'):open(P_+'images.json','w').write(json.dumps(J0,ensure_ascii=False,separators=(',',':')))
    bad=0;gap=[]
    for c in range(n):
        for m in range(K):
            if not FIRST[c][m]:continue
            e,v=IR.audit(FIRST[c][m],FULL[c][m]);bad+=len(e)
            if e and bad<9:print(c,M[m]['k'],e[:3])
            if v!=S[c][m]['v']:print('對不上',c,m)
    print('改變',sum(tot.values()),dict(tot),'問題',bad,'源頭改變',len(INV),'書',len(BOOK),[(Y[b['q']],b['f'],M[m]['k'],b['my']) for (f,m),b in BOOK.items()])
    for y in (-3000,-1000,-230,500,1082,1800,2026):
        q=Y.index(y);print(y,[len(set(SNAPV[q][c][m] for c in range(n) if SNAPV[q][c][m])) for m in range(K)],[Counter(SNAPV[q][c][m] for c in range(n) if SNAPV[q][c][m]).most_common(1)[0][1] for m in range(K)])
    print('每縣每圖改幾次',Counter(len(LOG[c][m])//6 for c in range(n) for m in range(K)))
    for y in (-600,500,1082,1800,2026):
        q=Y.index(y);A=[]
        for c in range(n):A.append(CIV(c,q))
        mn=[a.index(max(a)) for a in A];print(y,'文明',Counter(MO.FAR[x] for x in mn).most_common(),'兩邊都有三成以上',sum(sorted(a)[-2]>=300 for a in A))
    for nm,k,to in (('兩尾','num',1),('餘字','with',3),('蓮花','with',2)):print(nm,[(y,sum(1 for c in range(n) if F[c]==0 and SNAPV[Y.index(y)][c][5][PI[5][k]]==to)) for y in (500,1082,1500,1800,2026)])
