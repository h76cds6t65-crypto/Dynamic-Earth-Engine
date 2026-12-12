"""Run from restored M34/M153 workspace; standard library only."""
import json, random, sys, time, statistics
from pathlib import Path
from dataclasses import asdict
from src.common_snapshot_candidate import project, query, packed, pin

FILES = {
 'M150': ('150-radthermal', 'a44409e23e442c58ce199dcaba3ffe8928ea0436612c27071298aedcb2e0703d'),
 'M151': ('151-moisture-interface', 'f78e0be94908ae8ce1c30e0a8634eb2ca02572d7951297a076818049243d2522'),
 'M153': ('153-soil-aquifer', '43af6cffd7748a33a0b229442ea3698c7eeb807faa059e59d3d7cdc26e69221d'),
}

def main(cost=False):
    views = tuple(v for source,(name,h) in FILES.items() for v in project(source,Path('evidence/M0R'+name+'.json').read_bytes(),h))
    rng=random.Random(154)
    keys=[v.key for v in views]
    missing=[('M151',FILES['M150'][1],i,0) for i in range(100)]
    cameras=[rng.sample(keys,80)+rng.sample(missing,20) for _ in range(10)]
    def run(indexed): return tuple(query(views,k,indexed=indexed) for k in cameras)
    a=run(False); b=run(True); assert a==b
    assert all(sum(x is None for x in c)==20 for c in a)
    if cost:
        pairs=[]
        for i in range(5):
            row={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns(); got=run(mode); row[str(mode)]=time.perf_counter_ns()-t; assert got==a
            pairs.append(row)
        ratios=[p['True']/p['False'] for p in pairs]; ratio=statistics.median(ratios)
        return dict(pairs_ns=pairs,median_ratio=ratio,faster=sum(x<1 for x in ratios),adopt=ratio<=.95 and sum(x<1 for x in ratios)>=4,queries_per_side=1000,scope='batch query including construction; no global speed claim')
    def public(v):
        if v is None:return None
        return dict(asdict(v),support=json.loads(v.support))
    return dict(counts={s:sum(v.source==s for v in views) for s in FILES}, fields=sum(len(v.fields) for v in views),known_zero=sum(f[3]==0 for v in views for f in v.fields),missing_queries=200,queries=1000,quarantined=[list(v.key) for v in views if v.status!='NATIVE_ONLY'],physical_bindings=0,scope='SOURCE_ISOLATED_READ_ONLY',views=[public(v) for v in views],camera_results=[[None if v is None else list(v.key) for v in c] for c in a])

if __name__=='__main__': print(json.dumps(main(len(sys.argv)>1),sort_keys=True,separators=(',',':'),allow_nan=False))
