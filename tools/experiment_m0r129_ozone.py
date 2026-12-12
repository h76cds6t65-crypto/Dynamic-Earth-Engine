import json, random, statistics, time, sys
from src.ozone_candidate import step

def fixture(r,n):
    es=[dict(id=f'e{i:04}',owner='CLM',extent_pmol=r.randrange(1,100),radiation_to_chemical_nj=r.randrange(100),chemical_to_heat_nj=r.randrange(100)) for i in range(n)]
    x=sum(e['extent_pmol'] for e in es); a=sum(e['radiation_to_chemical_nj'] for e in es); b=sum(e['chemical_to_heat_nj'] for e in es)
    s=dict(O2_pmol=r.randrange(100),O3_pmol=2*x+r.randrange(100),radiation_nj=a+r.randrange(100),chemical_nj=b+r.randrange(100),heat_nj=r.randrange(100))
    return s,es

def oracle(s,es):
    v=[s[k] for k in ('O2_pmol','O3_pmol','radiation_nj','chemical_nj','heat_nj')]
    for e in es:
        n,r,h=(e[k] for k in ('extent_pmol','radiation_to_chemical_nj','chemical_to_heat_nj'))
        for i,d in enumerate((3*n,-2*n,-r,r-h,h)): v[i]+=d
    return dict(zip(('O2_pmol','O3_pmol','radiation_nj','chemical_nj','heat_nj'),v))

def science():
    r=random.Random(129); rows=[]
    for i in range(200):
        s,es=fixture(r,1+i%20); r.shuffle(es)
        q=step(s,es,0,1); assert q['stock_after']==oracle(s,es); assert q==step(s,list(reversed(es)),0,1,ordered_fast=True)
        assert q['oxygen_atom_residual_pmol']==q['energy_residual_nj']==0
        rows.append(q)
    return rows

def cost():
    s,es=fixture(random.Random(129),80); rows=[]
    assert step(s,es,0,1)==step(s,es,0,1,ordered_fast=True)
    for i in range(5):
        d={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(300): step(s,es,0,1,ordered_fast=mode)
            d[str(mode)]=time.perf_counter_ns()-t
        rows.append(d)
    ratios=[d['True']/d['False'] for d in rows]; med=statistics.median(ratios); wins=sum(v<1 for v in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__': print(json.dumps(cost() if sys.argv[1:] == ['cost'] else science(),sort_keys=True,separators=(',',':')))
