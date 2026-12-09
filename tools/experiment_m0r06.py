"""Fixed-seed exact comparison; candidate only."""
import json, random, time, statistics
from pathlib import Path
from src import m0_v19 as r, partition_reference as p, road_natural as h, world_projection as view, spec_precedence as spec
from src.m0 import digest
from src.spatial import cached_geometry
SEED=490281
COMBOS=[(a,b) for a in (1,2,3,7) for b in (1,2,4)]
GUIDE=Path('guidance/Dynamic_Earth_Engine_v0.11.zip')

def grids():
    rng=random.Random(SEED)
    for size,side in ((5,1000),(10,500),(20,250)):
        cells,_,_,_,mass,cap=cached_geometry(size,size,side)
        e={k:rng.randrange(-20,21) for k in cells};w={k:rng.randrange(0,40*mass+1) for k in cells}
        sea=sorted(k for k in cells if rng.randrange(4)==0);paved=frozenset(k for k in cells if rng.randrange(5)==0)
        yield (e,w,sea,cap//3,size,size,side),paved

def worlds():
    for profile in ('civil','natural'):
        s=r.genesis(profile);yield s
        s,_=r.apply('coordinator',r.command('p',0,'step',profile=profile,to=250000000),s);yield s

def main():
    rows=[]
    for args,paved in grids():
        ref=h.relax(*args,paved=paved)
        for parts,workers in COMBOS:
            got=p.relax(*args,paved=paved,partitions=parts,workers=workers);assert got==ref
            rows.append(dict(operator='face',size=args[4],partitions=parts,workers=workers,digest=digest(got),transfers=len(got[3])))
    for s in worlds():
        ref=view.project(s)
        for parts,workers in COMBOS:
            got=p.project(s,partitions=parts,workers=workers);assert got==ref
            rows.append(dict(operator='projection',profile=s['profile'],tick=s['tick'],partitions=parts,workers=workers,digest=digest(got)))
    src=spec.load(GUIDE);res=[spec.resolve(src,*k) for k in spec.RULES]
    args,paved=list(grids())[-1];timings=[]
    for i in range(5):
        pair={}
        fns={'serial':lambda:h.relax(*args,paved=paved),'threaded':lambda:p.relax(*args,paved=paved,partitions=7,workers=4)}
        for name in (fns if i%2==0 else reversed(fns)):
            t=time.perf_counter_ns();got=fns[name]();pair[name]=(time.perf_counter_ns()-t)/1e6;pair[name+'_digest']=digest(got)
        assert pair['serial_digest']==pair['threaded_digest'];timings.append(pair)
    print(json.dumps(dict(seed=SEED,comparisons=rows,precedence=res,paired_ms=timings,median_ms={k:statistics.median(x[k] for x in timings) for k in ('serial','threaded')}),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
