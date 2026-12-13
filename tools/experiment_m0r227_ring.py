import json, sys, time, statistics, tracemalloc
from decimal import Decimal, localcontext
from fractions import Fraction
from src.closed_ring_candidate import simulate, discrete, binomial_weights
from src.natural import NS

PATTERNS=((10**9,0,0),(10**9,2*10**8,3*10**8),(0,7*10**8,10**8))
STEPS=(4,8,16,32,64)

def continuous(initial,rate_den):
    with localcontext() as ctx:
        ctx.prec=80
        lam=Decimal(1)/rate_den; t=(-lam).exp(); w=[Decimal(0)]*3
        for k in range(101):
            w[k%3]+=t; t=t*lam/(k+1)
        assert t*2<Decimal('1e-100') and abs(sum(w)-1)<Decimal('1e-70')
        return tuple(sum(Decimal(initial[(i-j)%3])*w[j] for j in range(3)) for i in range(3))

def check(initial,rate_den,n):
    got,rows=simulate(initial,rate_den,n)
    assert (got,rows)==simulate(initial,rate_den,n,indexed=False)
    prev=dict(zip(('a','b','c'),initial)); total=sum(initial)
    for k,r in enumerate(rows):
        assert r['start_ns']==k*(NS//n) and r['end_ns']==(k+1)*(NS//n)
        assert r['before_ng']==prev and sum(r['after_ng'].values())==total and min(r['after_ng'].values())>=0 and r['residual_ng']==0
        # independent simultaneous finite-stock update
        x=tuple(prev[z] for z in ('a','b','c')); q=tuple(v//(rate_den*n) for v in x)
        assert tuple(r['after_ng'][z] for z in ('a','b','c'))==tuple(x[i]-q[i]+q[(i-1)%3] for i in range(3))
        prev=r['after_ng']
    ref=discrete(initial,n,rate_den)
    assert ref==discrete(initial,n,rate_den,recurrence=True)
    assert sum(ref)==total
    quant=sum(abs(Fraction(v)-r) for v,r in zip(got,ref)); assert quant<=6*n
    rotated=initial[-1:]+initial[:-1]; assert simulate(rotated,rate_den,n)[0]==got[-1:]+got[:-1]
    with localcontext() as ctx:
        ctx.prec=70
        target=continuous(initial,rate_den)
        error=sum(abs(Decimal(v)-r) for v,r in zip(got,target))/total
    return dict(initial=initial,rate_den=rate_den,steps=n,endpoint=got,discrete=[str(x) for x in ref],continuous=[str(x) for x in target],quant_l1_ng=str(quant),normalized_l1=str(error),receipts=rows)

def science():
    groups=[]
    for x in PATTERNS:
        for rate in (1,2):
            runs=[check(x,rate,n) for n in STEPS]; e=[Decimal(r['normalized_l1']) for r in runs]
            passed=all(a>b for a,b in zip(e,e[1:])) and e[-1]<Decimal('.03')
            groups.append(dict(runs=runs,passed=passed))
    equilibrium=[]
    for rate in (1,2):
        for n in STEPS:
            got,rows=simulate((12345,)*3,rate,n); assert got==(12345,)*3
            equilibrium.append(dict(rate_den=rate,steps=n,endpoint=got,receipts=rows))
    tiny=[]
    for n in (1,2,4,8):
        got,rows=simulate((1,0,0),1,n); tiny.append(dict(steps=n,endpoint=got,receipts=rows))
    assert tiny[0]['endpoint']==(0,1,0) and all(r['endpoint']==(1,0,0) for r in tiny[1:])
    serial=[100,0,0]
    for i in range(3):
        q=serial[i]; serial[i]-=q; serial[(i+1)%3]+=q
    simultaneous=simulate((100,0,0),1,1)[0]
    assert tuple(serial)!=simultaneous and sum(serial)==sum(simultaneous)==100
    return dict(groups=groups,equilibrium=equilibrium,tiny=tiny,serial_control=dict(serial=serial,simultaneous=simultaneous),passed=sum(g['passed'] for g in groups))

def cost():
    cases=[(n,r) for n in range(1,65) for r in (1,2)]
    def full(flag): return [binomial_weights(n,r,recurrence=flag) for _ in range(20) for n,r in cases]
    assert full(False)==full(True)
    samples=[]
    for i in range(5):
        times={}
        for flag in (False,True) if i%2==0 else (True,False):
            t=time.perf_counter_ns(); out=full(flag); times[str(flag)]=time.perf_counter_ns()-t; del out
        samples.append(times)
    peaks=[]
    for flag in (False,True):
        tracemalloc.start(); out=full(flag); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop(); del out
    ratios=[x['True']/x['False'] for x in samples]; med=statistics.median(ratios); wins=sum(x<1 for x in ratios)
    return dict(samples_ns=samples,ratios=ratios,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.95 and wins>=4)

if __name__=='__main__':
    print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
