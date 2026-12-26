# 方字區（瀾語系）的語音史：兩端都是學者的構擬或實際方言，中間走哪條路由各縣收到了哪些音變決定。
#   上古音  Baxter & Sagart (2014)，2015-10-13 版資料表
#   中古音  Baxter & Sagart (2014) 記音，和八種現代方言一起取自 WikiHan（CC0）
# 這支程式只做一件事：給一個字和一個「狀態」（已到的音變、韻母走向），算出讀音。
import csv,re,json,os,unicodedata as U_
HERE=os.path.dirname(os.path.abspath(__file__));SRC=HERE+'/han_src/'   # 只留用得到的字；完整檔見 glyph-sources.txt
# 編號, 名稱, 大約年代, 說明。年代是通行說法的大略值，學者看法不一；起點和路線是模擬
RULES=[
 ('pre','前綴脫落',-420,'字首的小音節和前置輔音掉了','上古'),
 ('lat','邊音變塞音',-300,'咽化的 l 變 d、清的 l 變 th；不咽化的 l 變 y','上古'),
 ('uvu','小舌音前移',-200,'q 變喉塞音，qh 變 h 類，ɢ 變濁擦音','上古'),
 ('fr','韻尾 -r 消失',-100,'多半變 -n，有的地方變 -j','上古'),
 ('r','r 變 l',60,'單獨的 r 變成 l；夾在中間的 r 讓聲母捲起來','上古'),
 ('pal','舌音顎化',120,'三等的 t、k 一類變成 tɕ 一類','上古'),
 ('phar','咽化消失，韻母分家',200,'原本咽化的字元音變低，不咽化的字多出 j 介音','上古'),
 ('tone','聲調出現',330,'喉塞尾變上聲，-s 尾變去聲，塞音尾成為入聲','上古'),
 ('lab','輕唇化',760,'後面有 j 又帶圓唇的 p、ph、b、m 變成 f、v 一類','中古'),
 ('split','平分陰陽',850,'聲母清濁把每個調分成兩個','中古'),
 ('voi','濁音清化',930,'b、d、g 一類濁聲母變清；送不送氣各地不同','中古'),
 ('zhi','知章莊合流',1000,'三組舌尖後和舌面塞擦音併成一組','中古'),
 ('sq','濁上歸去',1010,'濁聲母的上聲字改讀去聲','中古'),
 ('stop','入聲弱化',1080,'-p、-t、-k 三種尾併成喉塞音','近代'),
 ('drop','入聲消失',1280,'喉塞尾也沒了，入聲字分到別的調','近代'),
 ('ng','疑影母脫落',1320,'字首的 ŋ 和喉塞音沒了','近代'),
 ('ri','日母捲舌',1400,'ɲ 變成 ʐ','近代'),
 ('m','-m 併入 -n',1560,'閉口韻消失','近代'),
 ('wei','微母變 w',1620,'由 m 變來的 v 變成 w','近代'),
 ('ji','見系顎化',1700,'i、y 前的 k、kh、h 變成 tɕ 一類','近代'),
]
RI={r[0]:i for i,r in enumerate(RULES)};NA=8;A_=(1<<NA)-1
# 韻母走向：哪一種現代方言的路。prof＝走到底時會有的音變，no＝這條路不發生的音變
VAR=[('官','官話','Mandarin',1130,'n','split voi zhi sq lab stop drop ng ri m wei ji'),
 ('晉','晉語','Jin',1250,'n','split voi zhi sq lab stop ri m wei ji'),
 ('吳','吳語','Wu',980,'s','split zhi sq lab stop m ji'),
 ('湘','湘語','Xiang',1020,'s','split voi zhi sq lab stop drop ri m wei ji'),
 ('贛','贛語','Gan',1000,'s','split voi zhi sq lab stop m ji'),
 ('客','客家話','Hakka',1100,'s','split voi zhi lab'),
 ('粵','粵語','Cantonese',960,'s','split voi zhi lab ng'),
 ('閩','閩語','Hokkien',560,'s','split voi')]
PROF=[sum(1<<RI[x] for x in v[5].split()) for v in VAR]
CON=['水','山','河','城','雨','人','田','日','火','雲','母','路']
# 換詞：都是真有的同義字。年代是大略的，只用來決定不早於何時
SYN=[(0,'川',-700),(1,'嶺',300),(2,'江',-600),(3,'邑',-900),(5,'儂',500),(7,'太陽',1200),(10,'娘',700),(11,'道',-600),(9,'霧',900)]
FIX={'望':('mjwaŋ³',None),'車':('t͡ɕʰæ¹',None),'出':('t͡ɕʰwit⁴',None),'不':('pjut⁴',None),'冷':('læŋ²',None)}
clean_=str.maketrans('','','\u0361\u031e\u0331\u0320\u0318\u0319\u0358')
def norm(s):
    s=s.split('/')[0];s=U_.normalize('NFC',s.translate(clean_)).replace('\u0325','')
    s=re.sub('([ptkc])ʰx','\\1ʰ',s)
    s=s.replace('ĩ̯','j').replace('ũ̯','w')
    s=re.sub('i̯(?=[^˥˦˧˨˩ⁿptkʔmnŋ]*[aeiouyɑɐəɛɔœɤøɵæɪʊʏɒɨɯ])','j',s);s=re.sub('u̯(?=.*[aeiouyɑɐəɛɔœɤøɵæɪʊʏɒɨɯ])','w',s);s=s.replace('y̯','ɥ' )
    return s.replace('i̯','i').replace('u̯','u').replace('ʷ̩','')
INI=['pʰ','p','b','mb','m','f','v','ɸ','ʋ','tɕʰ','tɕ','dʑ','ʈʂʰ','ʈʂ','ɖʐ','tsʰ','ts','dz','tʂʰ','tʂ','dʐ','tʃʰ','tʃ','dʒ','ʈʰ','ʈ','ɖ','ɳ','ɲ','tʰ','t','d','n','l','kʰ','k','ɡ','g','ŋ','ɕ','ʑ','ʂ','ʐ','ʃ','ʒ','s','z','x','ɣ','h','ɦ','ʔ']
INI=sorted(set(INI),key=len,reverse=True)
def cut(s,mc=False):
    i=next((x for x in INI if s.startswith(x) and not s[len(x):len(x)+1]=='̩' ),'')
    s=s[len(i):];g=re.match('^(.*?)(ŋʷ|kʷ|[ptkmnŋɲʔ])?([¹²³⁴˥˦˧˨˩]*)$',s)
    return i,g.group(1),g.group(2) or '',g.group(3)
def load():
    W={}
    for r in csv.DictReader(open(SRC+'wikihan-ipa.tsv',encoding='utf-8'),delimiter='\t'):W.setdefault(r['Character'],[]).append(r)
    O={}
    for r in csv.reader(open(SRC+'BaxterSagartOC2015-10-13.tsv',encoding='utf-8'),delimiter='\t'):O.setdefault(r[0],[]).append(r)
    return W,O
MCK='Middle Chinese (Baxter and Sagart 2014)'
def ocparse(s):
    raw=s.split(' (')[0].strip().split(' ')[0]
    t=re.sub(r'[\[\]*]','',raw).replace('(r)','r').replace('(','').replace(')','')
    q=t.endswith('-s');t=t[:-2] if q else t
    pre='';g=re.match(r'^(.*[.\-])(.+)$',t)
    if g:pre,t=g.group(1),g.group(2)
    g=re.match(r'^([^aeiouəɨA]*?)(ˤ?)(ʷ?)(ˤ?)(r?)([aeiouəɨA]+)(.*)$',t)
    if not g:return None
    c,p1,w,p2,r,v,cd=g.groups()
    if c=='' and r:c,r='r',''
    if pre.rstrip('.-') in('C','Cə'):pre=''            # 知道有前綴、不知道是什麼：略去
    return dict(raw='*'+raw.lstrip('*'),pre=pre.replace('-','.'),c=c,ph=bool(p1 or p2),w=bool(w),r=bool(r),v=v,cd=cd,s=q)
class Char:pass
def build(chars):
    W,O=load();out={}
    for ch in chars:
        k=Char();k.ch=ch;ws=W.get(ch)
        if not ws:continue
        ws=sorted(ws,key=lambda r:r[MCK]=='-')
        if ws[0][MCK]=='-':
            if not any(r['Mandarin']!='-' for r in ws):continue
            ws[0]={**ws[0],MCK:'?'}                      # 後起字，中古還沒有這個字
        m=FIX.get(ch) and FIX[ch][0] or ws[0][MCK];k.mraw=m
        m=m.replace('\u0361','');k.mi,k.mf,k.mc,k.mt=cut(m);k.mt='¹²³⁴'.index(k.mt)+1
        k.mg=k.mf.startswith(('j','w')) and 'j' in k.mf[:2] or bool(re.match('^[jiɨ]',k.mf))
        k.d=[]
        for v in VAR:
            x=next((r[v[2]] for r in ws if r[v[2]]!='-'),None);x=norm(x) if x else None;k.d.append((x,)+cut(x) if x else None)
        oc=[r for r in O.get(ch,[]) if r[4].strip()]
        mm=re.sub('[¹²³⁴]','',m)
        k.o=ocparse(oc[0][4]) if oc else None
        out[ch]=k
    return out
VOI='b d ɡ g ɖ ɳ dz dʑ ɖʐ dʐ dʒ z ʑ ʐ ʒ ɣ ɦ v'.split();SON='m n ŋ ɲ ɳ l j w ʋ'.split()
def isv(k):return k.mi in VOI or k.mi in SON or (k.mi=='' )
TN=['','平','上','去','入']
def asp(k,X):
    X=VAR[X][0] if X>=0 else '官'
    if X in '客贛':return True
    if X in '湘閩吳':return False
    if X=='粵':return k.mt in(1,2)
    return k.mt==1
DV={'b':'p','d':'t','ɡ':'k','g':'k','ɖ':'ʈ','dz':'ts','dʑ':'tɕ','ɖʐ':'ʈʂ','dʐ':'tʂ','dʒ':'tʃ','v':'f','z':'s','ʑ':'ɕ','ʐ':'ʂ','ʒ':'ʃ','ɣ':'x'}
def initial(k,mask,X,rh):
    on=lambda n:mask>>RI[n]&1
    i=k.mi;Xn=VAR[X][0] if X>=0 else ''
    if on('lab') and islab(k):i={'p':'f','pʰ':'f','b':'v','m':'ʋ'}[i]
    if i=='ʋ':
        if on('wei'):i='w'
        elif Xn in('吳','粵','客','贛') and X>=0:i='m' if Xn in'吳粵' else 'v'
    if i=='dʑ' and k.mt!=1 and on('zhi'):i='ʑ'          # 禪母仄聲讀擦音
    if on('voi') and i in DV:
        a=i not in('v','z','ʑ','ʐ','ʒ','ɣ') and asp(k,X);i=DV[i]+('ʰ' if a else '')
    if on('zhi'):
        g=re.match('^(ʈʂ|ʈ|tɕ|tʃ|tʂ)(ʰ?)$',i)
        if g:i='tʂ'+g.group(2)
        elif i in('ɕ','ʃ'):i='ʂ'
        elif re.match('^(ɖʐ|ɖ|dʑ|dʐ|dʒ)$',i):i='dʐ'
        elif i in('ʑ','ʒ'):i='ʐ'
        if i=='ɳ':i='n'
        if Xn in('吳','粵','客','贛','晉'):i=i.replace('ʂ','s').replace('ʐ','z')
        if Xn=='吳' and i=='dz':i='z'
    if i=='ɲ' and on('ri'):i='ʐ'
    if on('ng') and i in('ŋ','ʔ'):i=''
    if X>=0 and i=='ʔ':i=''
    if k.mi=='ɣ' and k.mg and (on('voi') or on('ng')):i='ɦ' if Xn=='吳' else ''   # 云母
    if on('ji') and re.match('^[jiyɥɪ]',rh):i={'k':'tɕ','kʰ':'tɕʰ','x':'ɕ','ts':'tɕ','tsʰ':'tɕʰ','s':'ɕ','ɡ':'dʑ','g':'dʑ','z':'ʑ','dz':'dʑ'}.get(i,i)
    # 各方言自己的走法
    if Xn=='吳' and i in('ɣ','') and isv(k):i='ɦ'
    if Xn in('吳','湘','贛','客') and i in('ŋ','n') and re.match('^[jiyɥɪ]',rh):i='ɲ'
    if Xn in('粵','客','閩') and i=='x':i='h'
    if Xn=='粵':
        if i=='kʰ' and k.mi=='kʰ':i='h'
        if i=='ɲ' or i=='ŋ' and re.match('^[jiyɥɪ]',rh):i=''
        if i=='h' and k.mi=='ɣ' and re.match('^[wujy]',rh):i=''
    if Xn=='客' and i=='h' and k.mf.startswith('w'):i='f'
    if Xn=='閩':
        i={'m':'b','ɳ':'l','n':'l','ŋ':'g','ɲ':'dʑ'}.get(i,i)
        i=i.replace('ʈʂ','ts').replace('ʈ','t').replace('ʂ','s').replace('tʃ','ts')
    if Xn=='晉' and i=='ŋ' or Xn=='湘' and i=='ŋ' and re.match('^[jiyɥɪwu]',rh):i=''
    return i
def islab(k):return k.mi in('p','pʰ','b','m') and bool(re.match('^(jw|ju)',k.mf)) and not re.search('[æeɛi]',k.mf) and not (k.mi=='m' and k.mc in('ŋʷ','kʷ'))
def coda(k,mask):
    on=lambda n:mask>>RI[n]&1
    c=k.mc
    if c in('p','t','k','kʷ') and on('stop'):c='ʔ'
    if c=='ʔ' and on('drop'):c=''
    if c=='m' and on('m'):c='n'
    return c.replace('ʷ','') if mask>>RI['split']&1 else c
def tone(k,mask):
    on=lambda n:mask>>RI[n]&1
    t=k.mt;v=isv(k)
    if t==2 and on('sq') and k.mi in VOI:t=3
    return ('陽' if v else '陰')+TN[t] if on('split') else TN[t]
def old(k,mask):
    o=k.o;on=lambda n:mask>>RI[n]&1
    rounded='ʷ' if o['w'] else '';c=o['c'];need=[]
    if o['pre']:need.append('pre')
    if re.match('^l̥?$',c):need.append('lat')
    if re.match('^(q|ɢ)',c):need.append('uvu')
    if c in('r','r̥') or o['r']:need.append('r')
    if not o['ph'] and k.mi in('tɕ','tɕʰ','dʑ','ɕ','ʑ','ɲ'):need.append('pal')
    pre='' if on('pre') else o['pre'];ph='ˤ' if o['ph'] and not on('phar') else '';r='r' if o['r'] and not on('r') else ''
    if all(on(n) for n in need) and (need or on('phar')):i=k.mi;ph_='' if on('phar') else ph;i=i+ph_;rounded='' if on('phar') else rounded;r=''
    else:
        i=c
        if on('lat'):i={'l̥':'tʰ' if o['ph'] else 'ɕ','l':'d' if o['ph'] else 'j'}.get(i,i)
        if on('uvu'):i={'q':'ʔ','qʰ':'x','ɢ':'ɣ'}.get(i,i)
        if on('r'):i={'r':'l','r̥':'x'}.get(i,i)
        if on('pal') and not o['ph'] and k.mi in('tɕ','tɕʰ','dʑ','ɕ','ʑ','ɲ'):i=k.mi
        i+=ph
    v=o['v'].replace('A','a');cd=o['cd'].replace('ʔ','');gl='ʔ' if 'ʔ' in o['cd'] else ''
    if cd.endswith('r') and on('fr'):cd=cd[:-1]+('n' if k.mc=='n' else 'j')
    if on('phar'):
        rh=k.mf;mc=k.mc
        if cd.endswith('r'):mc='r'
        body=rh+mc;rounded=''
        if rounded and rh.startswith('w'):body=rh[1:]+mc
    else:body=r+v+cd
    tl=''
    if on('tone'):tl=TN[k.mt]
    else:body+=gl+('s' if o['s'] else '')
    return (pre+i+rounded+body),tl
def say(k,mask,X):
    """回傳 (讀音, 調, 層)。層：0 上古走到一半以前，1 中古，2 走向某種方言，3 就是那種方言今天的讀音，9 沒有上古構擬"""
    if X<0 or VAR[X][0]=='閩' and mask&A_!=A_ and not k.d[X]:
        if mask&A_!=A_:
            if not k.o:return (k.mi+k.mf+k.mc,TN[k.mt],9)
            b,t=old(k,mask);return (b,t,0)
    if X>=0 and k.d[X]:
        full=PROF[X]
        if mask&full==full:return (k.d[X][0],'',3)
        rh=k.d[X][2];m=mask|(A_);i=initial(k,m,X,rh)
        if i in('w','ʋ','v','m') and islab(k) and rh[:1]=='w' or i=='w' and rh[:1]=='u':i=i if i!='w' else '';rh=rh if not i else rh[1:]
        nas='\u0303' in U_.normalize('NFD',rh)                 # 韻母已經鼻化，鼻音尾就不再寫
        cd=coda(k,m) if k.mc else k.d[X][3]
        return (i+rh+('' if nas and cd in('n','ŋ','m') else cd),tone(k,m),2)
    rh=k.mf;i=initial(k,mask,-1,rh)
    if i in('f','v','ʋ','w'):rh=re.sub('^jw?','',rh);
    return (i+rh+coda(k,mask),tone(k,mask),1)
if __name__=='__main__':
    n=json.load(open(HERE+'/need.json'));cs=sorted(set(''.join(n.values())+'川嶺江邑儂太陽娘道霧車'))
    K=build(cs);print(len(K),'字；沒有上古構擬：',''.join(c for c in K if not K[c].o))
    for c in '水山河城雨人田日火雲母路鐵紙藥電網車':
        k=K[c];print(c,k.o and k.o['raw'],'|',' '.join(''.join(say(k,(1<<i)-1,-1)[:2]) for i in range(0,NA+1)),'|',' '.join(''.join(say(k,((1<<i)-1),-1)[:2]) for i in range(NA+1,len(RULES)+1)),'|',say(k,A_|PROF[0],0)[0],say(k,A_|PROF[2],2)[0],say(k,A_|PROF[6],6)[0])
    # 規則從中古推出來的聲母、韻尾，和實際方言對不對得上
    TT=[0,0,0];BIG={}
    for x,v in enumerate(VAR):
        a=b=t=0;bad=[]
        for c,k in K.items():
            if not k.d[x]:continue
            t+=1;i=initial(k,A_|PROF[x],x,k.d[x][2]);cd=coda(k,A_|PROF[x]);I=k.d[x][1];C=k.d[x][3]
            eq=lambda p,q:p.replace('ʈʂ','tʂ').replace('h','x').replace('w','').replace('g','ɡ')==q.replace('ʈʂ','tʂ').replace('h','x').replace('w','').replace('g','ɡ')
            ok=eq(i,I);a+=ok;ok2=cd==C or (cd in'nŋ' and C in('n','ŋ','ɲ','') );b+=ok2
            if not ok:bad.append(f'{c}{i or "∅"}≠{I or "∅"}')
        TT[0]+=a;TT[1]+=b;TT[2]+=t
        print(v[1],t,'聲母 %.0f%%'%(100*a/t),'韻尾 %.0f%%'%(100*b/t),' '.join(bad)[:260])
    print('合計',TT[2],'個字音：聲母 %.1f%%，韻尾 %.1f%%'%(100*TT[0]/TT[2],100*TT[1]/TT[2]))
    # 上古走完八條變化，應該剛好落在中古音上
    bad=[c for c,k in K.items() if k.o and ''.join(say(k,A_,-1)[0])!=k.mi+re.sub('^jw?','',k.mf) +k.mc and say(k,A_,-1)[0]!=k.mi+k.mf+k.mc];print('上古走到中古後對不上的字：',''.join(bad) or '沒有')
