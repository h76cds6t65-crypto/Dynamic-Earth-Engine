# 大災以後（和改過氣候以後），一個縣的人數、買賣是平常的千分之幾。照 disaster.json 的 ms、ts 重算，和規則的 heal()、mend() 相同
import disaster_rules_candidate as X
d2=lambda s,i:(ord(s[i])-35)*90+ord(s[i+1])-35
def lift(q,y):
    """改過氣候以後，這一年養得活的人是平常的千分之幾。讀 disaster.json 的 cl（沒改過氣候就沒有這一項）"""
    n=len(q)//4
    if not n:return 1000
    lo,hi=0,n
    while lo<hi:
        m=(lo+hi)//2
        if d2(q,4*m)-4000<=y:lo=m+1
        else:hi=m
    if not lo:return d2(q,2)
    a=d2(q,4*lo-4)-4000;u=d2(q,4*lo-2)
    if lo==n:return u
    b=d2(q,4*lo)-4000;v=d2(q,4*lo+2);return u+(v-u)*(y-a)//(b-a)
class Dent:
    def __init__(s,J):
        f=lambda A:[[(d2(a,i)-4000,d2(a,i+2),(ord(a[i+4])-35)*100) for i in range(0,len(a),5)] for a in A];s.ms=f(J['ms']);s.ts=f(J.get('ts',()));s.cl=J.get('cl')
    @staticmethod
    def _at(a,y,f):
        lo,hi=0,len(a)
        while lo<hi:
            m=(lo+hi)//2
            if a[m][0]<=y:lo=m+1
            else:hi=m
        if not lo:return 1000
        y0,v,l=a[lo-1];return f(v,(y-y0)//5*5,l)
    def at(s,c,y):
        v=s._at(s.ms[c],y,X.heal);return v*lift(s.cl[c],y)//1000 if s.cl else v
    def trade(s,c,y):return s._at(s.ts[c],y,X.mend) if s.ts else 1000
def moves(J):
    """逃難的紀錄 [(年, 從哪縣, 到哪縣, 占當地千分之幾, 第幾場災)]"""
    a=J['mv'];return [(d2(a,i)-4000,d2(a,i+2),d2(a,i+4),d2(a,i+6),d2(a,i+8)) for i in range(0,len(a),10)]

def read(P_):
    """讀 disaster.json。沒有檔案，或 NODZ=1，就當作沒有大災"""
    import json,os
    f=P_+'disaster.json';return None if os.environ.get('NODZ') or not os.path.exists(f) else json.load(open(f))
def load(P_):
    """回傳 (這縣這一年人數是平常的幾倍, 逃難紀錄)"""
    J=read(P_)
    if not J:return (lambda c,y:1.),[]
    D=Dent(J);return (lambda c,y:D.at(c,y)/1000),moves(J)
def trade(P_):
    """這縣這一年的買賣是平常的幾倍"""
    J=read(P_)
    if not J or not J.get('ts'):return lambda c,y:1.
    D=Dent(J);return lambda c,y:D.trade(c,y)/1000
