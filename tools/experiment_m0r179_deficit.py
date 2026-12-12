import json, random, statistics, time
from fractions import Fraction as F
from src.event_deficit_candidate import describe, audit_column
from src.m0 import canonical, Rejected
from tools.experiment_m0r170_reentry import science as history


def reference(args):
    a,d,p,s=args
    # Independently use SI volume, water density and mass conversion.
    volume=F(a,10**6)*F(d,10**9)
    pore=volume*1000*10**12*F(p,10**6)
    remaining=pore-s
    df=remaining/(volume*1000*10**12)*10**6
    q=describe(*args)
    assert F(q['deficit_ppm_num'],q['deficit_ppm_den'])==df
    assert F(q['fractional_pore_ng_num'],q['fractional_pore_ng_den'])==remaining-int(remaining)
    assert q['available_ng']==int(remaining) and q['capacity_ng']==int(pore)
    assert describe(*args,integer=False)==q
    return q


def fixtures():
    rng=random.Random(179)
    args=[(100,100000000,400000,1999993000),(100,100000000,400000,2000000000),
          (1,1,1,0),(1,1,0,0),(3,500001,700000,1),(100,100000000,400000,4000000000)]
    for _ in range(500):
        a,d,p=rng.randint(1,10**6),rng.randint(1,10**9),rng.randint(0,10**6)
        cap=a*d*p//10**6
        args.append((a,d,p,rng.randint(0,cap)))
    return args


def science():
    rows=[reference(x) for x in fixtures()]
    h=history();actual=[]
    for r in h['records']:
        l=r['final']['state']['land'];before=canonical(l)
        q=audit_column(l['column'],l['water']['soil'])
        assert canonical(l)==before and not q['authority']
        if q['hypothesis'] is not None:
            assert q['hypothesis']==reference((*l['column']['config'][:3],l['water']['soil']))
            assert q['hypothesis']['legacy_interval'] is None
        else: assert q['existing_event']==l['column']['event']
        actual.append(dict(case=r['case'],native_rejection=r['native_rejection'],terminal_rejection=r['terminal_rejection'],audit=q))
    bad=[(0,1,1,0),(1,0,1,0),(1,1,-1,0),(1,1,1000001,0),(1,1,1,1),(1,1,1,-1),(True,1,1,0),(1000001,1,1,0)]
    for x in bad:
        try:describe(*x)
        except Rejected:pass
        else:raise AssertionError(x)
    return dict(cases=len(rows),history_cases=len(actual),terminal_rejections=h['durable_rejects'],native_event_rejections=h['native_event_rejects'],native_np_rejections=h['native_np_rejects'],invalid_rejections=len(bad),rows=rows,actual=actual,full_reentry='BLOCKED',native_forcing='INCOMPATIBLE')


def cost():
    args=fixtures();ref=[describe(*x,integer=False) for x in args];pairs=[]
    for i in range(5):
        pair={}
        for flag in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(10):assert [describe(*x,integer=flag) for x in args]==ref
            pair[str(flag)]=time.perf_counter_ns()-t
        pairs.append(pair)
    ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);faster=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=10*len(args),median_ratio=med,faster_pairs=faster,adopted=med<=.95 and faster>=4,scope='isolated representation arithmetic only')

if __name__=='__main__':
    import sys
    print(canonical(cost() if 'cost' in sys.argv else science()))
