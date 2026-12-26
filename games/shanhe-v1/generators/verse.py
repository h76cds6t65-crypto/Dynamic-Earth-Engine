# 九首詩和裡面的詞，過了多久聽不懂、讀不懂、不押韻。寫 verse.json。
# 詩在一個縣寫成，之後看同一個語系的每一縣、每一版：這些詞還說不說、音差多少、用哪套字、講究還在不在。
import json,os,sys,random,re
from collections import Counter,defaultdict
from words import *
import words as WD
HERE_=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[HERE_+'/../src']
import han,script_rules_candidate as SR,verse_rules_candidate as V,poems as X,scr,dials_candidate as DL
DL.use('script',SR);DL.use('verse',V);RCH=[DL.v('cul.RCH.'+str(i)) for i in range(6)];SPREAD=DL.v('ver.SPREAD')
SEED=int(os.environ.get('SEED','41'));XS=scr.Scr(C,H,F);LOSS=[[[] for _ in range(n)] for _ in range(17)]
for l in H['loss']:
    for i in range(0,len(l['c']),3):
        for t in l['t']:LOSS[t][l['c'][i]].append((l['c'][i+1],l['c'][i+2]))
def used(t,c,y):return y>=H['U'][t][c] and not any(a<=y<b for a,b in LOSS[t][c])
own=[]
for c in range(n):
    o=H['own'][c];v=[0]*NQ;j=0;cur=0
    for q in range(NQ):
        while j<len(o) and o[j]<=q:cur=o[j+1];j+=2
        v[q]=cur
    own.append(v)
def rle(a,q,w=2,d=-1):
    r=d
    for i in range(0,len(a),w):
        if a[i]<=q:r=a[i+1]
    return r
CROWD=[[2**((ord(x)-35)/3) for x in s] for s in C['cr']];PACE=[[SR.pace(int(v)) for v in r] for r in CROWD]
adj=defaultdict(dict)
for c in D['C']:
    if c[0] and c[1]:adj[c[0]-1][c[1]-1]=.62;adj[c[1]-1][c[0]-1]=.62
for r in H['road']:adj[r[0]][r[1]]=adj[r[1]][r[0]]=1.
sea=[(t['id'][0]-1,t['id'][-1]-1) for t in D['T'] if t['s']]
for a,b in sea:adj[a].setdefault(b,.7);adj[b].setdefault(a,.7)
def reach(c,y):return RCH[5] if used(13,c,y) else RCH[4] if used(11,c,y) else RCH[3] if used(10,c,y) or used(9,c,y) else RCH[2] if used(6,c,y) else RCH[1] if used(3,c,y) else RCH[0]
# ---------- 瀾語系的讀音 ----------
ALL=sorted(set(''.join(a for p in X.POEM if not p['f'] for l in p['lines'] for a,_ in l)+'憐思'));NEW=[c for c in ALL if c not in J['ch']]
HK=han.build(sorted(set(ALL)|set(J['ch'])));AD=[(re.compile(a),b) for a,b in J['ad']];hv={}
def hst(c,q):return rle(J['s'][c],q)
FM=[[C['lang'][rle(C['L'][c],q)]['f'] for q in range(NQ)] for c in range(n)]                       # 現在說的話屬於哪個語系；改過口的地方和祖先不同
_e=P_+'econ.json';GR_=json.load(open(_e))['gr'] if os.path.exists(_e) and not os.environ.get('NOECON') else None
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]
import dent
DZ,_=dent.load(P_)
def pop(c,q):return (P[c]['p'] or 60)*C['pi'][F[c]][q]/1000*(2**((ord(GR_[c][q])-60)/24) if GR_ else 1.)*DZ(c,Y[q])
def hsay(x,s):
    if (x,s) not in hv:b,t,l=han.say(HK[x],*J['st'][s]);hv[x,s]=(b.split('/')[0],t,l)
    return hv[x,s]
adm={}
def adapt(s):
    if s not in adm:adm[s]=adapt_(s)
    return adm[s]
def adapt_(s):
    for a,b in AD:s=a.sub(b,s)
    s=re.sub('[^ptkbdgmnŋslrhwyaiueo]','',s);s=re.sub(r'([aiueo])\1+',r'\1',s);s=re.sub('^([^aiueo])[^aiueowy]+','\\1',s)
    if not re.search('[aiueo]',s):s+='i'
    return (s if len(s)>1 else 'h'+s)[:8]
CT={}                                                               # 每種方言的調值多半來自哪個古調：分得出今天是平是仄
for i,_ in enumerate(han.VAR):
    m=defaultdict(Counter)
    for k in HK.values():
        if k.d[i] and k.d[i][4]:m[k.d[i][4]][k.mt==1]+=1
    CT[i]={t:v.most_common(1)[0][0] for t,v in m.items()}
def flat(x,s):
    """今天念起來是不是平聲"""
    mask,v=J['st'][s];b,t,l=hsay(x,s);d=HK[x].d[v] if v>=0 else None
    if d and (l==3 or mask>>han.RI['drop']&1):return CT[v].get(d[4],False)
    return '平' in t
CON=C['con'];LEXK={i//2:C['lex'][i] for i in range(0,len(C['lex']),2)}
lm={}
def lexed(c,q,k):
    """十二個基本詞現在是哪一個說法：(說法的編號, 從哪一版開始)。瀾語系查 han.json，其他語系查 culture.json，和詞語表用同一份紀錄。"""
    kk=(c*NQ+q)*12+k
    if kk in lm:return lm[kk]
    v=(-1,0)
    if hst(c,q)>=0:
        a=J['lx'][c]
        for i in range(0,len(a),3):
            if a[i]<=q and a[i+1]==k:v=(a[i+2],a[i])
    else:
        a=C['ch'][c]
        for i in range(0,len(a),2):
            if a[i+1]>q:break
            if a[i]<0:v=(lexed(-1-a[i],a[i+1],k)[0],a[i+1])
            elif a[i]>=100 and LEXK[a[i]-100]==k:v=(a[i]-100,a[i+1])
    lm[kk]=v;return v
sm={}
def basic(c,q):
    """自創語系的十二個基本詞現在怎麼說"""
    kk=c*NQ+q
    if kk in sm:return sm[kk]
    w=list(C['proto'][F[c]]) if F[c] else None;a=C['ch'][c]
    for i in range(0,len(a),2):
        if a[i+1]>q:break
        r=a[i]
        if r<0:w=basic(-1-r,a[i+1])
        elif w and r>=100:w=w[:];w[LEXK[r-100]]=C['lex'][2*(r-100)+1]
        elif w:w=[app(x,r) for x in w]
    sm[kk]=w;return w
# ---------- 詩寫在哪裡 ----------
def home(p):
    a=min((H['U'][2][c] for c in range(n) if FM[c][max(q for q in range(NQ) if Y[q]<=p['y'])]==p['f']),default=None)
    if a is not None and a>p['y']:p['y']=min(2990,-(-(a+60)//10)*10)                 # 那裡的人還不會寫字，詩晚一點才寫下來
    q=max(q for q in range(NQ) if Y[q]<=p['y']);z=[c for c in range(n) if FM[c][q]==p['f'] and used(2,c,Y[q])] or [c for c in range(n) if FM[c][q]==p['f']] or list(range(n))
    if p['id']=='n':return min(z,key=lambda c:H['U'][2][c]),q
    if p['id'] in 'lh':z=[c for c in z if P[c]['y']==(1 if p['id']=='h' else 0)] or z;return max(z,key=lambda c:P[c]['p'] or 0),q
    m=Counter();g=lambda c:rle(C['L'][c],q);pp=lambda c:pop(c,q)            # 其他語系：選說的人最多的那種話
    for c in range(n):
        if FM[c][q]==p['f']:m[g(c)]+=pp(c)
    return max(z,key=lambda c:(m[g(c)],pp(c))),q
# ---------- 詞怎麼被換掉：一個地方先改口，沿路傳開，傳到講不同話的地方就慢下來 ----------
def replaced(R):
    """REP[f][詞][縣] = 換掉的版本。每種詞該換多少，照 V.odds()；攢夠了就起一波。"""
    REP={};size=defaultdict(list)
    for p in X.POEM:
        q0=home(p)[1]
        for l in p['lines']:
            for a,k in l:
                r=REP.setdefault((p['f'],a),dict(k=k,q=q0,m={}));r['q']=min(r['q'],q0)
    for (f,a),r in sorted(REP.items(),key=lambda x:(x[0][0],x[0][1])):
        debt=0.;goal=R.uniform(.05,.5)*sum(F[c]==f for c in range(n))
        if a in CON:continue                                            # 十二個基本詞的換詞已經有紀錄
        r['h']=defaultdict(list)                                        # 改過口的縣，跟著學話的那一縣：[(版本, 那時已經換掉的版本或 None)]
        for q in range(r['q']+1,NQ):
            for c in range(n):
                for i in range(0,len(C['ch'][c]),2):
                    if C['ch'][c][i]<0 and C['ch'][c][i+1]==q:
                        s=-1-C['ch'][c][i];r['m'].pop(c,None);v=r['m'].get(s)
                        if v is not None:r['m'][c]=v
                        r['h'][c].append((q,v))
            fam=[c for c in range(n) if FM[c][q]==f]
            if not fam:continue
            dt=Y[q]-Y[q-1];y=Y[q];debt+=sum(V.odds(r['k'],dt,PACE[c][q]) for c in fam if c not in r['m'])/1000;tries=0
            while debt>=goal and tries<6 and any(c not in r['m'] for c in fam):
                tries+=1;s=R.choice(fam)
                if R.randrange(SR.P['TOP'])>=PACE[s][q]:continue
                seen={s};fr=[(s,1.)];got=[]
                while fr:
                    nx=[]
                    for c,w in fr:
                        got.append(c)
                        for j,e in adj[c].items():
                            if j in seen or FM[j][q]!=f:continue
                            same=rle(C['L'][c],q)==rle(C['L'][j],q)
                            if R.random()<min(1.,reach(c,y)*e*SPREAD)*(1 if own[c][q]==own[j][q] else .8)*(1 if same else .45)*w:seen.add(j);nx.append((j,w*.96))
                    fr=nx
                k=0
                for c in got:
                    if c not in r['m']:r['m'][c]=q;r['h'][c].append((q,q));k+=1
                debt-=k;goal=R.uniform(.05,.5)*len(fam);size[r['k']].append(k)
    return REP
def gone(REP,f,a,c,q,c0,q0):
    """這個詞這裡不說了多久（年）；還在說是 None。改說都城的話，就跟都城一樣。"""
    if a in CON:
        k=CON.index(a);v,w=lexed(c,q,k);return None if v==lexed(c0,q0,k)[0] else max(0,Y[q]-Y[max(w,q0)])
    x=None
    for k,v in REP[f,a]['h'].get(c,()):
        if k<=q:x=v
    return Y[q]-Y[x] if x is not None else None
def refq(c,q):
    y=Y[q];ch=C['ch'][c];ad=XS.adopts(c,y)+[Y[ch[k+1]] for k in range(0,len(ch),2) if ch[k]<0 and ch[k+1]<=q];pr=H['U'][6][c];z=SR.ref_year(y,max(ad),pr if pr<=y else None,C['rf'][c])
    return max([k for k in range(q+1) if Y[k]<=z],default=0)
def forms(p,c,q,c0,q0):
    """這首詩的每個詞，在這裡這時候怎麼念：[(音段, 簡化成字母拼得出來的音段)]"""
    o=[]
    for l in p['lines']:
        for a,_ in l:
            if p['f']==0:
                s=hst(c,q)
                if s<0:return None
                b=hsay(a,s)[0];o.append((SR.segs(b),SR.segs(adapt(b))))
            else:
                if a in X.SOUND:w=rootw(c,q,a+'~'+p['id'],(X.SOUND[a],c0,q0))
                elif a in CON:
                    i=CON.index(a);same=lexed(c,q,i)[0]==lexed(c0,q0,i)[0];b=basic(c0,q0)[i];z=basic(c,q);w=(z[i] if same else rootw(c,q,a+'~'+p['id'],(b,c0,q0))) if z else None
                else:w=rootw(c,q,a)
                if not w:return None                              # 這裡已經改說瀾語系的話
                o.append((SR.segs(w),)*2)
    return o
def run(REP):
    ROWS=[];RI={};OUT=[];HOME=[]
    for p in X.POEM:
        c0,q0=home(p);HOME.append((c0,q0));f=p['f'];W=[(a,k) for l in p['lines'] for a,k in l];old=forms(p,c0,q0,c0,q0);s0,u0,_=XS.row(c0,Y[q0]);nw=len(W);T=[]
        plan=p.get(p['kind'])
        if p['kind']=='beat':
            i=0;b=[]
            for j,l in enumerate(p['lines']):b.append((list(range(i,i+len(l))),p['beat'] if isinstance(p['beat'],int) else p['beat'][j]));i+=len(l)
            plan=b
        if p['kind']=='tone':plan=[(i,HK[a].mt==1) for i,(a,_) in enumerate(W)]
        if p['kind']=='echo':plan=[i for i,(a,_) in enumerate(W) if a in X.SOUND]
        if p['kind']=='pun':plan=[[i,nw+j] for j,(i,_) in enumerate(p['pun'])]
        cache={}
        for c in range(n):
            t=[]
            for q in range(q0,NQ):
                y=Y[q];wr=used(2,c,y);s,u,a_=XS.row(c,y);row=None;kin=FM[c][q]==f;now=forms(p,c,q,c0,q0) if kin else None
                if now is None:
                    # 說別種話：聽不懂；同一套記意思的字，讀得懂幾成
                    if u0=='word' and wr and s==s0 and u=='word':v=V.across('word');row='1'*nw+''.join(chr(40+x) for x in(0,v//20,v//20,0,0,0))
                    elif kin:row='0'*nw+''.join(chr(40+x) for x in(0,0,0,0,0,0))
                    else:row=''
                else:
                    lost=[gone(REP,f,a,c,q,c0,q0) for a,_ in W];say=[x is None for x in lost];rq=refq(c,q) if wr else q;then=forms(p,c,rq,c0,q0) or now
                    ear=[V.hear(old[i][0],now[i][0],say[i]) for i in range(nw)]
                    dr=[a in X.DRIFT for a,_ in W]
                    ew=[V.read('word',(a,old[i][1]),(a,then[i][1]),say[i],dr[i],lost[i] or 0,W[i][1]) for i,(a,_) in enumerate(W)]
                    ep=[V.read('phone',(a,old[i][1]),(a,then[i][1]),say[i]) for i,(a,_) in enumerate(W)]
                    rd_=lambda un:ew if un=='word' else [V.read(un,(a,old[i][1]),(a,then[i][1]),say[i]) for i,(a,_) in enumerate(W)]
                    k=1000;ey=[0]*nw
                    if wr and s==s0 and (u0=='word')==(u=='word'):ey=rd_(u0)
                    elif wr and s!=s0:
                        r0=XS.row(c,a_-1) if a_>H['U'][2][c] else None
                        if r0 and r0[0]==s0 and r0[1]==u0:ey=rd_(u0);k=V.old_readers(y-a_)
                    fm=[x[0] for x in now]
                    if p['kind'] in('rhyme','head'):cr=V.craft(p['kind'],dict(enumerate(fm)),plan)
                    elif p['kind']=='pun':
                        z={i:fm[i] if say[i] else None for i in range(nw)}
                        for j,(i,b) in enumerate(p['pun']):z[nw+j]=SR.segs(hsay(b,hst(c,q))[0])
                        cr=V.craft('pun',z,plan)
                    elif p['kind']=='beat':cr=V.craft('beat',dict(enumerate(fm)),plan)
                    elif p['kind']=='tone':cr=V.craft('tone',{i:flat(a,hst(c,q)) for i,(a,_) in enumerate(W)},plan)
                    elif p['kind']=='pair':cr=V.craft('pair',{i:max(ear[i],ey[i]*k//1000) for i in range(nw)},plan)
                    else:cr=V.craft('echo',{i:V.near(old[i][0],fm[i]) for i in plan},plan)
                    d=lambda v:2 if v>=1000 else 1 if v else 0
                    row=''.join(chr(48+(d(ear[i])*4 if say[i] else 12)+(3 if not say[i] and dr[i] and u0=='word' and k==1000 and ey[i]==0 and wr and s==s0 else d(ey[i]) if k else 0)) for i in range(nw))+''.join(chr(40+min(50,x//20)) for x in(V.mean(ear),V.mean(ey)*k//1000,V.mean(ew),V.mean(ep),cr,V.craft('rhyme',dict(enumerate(fm)),p['rhyme']) if p.get('rhyme') else 0))
                if row not in RI:RI[row]=len(ROWS);ROWS.append(row)
                if not t or t[-1]!=RI[row]:t+=[q,RI[row]]
            T.append(t if any(ROWS[i] for i in t[1::2]) else [])
        OUT.append(T)
    return OUT,ROWS,HOME
if __name__=='__main__':
    REP=replaced(random.Random(SEED*13+5));OUT,ROWS,HOME=run(REP)
    # 換掉的比例和規則說的對不對得上
    chk=defaultdict(list)
    for (f,a),r in REP.items():
        if a in CON:continue
        q1=max(q for q in range(NQ) if Y[q]<=min(3000,Y[r['q']]+1500));e=0;fam=[c for c in range(n) if all(FM[c][q]==f for q in range(r['q'],q1+1)) and not any(C['ch'][c][i]<0 for i in range(0,len(C['ch'][c]),2) if r['q']<=C['ch'][c][i+1]<=q1)]      # 一直沒改過口的縣
        if not fam:continue
        for c in fam:
            k=1.
            for q in range(r['q']+1,q1+1):k*=1-V.odds(r['k'],Y[q]-Y[q-1],PACE[c][q])/1000
            e+=1-k
        chk[r['k']].append((e/len(fam),sum(1 for c in fam if r['m'].get(c,999)<=q1)/len(fam)))
    print('寫成 1,500 年後換掉的詞：規則說／跑出來',{k:(round(100*sum(a for a,_ in v)/len(v)),round(100*sum(b for _,b in v)/len(v)),len(v)) for k,v in chk.items()})
    ST=[]
    for i,p in enumerate(X.POEM):
        c0,q0=HOME[i];o=[];s0,u0,_=XS.row(c0,Y[q0]);print(p['n'],Y[q0],P[c0]['n'],c0,'文字',s0,u0)
        for q in range(q0,NQ):
            z=[(pop(c,q),ROWS[rle(OUT[i][c],q)][-6:]) for c in range(n) if FM[c][q]==p['f'] and OUT[i][c] and rle(OUT[i][c],q)>=0 and ROWS[rle(OUT[i][c],q)]];t=sum(a for a,_ in z);lv=lambda j,m:round(100*sum(a for a,r in z if (ord(r[j])-40)*20>=m)/t);o.append([lv(0,500),lv(1,500),lv(2,500),lv(3,500),round(sum(a*(ord(r[4])-40)*2 for a,r in z)/t)])
        ST.append(o)
        for y in(0,300,600,1000,1500,2000,2500,3000):
            q=next((q for q in range(q0,NQ) if Y[q]>=Y[q0]+y),None)
            if q and Y[q]<=2030:print('  +%d年 %d'%(Y[q]-Y[q0],Y[q]),'懂大意以上的人％：耳朵 %d 眼睛 %d｜全用表意 %d 全用表音 %d｜講究剩 %d％'%tuple(o[q-q0]),'原地',ROWS[rle(OUT[i][c0],q)])
    n0=len(J['ch']);F_={c:[] for c in NEW};enc=lambda i:chr(40+i+(1 if i>=52 else 0));MX=[]
    for mask,v in J['st']:
        row=''
        for c in NEW:
            b,t,l=han.say(HK[c],mask,v);f=f'{l}{b}|{t}'
            if f not in F_[c]:F_[c].append(f)
            row+=enc(F_[c].index(f))
        MX.append(row)
    RL=[]
    KR=han.build(sorted(set(''.join(r['ch'] for r in X.REAL))))
    for r in X.REAL:
        o=[]
        for nm,fn in [('上古音',lambda k:'*'+han.say(k,0,-1)[0] if k.o else '')]+[('中古音',lambda k:k.mi+k.mf+k.mc)]+[(v[1],(lambda i:lambda k:k.d[i][0] if k.d[i] else '')(i)) for i,v in enumerate(han.VAR)]:
            t=[fn(KR[c]).replace('\u032f','') for c in r['ch']]
            if all(t):o.append([nm,t,int(len({V.tail(SR.segs(x)) for x in t})==1)])
        RL.append(dict(n=r['n'],t=r['t'],line=r['line'],ch=r['ch'],r=o));print(r['n'],[(a,z) for a,_,z in o])
    # 說明段落裡可以挑的地方：瀾語系每種方言挑人最多的一縣，其他語系挑幾種不同的話
    PL=[]
    for i,p in enumerate(X.POEM):
        c0,q0=HOME[i];g=defaultdict(list);q1=max(q for q in range(NQ) if Y[q]<=(1825 if p['f']==0 else 1082))
        for c in range(n):
            if FM[c][q1]!=p['f'] or c==c0:continue
            if p['f']==0:
                h=hst(c,q1);v=J['st'][h][1] if h>=0 else -1
                if v>=0:g[han.VAR[v][1]].append((pop(c,q1),c))
            else:g[rle(C['L'][c],q1)].append((pop(c,q1),c))
        z=[(k,max(v)[1],sum(a for a,_ in v)) for k,v in g.items()];z.sort(key=lambda x:-x[2]);PL.append([[c0,'寫詩的地方']]+[[c,'後來說'+k if p['f']==0 else ''] for k,c,_ in z[:7 if p['f']==0 else 4]])
    # 在家鄉念，講究什麼時候開始破、什麼時候沒了
    BR=[]
    for i,p in enumerate(X.POEM):
        c0,q0=HOME[i];g_=lambda q:ROWS[rle(OUT[i][c0],q)];v=[(Y[q],(ord(g_(q)[-2])-40)*2 if g_(q) else 0) for q in range(q0,NQ) if Y[q]<=2026];BR.append([next((y for y,x in v if x<90),None),next((y for y,x in v if x<40),None)]);print(p['n'],'家鄉的講究 開始破／沒了',BR[-1])
    out=dict(place=PL,broke=BR,chk={k:[round(100*sum(a for a,_ in v)/len(v)),round(100*sum(b for _,b in v)/len(v)),len(v)] for k,v in chk.items()},h=dict(ch=''.join(NEW),f=[F_[c] for c in NEW],m=MX,oc=[HK[c].o['raw'] if HK[c].o else '' for c in NEW],mc=[HK[c].mraw.replace('\u0361','') for c in NEW],d=[[x[0] if x else '' for x in HK[c].d] for c in NEW]),
        poem=[dict(id=p['id'],n=p['n'],f=p['f'],y=Y[HOME[i][1]],c=HOME[i][0],q=HOME[i][1],k=p['kind'],l=[len(l) for l in p['lines']],w=[a for l in p['lines'] for a,_ in l],t=[k for l in p['lines'] for _,k in l],say=p['say'],g=p.get(p['kind']) if p['kind'] in('rhyme','head','pun','pair','beat') else None,r=p.get('rhyme')) for i,p in enumerate(X.POEM)],
        snd=X.SOUND,syn=X.SYN,drift=X.DRIFT,row=ROWS,at=OUT,words={k:list(v) for k,v in V.WORDS.items()},kind={k:list(v) for k,v in V.VERSE.items()},lev=[b for _,b in V.LEVELS],P=V.P,stat=ST,real=RL)
    if not os.environ.get('DRY'):json.dump(out,open(P_+'verse.json','w'),ensure_ascii=False,separators=(',',':'));print('verse.json',os.path.getsize(P_+'verse.json')//1024,'KB',len(ROWS),'列',len(NEW),'新字')
