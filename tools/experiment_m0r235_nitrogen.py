import json,sys,time,statistics,tracemalloc
from decimal import Decimal,localcontext
from fractions import Fraction as F
from src.nitrogen_branch_candidate import simulate

INITIALS=((10**9,0,0,0),(10**9,2*10**8,10**7,2*10**7),(0,8*10**8,0,0))
RATES=tuple(tuple(F(x) for x in r) for r in ((1,'1/3','2/3'),('1/2','1/4','1/8'),(1,'1/3','666667/1000000'),(0,'1/4','1/2'),('1/2',0,0)))
STEPS=(4,8,16,32,64)

def continuum(initial,rates):
    with localcontext() as ctx:
        ctx.prec=70
        a,b,c=(Decimal(r.numerator)/r.denominator for r in rates)
        o,d,p,g=map(Decimal,initial); s=b+c
        O=o*(-a).exp()
        D=d*(-s).exp()+a*o*((-a).exp() if s==a else ((-a).exp()-(-s).exp())/(s-a))
        sink=o+d-O-D
        if s==0: return O,D,p,g
        return O,D,p+sink*b/s,g+sink*c/s

def discrete(initial,rates,n):
    a,b,c=(r/n for r in rates); o,d,p,g=map(F,initial)
    O=o*(1-a)**n
    D=d*(1-b-c)**n+a*o*sum((1-a)**i*(1-b-c)**(n-1-i) for i in range(n))
    sink=o+d-O-D
    return (O,D,p+sink*b/(b+c),g+sink*c/(b+c)) if b+c else (O,D,p,g)

def science():
    groups=[]
    for initial in INITIALS:
        for rates in RATES:
            runs=[]
            for n in STEPS:
                got,rows=simulate(initial,rates,n)
                assert (got,rows)==simulate(initial,rates,n,indexed=True)
                prev=initial
                for index,(k,j,steps,before,q,after) in enumerate(rows):
                    assert (k,j,steps,before)==(index,index+1,n,prev)
                    o,d,p,g=before; x,y,z=q
                    assert x==int(F(o)*rates[0]/n) and y==int(F(d)*rates[1]/n) and z==int(F(d)*rates[2]/n)
                    assert x<=o and y+z<=d and after==(o-x,d+x-y-z,p+y,g+z) and min(after)>=0 and sum(after)==sum(initial)
                    prev=after
                exact=discrete(initial,rates,n)
                quant=sum(abs(F(v)-r) for v,r in zip(got,exact))
                assert sum(exact)==sum(initial) and quant<=6*n
                with localcontext() as ctx:
                    ctx.prec=65
                    target=continuum(initial,rates)
                    err=sum(abs(Decimal(v)-r) for v,r in zip(got,target))/sum(initial)
                runs.append(dict(n=n,endpoint=got,quant=str(quant),error=str(err),rows=rows))
            e=[Decimal(r['error']) for r in runs]
            stationary=all(x==0 for x in e)
            passed=stationary or (all(x>y for x,y in zip(e,e[1:])) and e[-1]<Decimal('.03'))
            groups.append(dict(initial=initial,rates=list(map(str,rates)),stationary=stationary,passed=passed,runs=runs))
    tiny=simulate((1,0,0,0),(F(1),F(1),F(0)),2)[0]
    simultaneous=simulate((100,0,0,0),(F(1),F(1),F(0)),1)[0]
    serial=(0,0,100,0)
    assert tiny==(1,0,0,0) and simultaneous==(0,100,0,0) and serial!=simultaneous
    return dict(groups=groups,tiny=tiny,simultaneous=simultaneous,serial=serial,passed=sum(g['passed'] for g in groups))

def cost():
    cases=[(i,r,32) for i in INITIALS for r in RATES]
    def batch(indexed): return [simulate(i,r,n,indexed=indexed) for _ in range(20) for i,r,n in cases]
    assert batch(False)==batch(True)
    pairs=[]
    for j in range(5):
        t={}
        for x in (False,True) if j%2==0 else (True,False):
            start=time.perf_counter(); result=batch(x); t[x]=time.perf_counter()-start; del result
        pairs.append([t[False],t[True]])
    peaks=[]
    for x in (False,True):
        tracemalloc.start(); result=batch(x); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop(); del result
    ratios=[b/a for a,b in pairs]
    return dict(pairs=pairs,median=statistics.median(ratios),wins=sum(r<1 for r in ratios),peaks=peaks)

if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True))
