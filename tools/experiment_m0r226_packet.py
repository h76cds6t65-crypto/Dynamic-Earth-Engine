"""Reproducible arithmetic diagnostic, native fixtures from M181 unchanged."""
import json, random, statistics, sys, time, tracemalloc
from fractions import Fraction
from math import ceil
from src.m0 import canonical
from src.packet_reentry_candidate import reach
from src.nutrient_biomass_candidate import PACK
from tools.experiment_m0r181_admission import science as native_science
from src.solute_candidate import LAND


def oracle(a,d,p,s,w,limit):
    cap=a*d*p//10**6; n=min(limit,s//w); first=last=None; count=0
    for k in range(n+1):
        target=cap-s+k*w
        df=ceil(Fraction(target*10**6,a*d))
        if df<=p and a*d*df//10**6==target:
            if first is None: first=k
            last=k; count+=1
    return dict(max_packets=n,count=count,first=first,last=last,authority=False)


def cases():
    rng=random.Random(226); out=[]
    for _ in range(296):
        stride=rng.randint(1,80); p=rng.randint(0,80); s=rng.randint(0,stride*p)
        out.append((stride,10**6,p,s,rng.randint(1,80),rng.randint(0,500)))
    out.extend([(10,10**6,20,199,2,100),(10,10**6,20,199,3,0),(1,10**6,0,0,5,100),(10,10**6,20,190,5,100)])
    return out


def science():
    synthetic=[]; exhaustive=0
    for c in cases():
        a,d,p,s,w,n=c; expected=oracle(*c)
        assert reach(*c)==reach(*c,modular=True)==expected
        # Separate brute-force native floor equation across all small integer deficits.
        cap=a*d*p//10**6
        valid=[k for k in range(min(n,s//w)+1) if any(a*d*df//10**6==cap-s+k*w for df in range(p+1))]
        exhaustive+=min(n,s//w)+1
        assert (len(valid),valid[0] if valid else None,valid[-1] if valid else None)==(expected['count'],expected['first'],expected['last'])
        synthetic.append(dict(inputs=c,result=expected))
    source=native_science(); rows=[]
    for r in source['records']:
        l=r['committed_receipts'][-1]['native']['state']['state']['land']; b=l['biomass']; event=l['column']['event']; a,d,p=l['column']['config'][:3];s=l['water']['soil'];w=PACK['water']
        upper={'water':s,'C':b['carbon_pmol'],'other':b['other_ng']}
        for el in ('N','P'):
            upper[el]=sum(sum(b['nutrient'][el][k]) for k in LAND)+b['nutrient'][el]['sorbed']+b['nutrient'][el]['amendment']
        finite=min(upper[k]//v for k,v in PACK.items()); row=dict(case=r['case'],pin=r['terminal_pin'],clock=r['clock'],event=event,soil_ng=s,packet_ng=w,free_inventory=upper,finite_upper_bound=finite,water_only_upper_bound=s//w,terminal_errors=r['errors'],authority=False)
        assert r['db_unchanged'] and 'terminal' in r['errors']['durable']
        if event is None:
            for key,n in [('water_only',s//w),('finite_resources',finite)]:
                c=(a,d,p,s,w,n); expected=oracle(*c);assert reach(*c)==reach(*c,modular=True)==expected;row[key]=expected
        else:row['status']='EXISTING_EVENT_PRESERVED_NO_FRESH_SEARCH'
        rows.append(row)
    return dict(scope='NECESSARY_CONDITION_ONLY',decision='BLOCKED_ROTATE_M227',synthetic=synthetic,exhaustive_counts=exhaustive,native=rows,native_commits=source['commits'],native_stages=source['stages'],native_rejections=source['rejections'],native_source=source)


def cost():
    cs=cases(); expected=[reach(*c) for c in cs];pairs=[];peaks=[]
    for i in range(5):
        pair={}
        for m in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(15):assert [reach(*c,modular=m) for c in cs]==expected
            pair[str(m)]=time.perf_counter_ns()-start
        pairs.append(pair)
    for m in (False,True):
        tracemalloc.start();assert [reach(*c,modular=m) for c in cs]==expected;peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[p['True']/p['False'] for p in pairs]; med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=15*len(cs),median_ratio=med,wins=wins,peak_bytes=peaks,opt_in=med<=.95 and wins>=4)

if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
