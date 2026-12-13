"""Bounded exact potential accounting for prescribed impermeable two-layer columns."""
from fractions import Fraction as F
G=F(981,100)
RW=1000

def coefficients(geometry):
    a,z,rho=geometry
    if any(type(v) is not int for v in geometry) or a<=0 or rho<=RW:
        raise ValueError('integer area/base and dense solid required')
    return F(z),F(1,rho*a),F(1,RW*a)

def delta(c,stock,change):
    z,bs,hw=c
    s,w=stock; ds,dw=change
    sm,wm=F(2*s+ds,2),F(2*w+dw,2)
    b,h=sm*bs,wm*hw
    solid=G*(z+b)*ds
    displacement=G*wm*bs*ds
    water=G*(z+b+h)*dw
    return solid,displacement,water

def exchange(geometry,stocks,transfer,*,cache=None):
    if len(geometry)!=2 or len(stocks)!=2 or len(transfer)!=2 or any(len(g)!=3 for g in geometry) or any(len(s)!=2 for s in stocks):
        raise ValueError('two columns required')
    if any(type(x) is not int or x<0 for s in stocks for x in s) or any(type(x) is not int for x in transfer):
        raise ValueError('integer stocks/transfers required')
    changes=(tuple(-v for v in transfer),tuple(transfer))
    final=tuple(tuple(x+d for x,d in zip(s,c)) for s,c in zip(stocks,changes))
    if any(x<0 for s in final for x in s):raise ValueError('finite donor exceeded')
    rows=[]
    for g,s,d in zip(geometry,stocks,changes):
        # Validate exact types even on hits (bool hashes like int).
        if any(type(v) is not int for v in g):raise ValueError('integer geometry required')
        if cache is None:coef=coefficients(g)
        else:
            if g not in cache:cache[g]=coefficients(g)
            coef=cache[g]
        rows.append(delta(coef,s,d))
    total=sum((x for row in rows for x in row),F(0))
    return final,tuple(rows),total

def batch(cases,*,cached=False):
    memo={} if cached else None
    return tuple(exchange(g,s,t,cache=memo) for g,s,t in cases)
