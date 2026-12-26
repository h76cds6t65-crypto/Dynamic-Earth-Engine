# 方字的考古字形，逐字標出處。
#   甲骨文、金文、隸書：漢典書法字形，經 zhouyongh/hanzi-glyphs-svg 整理，附著錄號、器名、時代（漢典聲明 CC0 1.0，但聲明不及第三方權利）
#   小篆：開元小篆，描自清同治十二年陳昌治本《說文解字》（OFL 1.1）
#   CLEAN=1 時只用授權沒有疑問的來源：甲骨改用 Oracular（OFL 1.1），不收金文和隸書
# 同一時期有好幾個寫法時，取和其他寫法最像的那一個，不挑好看的。
# 要先把兩個來源庫取回 SRC 資料夾：frankslin/kaiyuan-small-seal-font、zhouyongh/hanzi-glyphs-svg（commit 0760adb）；CLEAN=1 還要 Oracular 的 orac.woff2
import json,csv,re,os,glob
import numpy as np
from collections import defaultdict
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from PIL import Image,ImageDraw,ImageFilter,ImageChops
HERE=os.path.dirname(os.path.abspath(__file__));S=os.environ.get('SRC','/tmp/src/');K=S+'kaiyuan-small-seal-font/';G=S+'hanzi-glyphs-svg/glyphs/';CLEAN=bool(os.environ.get('CLEAN'));OUT=os.environ.get('OUT','../page/ancient.json')
SEL=json.load(open(HERE+'/ancient_sel.json'))
n=json.load(open(HERE+'/need.json'));need=sorted(set(''.join(n.values())+'川嶺江邑儂太陽娘道霧車雲魚鳥')-set('汽'))
def flat(rec,k=6):
    P=[];cur=[];p0=(0,0)
    for op,a in rec:
        if op=='moveTo':
            if len(cur)>2:P.append(cur)
            cur=[a[0]];p0=a[0]
        elif op=='lineTo':cur.append(a[0]);p0=a[0]
        elif op=='curveTo':
            b,c,d=a
            for i in range(1,k+1):
                t=i/k;u=1-t;cur.append(tuple(u*u*u*p0[j]+3*u*u*t*b[j]+3*u*t*t*c[j]+t*t*t*d[j] for j in(0,1)))
            p0=d
        elif op=='qCurveTo':
            pts=[p0]+[q for q in a];o=list(a)
            for m in range(len(o)-1):
                c=o[m];e=o[m+1] if m==len(o)-2 else tuple((o[m][j]+o[m+1][j])/2 for j in(0,1))
                for i in range(1,k+1):
                    t=i/k;u=1-t;cur.append(tuple(u*u*p0[j]+2*u*t*c[j]+t*t*e[j] for j in(0,1)))
                p0=e
    if len(cur)>2:P.append(cur)
    return P
def svg(f):
    P=[]
    for d in re.findall(r'<path[^>]*?\sd="([^"]+)"',open(f,encoding='utf-8').read(),re.S):
        r=RecordingPen();parse_path(d,r);P+=flat(r.value)
    return P
def rdp(p,e):
    if len(p)<3:return p
    a=np.array(p);b=a[-1]-a[0];L=np.hypot(*b)
    d=np.abs(b[0]*(a[0][1]-a[:,1])-(a[0][0]-a[:,0])*b[1])/L if L>1e-6 else np.hypot(a[:,0]-a[0][0],a[:,1]-a[0][1])
    k=int(d.argmax())
    return rdp(p[:k+1],e)[:-1]+rdp(p[k:],e) if d[k]>e else [p[0],p[-1]]
def bb(q):
    X=[p[0] for p in q];Y=[p[1] for p in q];return min(X),min(Y),max(X),max(Y)
def rub(P):
    """整塊拓片（黑底白字）：拿掉外框，剩下的就是字。雜點太多的不用"""
    if len(P)>45:return []
    b=bb([p for q in P for p in q]);W,H=b[2]-b[0],b[3]-b[1];o=[]
    k=199/max(W,H);T=ras([[((x-b[0])*k,(y-b[1])*k) for x,y in q] for q in P],50).reshape(50,50)[:max(2,int(50*H*k/200)),:max(2,int(50*W*k/200))]
    if T.mean()<.68*255:return P          # 田、日、國這種有外框的字，不是拓片
    for q in P:
        c=bb(q);A=abs(sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(len(q))))/2
        if (c[2]-c[0])>.93*W and (c[3]-c[1])>.93*H and A>.8*W*H and len(P)>1:continue
        o.append(q)
    return o if len(o)<len(P) else []
def fit(P,size=186,keep=1.1,speck=0):
    P=rub(P)
    if not P:return []
    if speck:   # 掃描留下的細線：很扁、又在字的外緣
        Y=[y for q in P for _,y in q];h=max(Y)-min(Y)
        P=[q for q in P if not (max(y for _,y in q)-min(y for _,y in q)<h*.055 and (min(y for _,y in q)>max(Y)-h*.07 or max(y for _,y in q)<min(Y)+h*.07))] or P
    X=[p[0] for q in P for p in q];Y=[p[1] for q in P for p in q];k=size/max(max(X)-min(X),max(Y)-min(Y));mx=(max(X)+min(X))/2;my=(max(Y)+min(Y))/2;o=[]
    for q in P:
        q=[(100+(x-mx)*k,100+(y-my)*k) for x,y in q]
        if q[0]!=q[-1]:q.append(q[0])
        h=max(range(len(q)),key=lambda i:(q[i][0]-q[0][0])**2+(q[i][1]-q[0][1])**2)
        r=[(round(x),round(y)) for x,y in rdp(q[:h+1],keep)[:-1]+rdp(q[h:],keep)[:-1]]
        r=[p for i,p in enumerate(r) if p!=r[i-1]]
        A=abs(sum(r[i-1][0]*r[i][1]-r[i][0]*r[i-1][1] for i in range(len(r))))/2
        if len(r)>2 and A>6:o.append([v for p in r for v in p])
    return o
def ras(P,n=40):
    im=Image.new('1',(200,200))
    for q in P:
        t=Image.new('1',(200,200));ImageDraw.Draw(t).polygon(q,fill=1);im=ImageChops.logical_xor(im,t)
    return np.asarray(im.convert('L').resize((n,n),Image.BOX).filter(ImageFilter.GaussianBlur(1.6)),float).ravel()
def medoid(L):
    """L: [(contours, label)]：取和同期其他寫法最像的一個"""
    L=[x for x in L if x[0]]
    if len(L)<3:return min(L,key=lambda x:sum(map(len,x[0]))) if L else None
    M=np.array([ras(p) for p,_ in L]);M/=np.linalg.norm(M,axis=1)[:,None]+1e-9
    return L[int((M@M.T).sum(1).argmax())]
cut_=lambda s:re.sub('[\ue000-\uf8ff].*[\ue000-\uf8ff]|[\ue000-\uf8ff]+','□',s)
seal=defaultdict(list)
for l in open(K+'third_party/unicode/ucd/SealSources.txt',encoding='utf-8'):
    if 'kSEAL_MCJK' in l and l[0]!='#':
        a=l.rstrip('\n').split('\t')
        if a[2]:seal[chr(int(a[2],16))].append(a[0][2:])
# 對照表用篆形隸定字，現代字要另外指；AS 是《說文》寫成別的字，頁面會寫明
SAME=dict(丘='3E79A',原='3F187',岡='3EA70',定='3E4C1',川='3F176',平='3DDF5',津='3F097',湄='3F087',漢='3EF7A',潭='3EF9F',澤='3F058',琴='3F584',簡='3DD1F',素='3F731',西='3F284',谷='3F190',赤='3EDA2',部='3E25A',鐵='3F983',長='3EB4E',關='3F2CA',陵='3FB02',聯='3F2E8',黑='3ED6F',普='3E33F',網='3E5CB',贛='3E201')
AS=dict(洲=('州','3F181'),溪=('谿','3F191'),砂=('沙','3F06A'),耶=('邪','3E2C9'),芷=('茝','3D163'),霧=('霚','3F1DE'),墟=('虛','3E79C'))
ERA_B=[('商代晚期','商代晚期或西周早期',-1150),('西周早期','西周早期或中期','西周',-980),('西周中期','西周中期偏晚',-880),('西周晚期','西周晚期或春秋早期',-800),('春秋早期','春秋中期','春秋晚期','春秋','春秋中期偏晚','春秋中期或晚期','春秋晚期或戰國早期',-600),('戰國早期','戰國中期','戰國晚期','戰國','戰國中期偏晚',-330)]
ERA_C=[('秦',-215),('西漢',-100),('新莽',15),('東漢',120),('曹魏','孫吳','蜀漢','魏晉','西晉',270),('東晉','晉',350)]
def bucket(I,E,kind):
    o=[]
    for e in E:
        L=[(fit(svg(G+f'{kind}/{f}')),(p,cut_(b)+('・'+cut_(no) if no else ''),ch,sid)) for f,p,b,no,ch,sid in I if p in e[:-1]]
        m=medoid(L)
        if m:o.append((e[-1],m,len(L)))
    return o
orac=None
if CLEAN:
    from fontTools.ttLib import TTFont
    T=TTFont(os.environ.get('ORAC','/tmp/dsh/a/package/data/fonts/orac.woff2'));cm=T.getBestCmap();gs=T.getGlyphSet();SI=dict(網='网',聯='联',聽='听',長='长',雲='云',馬='马',鳴='鸣',黃='黄',龍='龙')
O={};stat=defaultdict(list)
for c in need:
    e={};V=SEL.get(c,{})
    if CLEAN:
        g=cm.get(ord(c)) or cm.get(ord(SI.get(c,'\0')))
        if g:
            r=RecordingPen();gs[g].draw(r)
            if len(r.value)>2:e['o']=dict(p=fit([[(x,-y) for x,y in q] for q in flat(r.value)]),s='Oracular')
    else:
        m=medoid([(fit(svg(G+f'oracle/{f}')),(b,no)) for f,p,b,no,ch,sid in V.get('oracle',[]) if p in('','西周')])
        if m:
            b,no=m[1];g=re.search('(賓組|歷組|何組|出組|黃組|無名組|子組|𠂤組|𠂤賓間|花東|非王無名組|午組)',b)
            e['o']=dict(p=m[0],s=(no.replace('合','合集 ') if no else b.split(' ')[0])+('，'+g.group(1) if g else ''))
        B=bucket(V.get('bronze',[]),ERA_B,'bronze')
        if len(B)>3:B=[B[0],B[len(B)//2],B[-1]]
        if B:e['b']=[dict(y=y,p=m[0],s=m[1][1].replace('・',' ')+'，'+m[1][0]) for y,m,_ in B]
        C=bucket(V.get('clerical',[]),ERA_C,'clerical')
        if len(C)>3:C=[C[0],next(x for x in C[1:-1] if x),C[-1]] if C[-1][0]<=350 else C[:3]
        if not C:
            m=medoid([(fit(svg(G+f'clerical/{f}')),('漢印',cut_(b))) for f,p,b,no,ch,sid in V.get('clerical',[])])
            if m:C=[(-50,m,1)]
        if C:e['c']=[dict(y=y,p=m[0],s=(m[1][1]+'，'+m[1][0] if m[1][0]!='漢印' else m[1][1]).replace('睡.','睡虎地秦簡 ').replace('熹.','熹平石經 ')) for y,m,_ in C]
    for cp in seal.get(c) or [SAME.get(c) or AS.get(c,('',''))[1]]:
        f=K+f'glyphs/u{cp}.svg'
        if cp and os.path.exists(f):
            e['s']=dict(p=fit(svg(f),speck=1),s='說文解字'+(f'，作「{AS[c][0]}」' if c in AS else ''));break
    if e:O[c]=e
    for k in'obsc':(e.get(k) and stat[k].append(c))
json.dump(O,open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
print(len(need),'字',{k:len(v) for k,v in stat.items()},os.path.getsize(OUT)//1024,'KB；都沒有：',''.join(c for c in need if c not in O))
