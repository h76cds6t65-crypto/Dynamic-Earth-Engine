# 換文字的歷史：官府、買賣、經書、學校把人往外拉，會讀的人和舊書把人留住。寫 turn.json。
# 要先有 culture.json、ledger.json、lore.json（第一遍就行）。只算文字，不改口語。
import json,os,sys,math
from collections import Counter,defaultdict
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import numpy as np
import flow as FL,script_rules_candidate as SR,turn_rules_candidate as TR,dials_candidate as DL
DL.use('script',SR);DL.use('turn',TR)
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));D,H,C,G,L=map(rd,('world.json','history.json','culture.json','ledger.json','lore.json'))
P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y);F=C['F'];used=FL.used;UN=list(C['unit'])+['syllable'];STEP=30
own=[]
for c in range(n):
    o=H['own'][c];v=[0]*NQ;j=0;cur=0
    for q in range(NQ):
        while j<len(o) and o[j]<=q:cur=o[j+1];j+=2
        v[q]=cur
    own.append(v)
cap={int(k):v['cap']-1 for k,v in H['pol'].items()}
def rle(a,q):
    r=-1
    for i in range(0,len(a),2):
        if a[i]<=q:r=a[i+1]
    return r
LG=[[rle(C['L'][c],q) for q in range(NQ)] for c in range(n)];FQ_=lambda c,q:C['lang'][LG[c][q]]['f']                     # 現在說的話屬於哪個語系；改過口的地方和祖先不同
_e=P_+'econ.json';EC=json.load(open(_e)) if os.path.exists(_e) and not os.environ.get('NOECON') else None;NOLEAGUE=os.environ.get('NOLEAGUE')      # 對照：有聯盟，但聯盟不管用哪套字
def lge(c,y):
    r=-1
    if EC:
        a=EC['lm'][c]
        for i in range(0,len(a),2):
            if a[i]<=y:r=a[i+1]
    return r
def school(c,y):return 40+100*used(6,c,y)+250*used(9,c,y)+300*used(11,c,y)+200*used(13,c,y)
NF=7;ORI={7:L['fa'],8:L['oa']};SEAT={k:min((c for c in range(n) if v[c][1]==-1 and v[c][0]<9000),key=lambda c:v[c][0]) for k,v in ORI.items()}
def faith(c,k,q):
    s=L['b'][c].get(str(k));return (ord(s[q])-35)*10 if s else 0
U0=H['U'][2];HWc=set(C['hw']['c']);HWy=C['hw']['y']
NOWAR=os.environ.get('NOWAR');TECH=int(os.environ.get('TECH','0'))   # 核對用：沒有征服；學校晚幾年
def run():
    ST=[None]*n;LOG=[[] for _ in range(n)];lit=[0]*n;gone=[False]*n;FQ={};SHARE=[[] for _ in range(n)];VS=[None]*n;VL=[[] for _ in range(n)];own_unit=EC['u'] if EC else list(range(n))
    qa=lambda y:max(q for q in range(NQ) if Y[q]<=y)
    y=min(U0)//STEP*STEP
    while y<=3000:
        q=qa(y)
        if q not in FQ:FQ.clear();T0_,f,_,_=FL.flows(q,.3);FQ[q]=(f,np.maximum(f.sum(1),1e-9),T0_)
        f,S,T_=FQ[q];sch=[school(c,y-TECH) for c in range(n)]
        lit1=[c for c in range(n) if ST[c] and used(2,c,y)]
        rd_=defaultdict(lambda:defaultdict(int));LI=[-1 if own[c][q] or NOLEAGUE else lge(c,y) for c in range(n)]                         # 每個國家（或聯盟）裡，每套字有多少人會讀
        for c in lit1:
            o_=own[c][q] or (-1-LI[c] if LI[c]>=0 else 0)
            if o_:rd_[o_][ST[c]['s']]+=int(FL.pop(c,q)*lit[c]/1000)+1
        talk={}
        def talks(o,s,c):                                                 # 同一國（或沒有國時看鄰近往來）用這套字的人，話有多雜
            k=(o,s)
            if k not in talk:
                m=Counter()
                for j in lit1:
                    if own[j][q]==o and ST[j]['s']==s:m[LG[j][q]]+=FL.pop(j,q)
                t=sum(m.values());talk[k]=int(1000*(1-sum((x/t)**2 for x in m.values()))) if t else 0
            return talk[k] if o else 0
        new=[]
        for c in range(n):
            if y<U0[c]:continue
            if ST[c] is None:
                # 第一套字：照帳上的來歷。官府教的，用官府那套
                e=G['log'][c][-1];ck=G['cause'][e[4]][0];r=G['ref'][e[5]];s=C['sc'][c];o=own[c][q];via=None
                if ck=='rule' and cap.get(o) is not None and ST[cap[o]]:s=ST[cap[o]]['s'];via=cap[o]
                elif LI[c]>=0 and c not in BORN and rd_[-1-LI[c]]:                # 聯盟裡已經有人會寫，就學盟裡最多人用的那套
                    k=max(sorted(rd_[-1-LI[c]]),key=lambda k:rd_[-1-LI[c]][k]);j=max((j for j in lit1 if LI[j]==LI[c] and ST[j]['s']==k),key=lambda j:f[c,j]);s,via=k,j
                new.append((c,TR.fresh(U0[c],s,UN[s],0 if via is None or FQ_(via,q)==FQ_(c,q) else 1),dict(kind='begin',year=U0[c],old=None,to=s,cause='start',ref=dict(via=via) if via is not None else {},since=U0[c],unit=UN[s])));continue
            if not used(2,c,y):gone[c]=True;lit[c]=0;continue
            if gone[c]:
                # 失傳以後回來：跟往來最多、會寫字的人學
                gone[c]=False;z=[j for j in lit1 if j!=c and f[c,j]>0 and not gone[j]]
                j=max(z,key=lambda j:f[c,j],default=None)
                if j is not None and ST[j]['s']!=ST[c]['s'] and y-ST[c]['at']>0:
                    s=ST[j]['s'];e=dict(kind='begin',year=y,old=ST[c]['s'],to=s,cause='again',ref=dict(via=j),since=y,unit=ST[j]['unit']);new.append((c,TR.fresh(y,s,ST[j]['unit'],int(FQ_(j,q)!=FQ_(c,q))),e))
                else:new.append((c,dict(ST[c],to=None,wait={}),None))
                continue
            st=ST[c];o=own[c][q];cs={}
            for j in np.nonzero(f[c]>=.004*S[c])[0]:
                j=int(j)
                if ST[j] is None or not used(2,j,y):continue
                k=ST[j]['s'];a=cs.setdefault(k,dict(unit=ST[j]['unit'] if ST[j]['unit']!='syllable' else 'word',w=0.,via=j,best=0,kin=False));a['w']+=f[c,j]
                if f[c,j]>a['best']:a['best']=f[c,j];a['via']=j;a['kin']=FQ_(j,q)==FQ_(c,q)
            for a in cs.values():a['trade']=int(1000*a.pop('w')/S[c]);a.pop('best')
            if o and not NOWAR:
                R_=rd_[o];ct=cap.get(o);ck=ST[ct]['s'] if ct is not None and own[ct][q]==o and ST[ct] and used(2,ct,y) else None
                for k,m in R_.items():
                    if k==st['s']:continue
                    if k!=ck and k not in cs:continue
                    a=cs.setdefault(k,dict(unit=UN[k],kin=any(FQ_(j,q)==FQ_(c,q) for j in ([ct] if k==ck else []))));a.update(realm=o,mine=m,theirs=R_[st['s']])
                    if k==ck:RULED[c,o,k].append((y,1000*m//(m+R_[st['s']])));a.update(court=1,kin=FQ_(ct,q)==FQ_(c,q),unit=ST[ct]['unit'] if ST[ct]['unit']!='syllable' else 'word')
            if LI[c]>=0:
                R_=rd_[-1-LI[c]];w=int(1000*sum(f[c,j] for j in range(n) if LI[j]==LI[c])/S[c])
                for k,m in R_.items():
                    if k!=st['s']:cs.setdefault(k,dict(unit=UN[k],kin=any(FQ_(j,q)==FQ_(c,q) for j in lit1 if LI[j]==LI[c] and ST[j]['s']==k))).update(league=w,lid=LI[c],mine=m,theirs=R_[st['s']])
            for b,s0 in SEAT.items():
                v=faith(c,b,q)
                if v>=80 and ST[s0] and ST[s0]['s']!=st['s']:
                    k=BOOK[b];
                    if k==st['s']:continue
                    a=cs.setdefault(k,dict(unit=UN[k],kin=FQ_(s0,q)==FQ_(c,q)));a['faith']=v;a['book']=b
            cs.pop(st['s'],None)
            dg=used(13,c,y);u=st['unit']
            lit[c]=SR.literacy(max(5,lit[c]),u,20,5,sch[c],STEP)
            z,e=TR.step(st,y,lit[c],cs,school=sch[c],talks=talks(o,st['s'],c),digital=dg,related=FQ_(c,q)==0)
            # 東嶼諸國自己頒行環字：不是學別人的，是官府看借來的字不合用
            if c in HWc and st['s']==0 and y>=HWy and z['s']==0:
                e=dict(kind='begin',year=HWy,old=0,to=5,cause='school',ref=dict(school=sch[c],easier=TR.easier(u,'feature',sch[c])),since=max(st['at'],HWy-90),unit='feature');z=TR.fresh(HWy,5,'feature')
            if e and e['kind']=='done':e['unit']=z['unit'];lit[c]=max(5,lit[c]*7//10)
            if z['to']:SHARE[c].append((y,z['to']['share']))
            new.append((c,z,e))
        for c,z,e in new:
            was=ST[c]['s'] if ST[c] else None;ST[c]=z
            if e:LOG[c].append(e)
            # 寫法：第一次寫字，同一個部落、同一個聯盟、官府教的就照他們的；不然自己寫成一種
            if VS[c] is None or z['s']!=was:
                o=own[c][q];ct=cap.get(o) if o else None;w=lambda j:j is not None and j!=c and VS[j] and ST[j] and ST[j]['s']==z['s']
                j=next((j for j in lit1 if own_unit[j]==own_unit[c] and w(j)),None);cz='kin'
                if j is None and w(ct):j,cz=ct,'court'
                if j is None and LI[c]>=0:j=max((j for j in lit1 if LI[j]==LI[c] and w(j)),key=lambda j:f[c,j],default=None);cz='league'
                k=VS[j]['v'] if j is not None else own_unit[c];VS[c]=dict(v=k,at=y,wait={});VL[c].append(dict(year=y,old=None,to=k,cause=cz if j is not None else 'own',ref=dict(via=j) if j is not None else {},since=y))
        # 同一套字，寫法往盟裡、國裡、買賣裡最多人用的那種靠
        lit2=[c for c in range(n) if VS[c] and ST[c] and used(2,c,y)];GRP=defaultdict(lambda:defaultdict(int))
        for c in lit2:
            o_=own[c][q] or (-1-LI[c] if LI[c]>=0 else 0)
            if o_:GRP[o_,ST[c]['s']][VS[c]['v']]+=int(FL.pop(c,q)*lit[c]/1000)+1
        hubL={}
        for c in lit2:
            if LI[c]>=0 and (LI[c] not in hubL or T_[c]>T_[hubL[LI[c]]]):hubL[LI[c]]=c
        nv=[]
        for c in lit2:
            o=own[c][q];sc_=ST[c]['s'];cs={VS[c]['v']:dict(ref={})};g=GRP.get((o or (-1-LI[c] if LI[c]>=0 else 0),sc_),{});t=sum(g.values())
            for k,m in g.items():
                a=cs.setdefault(k,dict(ref={}))
                if o:h=cap.get(o);a.update(court=1000*m//t,head=int(h is not None and own[h][q]==o and VS[h] is not None and ST[h]['s']==sc_ and VS[h]['v']==k));a['ref']['court']=dict(realm=o)
                else:h=hubL[LI[c]];a.update(league=1000*m//t,bind=int(1000*sum(f[c,j] for j in np.nonzero(f[c])[0] if LI[j]==LI[c])/S[c]),head=int(ST[h]['s']==sc_ and VS[h]['v']==k));a['ref']['league']=dict(league=LI[c])
            for j in np.nonzero(f[c]>=.02*S[c])[0]:
                j=int(j)
                if VS[j] and ST[j] and ST[j]['s']==sc_:a=cs.setdefault(VS[j]['v'],dict(ref={}));a['trade']=a.get('trade',0)+int(1000*f[c,j]/S[c]);a['ref'].setdefault('trade',dict(via=j))
            nv.append((c,)+TR.restyle(VS[c],y,lit[c],cs))
        for c,v,e in nv:
            VS[c]=v
            if e:VL[c].append(e)
        y+=STEP
    return LOG,SHARE,VL
VCZ=[['own','自己寫成一種'],['kin','照同一個部落的寫法'],['league','照聯盟的寫法'],['court','照官府的寫法'],['trade','照做買賣的對方的寫法']];VK=[k for k,_ in VCZ]
BORN={v['c'] for v in G['born'].values()}
BOOK={};RULED=defaultdict(list)          # 被用另一套字的官府管過的縣：[(年, 會官府那套字的人占幾成)]
def books():
    # 經書用發源地當時那套字寫，定了就不改
    for b,s0 in SEAT.items():BOOK[b]=C['sc'][s0]
if __name__=='__main__':
    books();LOG,SHARE,VL=run();bad=[(c,TR.audit(l)) for c,l in enumerate(LOG) if TR.audit(l)]
    SW=[];K=Counter();RF=[];RI={};ck=list(TR.CAUSES);kd=list(TR.KINDS)
    def ref(d):
        k=json.dumps(d,sort_keys=True,ensure_ascii=False)
        if k not in RI:RI[k]=len(RF);RF.append(d)
        return RI[k]
    OUT=[]
    for c,l in enumerate(LOG):
        r=[];o=[];u=None
        for e in l:
            if e['kind'] in('begin','done'):
                k=TR.turned(u,e['unit']) if u else 'new';u=e['unit'];r.append([e['year'],e['to'],UN.index(u)])
            elif e['kind']=='unit':k=TR.turned(u,e['unit']);u=e['unit'];r.append([e['year'],e['to'],UN.index(u)])
            else:k=e['kind']
            K[k,e['cause']]+=1;o.append([e['year'],kd.index(e['kind']),-1 if e['old'] is None else e['old'],e['to'],ck.index(e['cause']),ref(e['ref']),e['since'],e.get('pull',0),e.get('hold',0)])
        SW.append(r);OUT.append(o)
    # 並用的那段：[開始, 結束, 新字]
    BO=[]
    for l in LOG:
        z=[];a=None
        for e in l:
            if e['kind']=='try':a=e
            elif e['kind'] in('done','fail') and a:z.append([a['year'],e['year'],e['to'],int(e['kind']=='done')]);a=None
            elif e['kind']=='begin' and a:z.append([a['year'],e['year'],a['to'],0]);a=None
        if a:z.append([a['year'],3030,a['to'],0])
        BO.append(z)
    # 被別人的字管過三代以上的縣，換成官府那套字的有幾成。照會那套字的人占多少分四格
    BK=[[0,0] for _ in range(4)]
    for (c,o,k),v in RULED.items():
        if v[-1][0]-v[0][0]<90:continue
        i=min(3,sum(x for _,x in v)//len(v)*4//1000);BK[i][0]+=1;BK[i][1]+=any(e['kind']=='done' and e['to']==k and v[0][0]<=e['year']<=v[-1][0]+60 for e in LOG[c])
    # 聯盟成立時、一百五十年後，盟裡會寫字的縣寫得一樣（同一套字、同一種寫法）的占幾成；國家統一前後也看一次
    def sty(c,y):
        r=v=None
        for x in SW[c]:
            if x[0]<=y:r=x[1]
        for x in VL[c]:
            if x['year']<=y:v=x['to']
        return (r,v) if r is not None and used(2,c,y) else None
    def top(cs,y):
        m=Counter(z for z in(sty(c,y) for c in cs) if z);return max(m.values())/sum(m.values()) if sum(m.values())>2 else None
    LU=[[],[]]
    if EC:
        for i,l in enumerate(EC['lg']):
            e=l['end'][0] if l['end'] else 3000
            y0=next((y for y in range(l['y'],e,30) if top([c for c in range(n) if lge(c,y)==i],y)),None)
            if y0 is None or y0+150>=e:continue
            cs=[c for c in range(n) if lge(c,y0)==i and lge(c,y0+150)==i];a_,b_=top(cs,y0),top(cs,y0+150)
            if a_ and b_:LU[0].append(a_);LU[1].append(b_)
    LU=[round(100*sum(x)/max(1,len(x))) for x in LU]+[len(LU[0])];print('聯盟裡寫得一樣的縣占幾成：一開始、五代以後、幾個聯盟',LU)
    print('寫法',Counter(e['cause'] for l in VL for e in l),[(y,len({z for z in(sty(c,y) for c in range(n)) if z}),sum(1 for c in range(n) if sty(c,y))) for y in(-1000,-500,-140,500,1082,1500,1800,2026)])
    TM=[[],[],[]]
    for l in LOG:
        a=None
        for e in l:
            if e['kind']=='try':a=e['year']
            elif e['kind']=='done' and a:TM[0 if e['year']<1000 else 1 if e['year']<1800 else 2].append(e['year']-a)
    TM=[sorted(x)[len(x)//2] if x else 0 for x in TM];print('被管過的縣',BK,'換完要幾年（千年前、一八〇〇前、之後）',TM)
    print('稽核',len(bad),bad[:3]);
    for k,v in sorted(K.items()):print(k,v)
    def at(c,y):
        r=None
        for x in SW[c]:
            if x[0]<=y:r=x
        return r
    for y in(-1000,-500,0,300,600,900,1082,1300,1500,1700,1800,1900,2000,2026,2200,3000):
        m=Counter();sen=pp=0;q=max(q for q in range(NQ) if Y[q]<=y)
        for c in range(n):
            r=at(c,y)
            if r and used(2,c,y):m[r[1],UN[r[2]]]+=1;v=FL.pop(c,q);pp+=v;sen+=v*(UN[r[2]]=='word')
        print(y,sorted(m.items()),'記意思的占人口 %d%%'%(100*sen/max(pp,1)),'並用',sum(any(a<=y<b for a,b,_,_ in z) for z in BO))
    CF=HERE_+'/turn_control.json';CJ=json.load(open(CF)) if os.path.exists(CF) else {}
    if NOWAR:CJ['nowar']=[sum(v for (k,c),v in K.items() if k==d and c not in('sound','spell','fossil')) for d in('to_sound','to_sense')]      # 對照：沒有征服
    if NOLEAGUE:CJ['noleague']=LU
    if NOWAR or NOLEAGUE:json.dump(CJ,open(CF,'w'),sort_keys=True)
    elif not os.environ.get('DRY'):json.dump(dict(sw=[x or [[9999,C['sc'][c],UN.index(C['unit'][C['sc'][c]])]] for c,x in enumerate(SW)],log=OUT,both=BO,unit=UN,cause=[[k,v[0]] for k,v in TR.CAUSES.items()],kind=kd,ref=RF,book={str(k):v for k,v in BOOK.items()},P=TR.P,ruled=BK,take=TM,league=LU,vc=VCZ,vs=[[[e['year'],e['to'],VK.index(e['cause']),ref(e['ref']),e['since']] for e in l] for l in VL],nst=[[y,len({z for z in(sty(c,y) for c in range(n)) if z}),sum(1 for c in range(n) if sty(c,y))] for y in(-500,-140,500,1082,1500,1800,2026)],stat={'|'.join(k):v for k,v in K.items()}),open(P_+'turn.json','w'),ensure_ascii=False,separators=(',',':'));print('turn.json',os.path.getsize(P_+'turn.json')//1024,'KB')
