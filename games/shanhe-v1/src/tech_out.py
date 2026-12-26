# 把科技機制跑出來的結果換成別的程式看得懂的樣子：history.json 的十七格（第一次聽說、第一次用、忘掉的那幾段），和網頁讀的 tech.json。
import json,os,sys
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
try:
    from . import tech_rules_candidate as T
except ImportError:
    import tech_rules_candidate as T
NO=9999
def read(s):
    """一縣一格的經過：[(年, 狀態, 原因, 哪一場)]"""
    o=[];i=0;g=lambda j:ord(s[j])-35
    while i<len(s):
        y=g(i)*90+g(i+1)-4000;a,b=g(i+2),g(i+3);i+=4;r=-1
        if b in(5,6):r=g(i)*90+g(i+1)-1;i+=2
        o.append((y,a,b,r))
    return o
def spans(d):
    """用得起來的那幾段：[[從, 到]]，到今天還在用的到 NO。沒人會、舊東西還在轉的也算在用。"""
    o=[]
    for y,s,_,_ in d:
        on=s in(3,4,5)
        if on and(not o or o[-1][1]!=NO):
            if o and o[-1][1]==y:o[-1][1]=NO
            else:o.append([y,NO])
        elif not on and o and o[-1][1]==NO:o[-1][1]=y
    return [v for v in o if v[0]<v[1]]
def history(H,ev):
    """改寫 history.json 的 U、K、loss。農耕照原本的；文字的第一次由帳目決定，這裡只寫忘掉的那幾段。"""
    L=[]
    for t,k in enumerate(T.OLD):
        if k=='farm':continue
        i=T.KI[k];c_=[];lo,hi=NO,-NO
        for c in range(len(ev[i])):
            d=read(ev[i][c]);s=spans(d)
            if k!='write':
                H['U'][t][c]=s[0][0] if s else NO
                kn=[y for y,a,_,_ in d if a] if k!='print' else [y for y,a,_,_ in read(ev[T.KI['paper']][c]) if a>=2]
                H['K'][t][c]=min([H['U'][t][c]]+kn)
            for (_,a),b in zip(s,[v[0] for v in s[1:]]+[NO]):
                if a<NO:c_+=[c,a,b];lo=min(lo,a);hi=max(hi,min(b,3000))
        if c_:L.append(dict(n='忘了'+{'print':'印書','canal':'水利'}.get(k,T.NODES[k]['name']),t=[t],y=[lo,hi],c=c_))
    H['loss']=L;return H
