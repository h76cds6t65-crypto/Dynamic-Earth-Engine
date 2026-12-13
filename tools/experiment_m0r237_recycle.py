"""Deterministic bounded science and separate matched performance."""
import json, time, statistics, tracemalloc
from decimal import Decimal, localcontext
from fractions import Fraction as F
from src.nutrient_recycle_candidate import simulate

RATES=tuple((F(g),F(r)) for g,r in [('1','1/4'),('1/2','1'),('1','1'),('0','1/2'),('1','0'),('1','1/2')])
TOTAL=10**9

def exact(initial,g,r,t):
    with localcontext() as c:
        c.prec=60
        d=lambda x:Decimal(x.numerator)/Decimal(x.denominator)
        y=Decimal(initial[1])/sum(initial); g,r,t=map(d,(g,r,t)); k=g-r
        if not k: return y/(1+g*y*t)
        e=(k*t).exp(); return y*e/(1+g*y*(e-1)/k)

def independent_step(a,b,g,r,n):
    # exact rational inventory balances, independent flooring via numerator division
    u=F(a*b,sum((a,b)))*g/n; v=F(b)*r/n
    x,y=u.numerator//u.denominator,v.numerator//v.denominator
    return (a-x+y,b+x-y),(x,y)

def science():
    results=[]; strict=stationary=0; steps=0; maxerr=0.; exact_checks=0
    for g,r in RATES:
        for b in [TOTAL//8,TOTAL//2,TOTAL*7//8]:
            initial=(TOTAL-b,b); errors=[]; is_static=g*initial[0]==r*TOTAL
            for n in [8,16,32,64,128]:
                out,rows=simulate(initial,g,r,n); assert (out,rows)==simulate(initial,g,r,n,indexed=True)
                trace=[]
                for i,row in enumerate(rows):
                    start,end,den,before,transfers,after=row
                    assert (start,end,den)==(i,i+1,n)
                    assert before==(initial if i==0 else rows[i-1][-1])
                    assert after==independent_step(*before,g,r,n)[0] and transfers==independent_step(*before,g,r,n)[1]
                    assert sum(after)==TOTAL and min(after)>=0
                    err=float(2*abs(Decimal(after[1])/TOTAL-exact(initial,g,r,F(end,n))))
                    trace.append({'receipt':row,'normalized_l1':err}); exact_checks+=1
                e=trace[-1]['normalized_l1'];errors.append(e); steps+=n
                results.append(dict(rates=[str(g),str(r)],initial=initial,steps=n,trace=trace,error=e))
            maxerr=max(maxerr,errors[-1]); assert errors[-1]<=.03
            if is_static:
                assert all(e==0 for e in errors);stationary+=1
            else:
                assert all(a>b for a,b in zip(errors,errors[1:])),(g,r,b,errors);strict+=1
    small=0
    for total in range(1,21):
        for b in range(total+1):
            for g,r in RATES:
                initial=(total-b,b); out,rows=simulate(initial,g,r,1,indexed=True)
                assert (out,rows[0][4])==independent_step(*initial,g,r,1);small+=1
    controls={}
    for name,initial,g,r,n in [('tiny',(1,1),F(1),F(1,4),8),('opposing',(8,8),F(1),F(1,2),1),('zero_b',(100,0),F(1),F(1,2),8),('zero_a',(0,100),F(1),F(1,2),8)]:
        out,rows=simulate(initial,g,r,n,indexed=True); assert all(sum(row[-1])==sum(initial) for row in rows);controls[name]={'end':out,'rows':rows}
    assert controls['tiny']['end']==(1,1) and controls['opposing']['rows'][0][4]==(4,4) and controls['zero_b']['end']==(100,0)
    return dict(runs=len(results),steps=steps,strict=strict,stationary=stationary,max_finest_l1=maxerr,exact_step_checks=exact_checks,small_checks=small,controls=controls,runs_raw=results)

def cost():
    inputs=[((TOTAL-b,b),g,r,32) for g,r in RATES for b in [TOTAL//8,TOTAL//2,7*TOTAL//8, TOTAL//4]]*10
    def run(indexed): return tuple(simulate(*args,indexed=indexed) for args in inputs)
    pairs=[]
    for i in range(5):
        times={}; out={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();out[mode]=run(mode);times[mode]=time.perf_counter_ns()-t
        assert out[False]==out[True];pairs.append([times[False],times[True]])
    peaks=[]
    for mode in [False,True]:
        tracemalloc.start();out=run(mode);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();del out
    ratio=statistics.median(b/a for a,b in pairs);wins=sum(b<a for a,b in pairs)
    return dict(pairs_ns=pairs,median_ratio=ratio,wins=wins,peaks_bytes=peaks,calls_per_side=len(inputs),decision='OPT_IN_DIAGNOSTIC_ONLY' if ratio<=.90 and wins>=4 else 'NOT_ADOPTED')

if __name__=='__main__':
    import sys
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
