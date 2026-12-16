import random, time, statistics, json, math
from src.m1_donor_projection_candidate import project_donor
from fast_donor import fast
rng=random.Random(290564)
# preregister 10000 groups, includes genuine raw overdraw and legal constrained rounding;
# exact outcomes or exception class/message must match; 5 alternating matched pairs.
cases=[]
for i in range(10000):
    rows=tuple((str(j),rng.randrange(1000000)/16) for j in range(rng.randrange(1,7)))
    stock=max(0,math.ceil(sum(v for _,v in rows)) + rng.randrange(-1,2))
    cases.append((stock,rows))
cases += [(9663982542,(('E',158091665.63246083),('B0',4323879681.738964),('B1',5182011194.628574))), (9706252768,(('E',159275558.57009396),('B0',4337566829.056709),('B1',5209410380.3731985))), (1,(('a',5e-324),)),(0,()),(3,(('a',1.5),('b',1.5)))]
def work(fn):
    out=[]
    for a,b in cases:
        try:out.append(fn(a,b))
        except (ValueError,ArithmeticError) as e:out.append((type(e).__name__,str(e)))
    return out
expected=work(project_donor);assert work(fast)==expected
pairs=[]
for i in range(5):
    t={}
    for fn in ([project_donor,fast] if i%2==0 else [fast,project_donor]):
        a=time.perf_counter();x=work(fn);t[fn.__name__]=time.perf_counter()-a;assert x==expected
    pairs.append([t['project_donor'],t['fast']])
print(json.dumps(dict(cases=len(cases),rejected=sum(isinstance(r[0],str) and r[0]=='ValueError' for r in expected if r),pairs_s=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),scope='binary64 donor helper only; NOT_ADOPTED in tested I29 candidate'),indent=2))
