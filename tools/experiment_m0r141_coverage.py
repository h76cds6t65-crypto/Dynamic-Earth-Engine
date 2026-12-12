import hashlib,json,statistics,time,sys,random
from dataclasses import asdict,replace
from pathlib import Path
from src.coverage_candidate import Field,project,query,compatible

PINS=('ec928428de5894fe2eae509f700e94353171050fafb2b463074bfdfe1bb09205','afdb892bf9bfc4686101ec683d50ec412b0d27f549ecd656fd52710e60d3cb57')
def load():
    data=[]
    for p,pin in zip(('M0R139-radiation','M0R140-dissolved'),PINS):
        b=Path('evidence/'+p+'.json').read_bytes(); assert hashlib.sha256(b).hexdigest()==pin
        data.append(json.loads(b))
    return data

def science():
    a,b=load(); rows=project(a,PINS[0],b,PINS[1]); expected={}
    for i,r in enumerate(a['rows']):
        d,u,s,e,_=r['got']; expected.update({('M139',PINS[0],i,str(j),'down_absorbed'):v for j,v in enumerate(d)}); expected.update({('M139',PINS[0],i,str(j),'up_absorbed'):v for j,v in enumerate(u)}); expected[('M139',PINS[0],i,'surface','absorbed')]=s;expected[('M139',PINS[0],i,'space','escaped')]=e
    for i,r in enumerate(b['rows']):
        for l,s in r['result']['after'].items():
            for k,v in s.items(): expected[('M140',PINS[1],i,l,k)]=v
    assert len(expected)==len(rows) and all(expected[r.key]==r.value for r in rows)
    assert all(r.support is None and not compatible(r,r) for r in rows)
    assert all((r.time is None if r.source=='M139' else r.time==(b['rows'][r.case]['result']['carrier']['end_ns'],)*2) for r in rows)
    keys=list(expected)[::31]; missing=[k[:3]+('unknown',k[4]) for k in keys]; result=query(rows,keys+missing);assert result==query(rows,keys+missing,indexed=False);assert all(x is None for x in result[len(keys):])
    return dict(rows=[asdict(r) for r in rows],records=len(rows),queries=len(result),missing=len(missing),known_zero=sum(r.value==0 for r in rows),unknown_support=len(rows),unknown_time=sum(r.time is None for r in rows))

def cost():
    a,b=load(); rows=project(a,PINS[0],b,PINS[1]); rng=random.Random(141); keys=[r.key for r in rng.sample(rows,200)]; ref=query(rows,keys,indexed=False); pairs=[]
    for i in range(5):
        p={}
        for indexed in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns(); assert query(rows,keys,indexed=indexed)==ref;p[str(indexed)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,queries=200,median_ratio=statistics.median(ratios),faster=sum(x<1 for x in ratios),adopt=statistics.median(ratios)<=.95 and sum(x<1 for x in ratios)>=4)
if __name__=='__main__': print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
