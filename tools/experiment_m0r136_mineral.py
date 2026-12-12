import json,random,statistics,sys,time
from fractions import Fraction
from src.mineral_stock_candidate import step,survey,view

def science():
    rng=random.Random(136);out=[];cases=[]
    for _ in range(200):
        a=rng.randrange(10**8);b=rng.randrange(a+1);c=rng.choice([None,rng.randrange(b+1)])
        cases.append((dict(total=a,recoverable=b,surveyed=c),[(str(i),rng.randrange(a+1)) for i in range(12)],rng.randrange(1000001)))
    cases.extend([(dict(total=2*10**12,recoverable=10**12,surveyed=10**12),[('a',7*10**11),('b',7*10**11)],750000),(dict(total=100,recoverable=60,surveyed=None),[('a',70)],0),(dict(total=100,recoverable=60,surveyed=0),[('a',70)],1000000),(survey(dict(total=100,recoverable=60,surveyed=None),40),[('a',70)],1000000)])
    for s,req,ppm in cases:
        v=step(s,req,ppm,0,1,integer=False);assert v==step(s,req[::-1],ppm,0,1,integer=True)
        left=s['surveyed'] or 0;used=0
        for row,(k,n) in zip(v['rows'],sorted(req)):
            grant=min(left,n);left-=grant;used+=grant
            p=int(Fraction(grant*40)*Fraction(ppm,1000000))
            assert row['id']==k and row['granted_packets']==grant and row['concentrate_ng']=={'Fe':p,'O':0,'Si':0} and row['tailings_ng']=={'Fe':grant*40-p,'O':grant*30,'Si':grant*30}
        assert v['after']==dict(total=s['total']-used,recoverable=s['recoverable']-used,surveyed=None if s['surveyed'] is None else left)
        assert not any(v['residual_ng'].values()) and v['mass_residual_ng']==0
        assert view('x',v['after'])['known_ore_ng']==(None if s['surveyed'] is None else left*100)
        out.append(v)
    assert [r['granted_packets'] for r in out[-4]['rows']]==[7*10**11,3*10**11]
    return out

def cost():
    a=(dict(total=10**9,recoverable=10**9,surveyed=10**9),[(str(i),10000) for i in range(128)],751231,0,1);assert step(*a,integer=False)==step(*a,integer=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(20):step(*a,integer=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
