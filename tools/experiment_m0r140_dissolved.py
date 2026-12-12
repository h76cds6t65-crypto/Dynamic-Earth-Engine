import json,random,statistics,sys,time
from fractions import Fraction
from src.ocean_dissolved_candidate import FIELDS,step,mass_ng
from src.ocean_layers_candidate import LAYERS


def fixture(rng):
    s={a:dict(water_ng=rng.randrange(10**9,10**12),salt_ng=0 if a=='river' else rng.randrange(10**7,10**8),heat_nj=0) for a in LAYERS}
    d={a:{k:rng.randrange(10**6) for k in FIELDS} for a in LAYERS}
    m=min(s[a]['water_ng']+s[a]['salt_ng'] for a in ('upper','lower'))
    return s,0,rng.randrange(m+1),rng.randrange(s['river']['water_ng']+1),0,d,0,1


def explicit():
    s={a:dict(water_ng=1000,salt_ng=0,heat_nj=0) for a in LAYERS}
    d={a:{k:v for k in FIELDS} for a,v in zip(LAYERS,(20,40,10))}
    return s,0,500,1000,0,d,0,1


def science():
    rng=random.Random(140); cases=[fixture(rng) for _ in range(200)]+[explicit()]; rows=[]; max_round=Fraction(0)
    for args in cases:
        s,_,swap,fresh,_,d,_,_=args
        got=step(*args,fused=False); assert got==step(*args,fused=True)
        expected={a:dict(d[a]) for a in LAYERS}
        for p,(a,b,m) in zip(got['parcels'],(('upper','lower',swap),('lower','upper',swap),('river','upper',fresh))):
            assert (p['source'],p['target'],p['carrier_ng'])==(a,b,m)
            for k in FIELDS:
                den=s[a]['water_ng']+s[a]['salt_ng']; exact=Fraction(d[a][k]*m,den) if den else Fraction(0); q=int(exact)
                assert p['amounts'][k]==q and 0<=exact-q<1
                max_round=max(max_round,exact-q); expected[a][k]-=q;expected[b][k]+=q
        assert got['after']==expected and not any(got['residual'].values())
        rows.append(dict(inputs=args,result=got))
    assert rows[-1]['result']['after']=={a:dict.fromkeys(FIELDS,n) for a,n in zip(LAYERS,(40,30,0))}
    return dict(cases=len(rows),parcels=3*len(rows),component_parcels=3*len(rows)*len(FIELDS),max_rounding=str(max_round),rows=rows)


def cost():
    rng=random.Random(141); args=[fixture(rng) for _ in range(20)]; expected=[step(*a,fused=False) for a in args]; pairs=[]
    for i in range(5):
        pair={}
        for fused in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(20): assert [step(*a,fused=fused) for a in args]==expected
            pair[str(fused)]=time.perf_counter_ns()-t
        pairs.append(pair)
    ratios=[p['True']/p['False'] for p in pairs]
    return dict(pairs_ns=pairs,calls_per_side=400,median_ratio=statistics.median(ratios),faster=sum(x<1 for x in ratios),adopt=statistics.median(ratios)<=.95 and sum(x<1 for x in ratios)>=4)

if __name__=='__main__': print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
