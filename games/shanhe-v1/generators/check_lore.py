# 核對傳說、信仰、文化變得夠不夠慢、原因對不對。重跑一次歷史（不寫檔），再統計。NOLANG=1 是「假如口語從來不變」的對照。
import os,json
os.environ['DRY']='1'
from collections import Counter,defaultdict
from statistics import median
import lore as L
from lore import *
L.run();R=range(NQ);A=lambda y:Y.index(min(Y,key=lambda v:abs(v-y)));pc=lambda a:(lambda s:(round(s[len(s)//10]),round(median(s)),round(s[len(s)*9//10])))(sorted(a)) if a else None
bad=sum(len(LR.audit(E[e]['y'],v,g)[0]) for c in range(n) for e in range(NE) for _,v,g in L.FULL[c][e])
sl=[g['year']-g['since'] for c in range(n) for e in range(NE) for _,_,G_ in L.FULL[c][e] for g in G_ if not LR.CAUSES[g['cause']][1]];gp_=[];fst=[]
for c in range(n):
    for e in range(NE):
        for _,_,g in L.FULL[c][e]:
            y=sorted({x['year'] for x in g});gp_+=[b-a for a,b in zip(y,y[1:])];fst+=[y[0]-E[e]['y']] if y else []
print('講法改變',L.tot['slow'],'慢',L.tot['big'],'大事；稽核問題',bad);print('慢的原因壓了幾年（10/50/90%）',pc(sl),'最短',min(sl),'；離事情發生最短',min(fst))
yrs=sum(1 for q in R[1:] for c in range(n) for e in range(NE) if L.SNAPT[q][c][e] and L.SNAPT[q-1][c][e] for _ in (0,))
span=sum((Y[q]-Y[q-1]) for q in R[1:] for c in range(n) for e in range(NE) if L.SNAPT[q][c][e] and L.SNAPT[q-1][c][e]);print('一個地方的一個講法，平均幾年改一次',round(span/(L.tot['slow']+L.tot['big'])))
for k,nm in ((2,'傳說'),(3,'神話')):
    o=[];f=[]
    for e in range(NE):
        c=E[e]['c'];z=next((Y[q]-E[e]['y'] for q in R if L.SNAPT[q][c][e] and LR.level(L.SNAPT[q][c][e])>=k),None);w=next((Y[q]-E[e]['y'] for q in R if any(L.SNAPT[q][c][e] and LR.level(L.SNAPT[q][c][e])>=k for c in range(n))),None);o.append(z);f.append(w)
    print('發生地幾年後變成'+nm,dict(zip([x['n'] for x in E],o)),'；任何地方最早',dict(zip([x['n'] for x in E],f)))
# 讀得到書的地方，走樣少多少
for lo,hi in ((900,1500),(1500,2026)):
    a=[[0,0],[0,0]]
    for q in R:
        if lo<=Y[q]<hi:
            for c in range(n):
                for e in range(6,NE):
                    if L.SNAPT[q][c][e] and Y[q]-E[e]['y']>300:
                        b=L.reads(c,q,L.BOOK[e]);a[b][0]+=1;a[b][1]+=LR.level(L.SNAPT[q][c][e])>=2
    print(lo,hi,'公元後的事，三百年後變成傳說的比例：讀不到書',round(a[0][1]*100/max(1,a[0][0])),'％（',a[0][0],'），讀得到',round(a[1][1]*100/max(1,a[1][0])),'％（',a[1][0],'）')
# 故事跟著語言走，還是跟著鄰居走
def tal(a,b,q):
    o=[(x,y) for x,y in zip(L.SNAPT[q][a],L.SNAPT[q][b]) if x or y];return sum((400+600*sum(i==j for i,j in zip(x,y))//7) if x and y else 0 for x,y in o)/len(o) if o else None
for y in (-500,500,1082,1800):
    q=A(y);G_=defaultdict(list)
    for a in range(n):
        for b,_ in L.NB[a]:
            if a<b:
                v=tal(a,b,q);v is not None and G_['相鄰同語' if LG[a][q]==LG[b][q] else '相鄰異語'].append(v)
        for k in range(6):
            b=(a*37+k*101+13)%n;v=tal(a,b,q) if a!=b and b not in dict(L.NB[a]) else None
            if v is not None:G_['不相鄰同語' if LG[a][q]==LG[b][q] else '不相鄰異語'].append(v)
    print(Y[q],'故事相似度（千分比）',{k:(round(sum(v)/len(v)),len(v)) for k,v in sorted(G_.items())})
# 信仰換一輪要多久
for b,nm in ((7,'蓮燈'),(8,'白石誓')):
    o=[]
    for c in range(n):
        a=next((Y[q] for q in R if L.SNAPB[q][c][b]>=5),None);z=next((Y[q] for q in R if L.SNAPB[q][c][b]>=50),None)
        if a is not None and z is not None and z>a:o.append(z-a)
    print(nm,'一個縣從 5% 到 50% 幾年（10/50/90%）',pc(o),len(o),'縣')
top=lambda q,c:max(range(L.NF),key=lambda b:L.SNAPB[q][c][b])
for a,b in ((-1000,0),(0,1000),(1000,1800),(1800,2026)):
    qa,qb=A(a),A(b);m=sum(top(q,c)!=top(q-1,c) for q in range(qa+1,qb+1) for c in range(n));k=sum(L.SNAPC[q][c]!=L.SNAPC[q-1][c] for q in range(qa+1,qb+1) for c in range(n));t=(Y[qb]-Y[qa])/100
    print(Y[qa],Y[qb],'每百年：換主要信仰的縣',round(m/n/t*100,1),'％，換文化的縣',round(k/n/t*100,1),'％')
print('文化壽命（已經結束的）',pc([Y[u['b']]-Y[u['a']] for u in L.CU if u['b'] is not None]),'還在的',pc([2026-Y[u['a']] for u in L.CU if u['b'] is None and Y[u['a']]<=2026]),'共',len(L.CU))
print('換文化的主因',Counter((list(LR.WEIGHT)+['併進別的文化','起始'])[x[i+2]] if x[i+2]>=0 else '起始' for x in L.CL for i in range(0,len(x),3)))
# 文化的邊界，和語言、信仰、國界重合多少
for y in (500,1082,1800,2026):
    q=A(y);e_=[(a,b) for a in range(n) for b,_ in L.NB[a] if a<b];cu=[x for x in e_ if L.SNAPC[q][x[0]]!=L.SNAPC[q][x[1]]];f=lambda g,z:round(100*sum(g(*x) for x in z)/max(1,len(z)))
    print(Y[q],'文化邊界',len(cu),'；其中語言也不同',f(lambda a,b:LG[a][q]!=LG[b][q],cu),'％，主要信仰不同',f(lambda a,b:top(q,a)!=top(q,b),cu),'％，國家不同',f(lambda a,b:own[a][q]!=own[b][q],cu),'％；全部相鄰中語言不同',f(lambda a,b:LG[a][q]!=LG[b][q],e_),'％')
q=A(2026);print('2026 年的講法',Counter(LR.level(L.SNAPT[q][c][e]) for c in range(n) for e in range(NE) if L.SNAPT[q][c][e]))
# 祠、地名、人名：越晚的祠越多是分來的；名字比祠和信仰都活得久
BYN=('自己立','沿道路','坐船','鄰縣');sh=L.SHL;print('祠',len(sh),dict(Counter(BYN[x[4]] for x in sh)),'後來關掉',sum(x[5] is not None for x in sh))
print('新祠裡分來的比例',{f'{a} 到 {b}':(round(100*sum(x[4]>0 for x in z)/len(z)),len(z)) for a,b in ((-4000,0),(0,960),(960,1500),(1500,1900),(1900,2200)) if (z:=[x for x in sh if a<=x[2]<b])})
bad=sum(1 for e,c,y,via,by,end in sh if y<E[e]['y'] or via>=0 and not any(x[0]==e and x[1]==via and x[2]<=y and (x[5] is None or x[5]>=y) for x in sh));print('比事情還早的祠、或分自沒有祠的地方',bad)
TK=list(LR.TOPO);pn=[(c,a) for c in range(n) for a in L.PNL[c]];print('改名',len(pn),'次，',sum(1 for x in L.PNL if x),'縣',dict(Counter(TK[a[3]] for _,a in pn)),'；慢的理由壓了幾年',pc([a[1]-a[5] for _,a in pn if not LR.TOPO[TK[a[3]]][1]]) if pn else None)
gap=[b[1]-a[1] for x in L.PNL for a,b in zip(x,x[1:])];print('同一個地方兩次改名最短隔',min(gap) if gap else None,'年')
g=[c for c in range(n) if L.PNL[c] and TK[L.PNL[c][-1][3]]=='shrine'];gone=[c for c in g if not any(x[0]==L.REF[L.PNL[c][-1][4]]['tale'] and x[1]==c and x[5] is None for x in sh)];print('現在用神名的縣',len(g),'；祠已經沒了的',len(gone))
# 人名跟著信仰走，但慢一點、少一點
def names(c,b):
    s=[L.SNAPB[q][c][b]*10 for q in R];at=lambda y:s[max([q for q in R if Y[q]<=y] or [0])];return s,[LR.living_named([at(Y[q]-(8-i)*30) for i in range(9)]) for q in R]
for b,nm in ((L.LAMP,'蓮燈'),(L.OATH,'白石誓')):
    o=[];h=[];mx=0
    for c in range(n):
        s,N=names(c,b);mx=max(mx,max(N));a,z=(next((q for q in R if N[q]>=k),None) for k in (100,300))
        if a is not None and z is not None:o.append(Y[z]-Y[a])
        t=max(R,key=lambda q:s[q]);d=next((q for q in range(t,NQ) if s[q]*2<=s[t]),None)
        if d and s[t]>=400:h.append((100*s[d]//s[t],100*N[d]//max(1,N[t])))
    print(nm,'名字從一成人到三成人幾年（10/50/90%）',pc(o),len(o),'縣；最高',mx/10,'％；信的人剩一半以下時，信仰剩／名字剩（最盛時的％）',[median(x) for x in zip(*h)] if h else None,len(h),'縣')
