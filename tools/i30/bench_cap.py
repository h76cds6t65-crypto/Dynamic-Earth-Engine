import json,sys,sqlite3,time,random,statistics
from pathlib import Path
from src import m1_authority_coast as c,m1_coast_durable as d
from src.m1_capped_donor import capped_donor
from m1_coast_transport import Transport
from fast_cap import fast_cap
from test_cap import worker
p=Path(sys.argv[1]);cases=[];original=c.capped_donor
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:s=json.loads(db.execute('SELECT state FROM state21').fetchone()[0])['coast']
assert s['tick']==560000000
def capture(packets,rows):
    cases.append((tuple(packets),tuple(rows)));return original(packets,rows)
c.capped_donor=capture
try:
    with Transport():d.advance(s,570000000)
finally:c.capped_donor=original
native=len(cases);rng=random.Random(300564)
for _ in range(10000):
    p=[rng.randrange(1,10**13) for _ in range(rng.randrange(1,5))];ds=[rng.random()*20 for _ in range(rng.randrange(1,7))];cases.append((p,worker(p,ds)))
def work(fn):
    out=[]
    for p,r in cases:
        try:out.append(fn(p,r))
        except (ValueError,ArithmeticError) as e:out.append((type(e).__name__,str(e)))
    return out
expected=work(capped_donor);assert work(fast_cap)==expected
pairs=[]
for i in range(5):
    t={}
    for fn in ([capped_donor,fast_cap] if i%2==0 else [fast_cap,capped_donor]):
        a=time.perf_counter();x=work(fn);t[fn.__name__]=time.perf_counter()-a;assert x==expected
    pairs.append([t['capped_donor'],t['fast_cap']])
print(json.dumps(dict(native_groups=native,synthetic_groups=len(cases)-native,cases=len(cases),expected_rejections=sum(x[0]=='ValueError' for x in expected),pairs_s=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),scope='optional helper only; unactivated'),indent=2))
