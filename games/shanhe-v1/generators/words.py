# 某縣某年，某樣東西怎麼叫。和 app.js 的 rootOf() 同一套走法：從語系的老詞根開始，照這裡收到的音變走；改說別人的話就換成那邊的
import json,os,sys,re
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));D,H,C,J,M=map(rd,('world.json','history.json','culture.json','han.json','marks.json'))
P=D['P'];n=len(P);Y=H['Y'];NQ=len(Y);F=C['F']
RX=[(re.compile(a),re.sub(r'\$(\d)',r'\\\1',b),0 if a in('l','h') else 1) for a,b in C['rule']];memo={}
def app(w,r):
    k=w+str(r)
    if k not in memo:
        a,b,z=RX[r];v=re.sub(r'([aiueo])\1+',r'\1',a.sub(b,w,count=z));memo[k]=w if len(v)<2 or not re.search('[aiueo]',v) or len(v)>8 else v
    return memo[k]
rt={}
def rootw(c,q,k,base=None):
    """base：不是詞根裡的東西（例如像聲音的詞），從它自己的樣子開始，(樣子, 縣, 版本)。"""
    R_=rt.setdefault(k,{});key=c*NQ+q
    if key in R_:return R_[key]
    v=(base[0] if base else M['root'][F[c]].get(k) or None);q0=base[2] if base else -1;a=C['ch'][c]
    for i in range(0,len(a),2):
        if a[i+1]>q:break
        if a[i]<0:v=rootw(-1-a[i],a[i+1],k,base) if not base or a[i+1]>q0 else v
        elif a[i]<100 and v and a[i+1]>q0:v=app(v,a[i])
    R_[key]=v;return v
