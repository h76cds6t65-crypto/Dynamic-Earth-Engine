import json,random,statistics,sys,time
from fractions import Fraction as F
from src.cryosphere_candidate import step,STORES,PAIRS
from src.natural import NS


def fixture(rng):
    s={k:rng.randrange(10**13) for k in STORES}; heat={k:rng.randrange(-10**16,10**16) for k,_,_ in PAIRS}
    # Drainage is feasible after planned freezing from the same initial donor.
    avail=s['land_liquid']-min(s['land_liquid'],max(0,-heat['land'])//334)
    return s,heat,rng.randrange(avail+1),rng.randrange(1,10**12),0,rng.randrange(1,NS+1)


def check(a):
    s,h,drain,area,start,end=a;r=step(*a);assert r==step(*a,gcd_depth=True)
    expected=dict(s); used=0
    for k,i,l in PAIRS:
        q=h[k]; limit=s[i] if q>=0 else s[l]
        signed=min(limit,int(F(abs(q)*1000,334000)))*(1 if q>=0 else -1)
        expected[i]-=signed;expected[l]+=signed;u=signed*334;used+=u
        assert r['heat'][k]==dict(supplied_nj=q,used_nj=u,unused_nj=q-u)
    expected['land_liquid']-=drain;expected['ocean_liquid']+=drain
    assert r['exchange']['after_ng']==expected
    assert r['exchange']['residual_ng']==r['heat_residual_nj']==0 and r['latent_change_nj']==used
    # Independent displacement in SI: m(kg)/rho(kg/m3)/area(m2), then metres to nm.
    water_delta=F(expected['ocean_liquid']-s['ocean_liquid'],10**12)
    displaced_delta=F(expected['floating_ice']-s['floating_ice'],10**12)
    ref=(water_delta+displaced_delta)/1000/F(area,10**6)*10**9
    assert r['ideal_depth_change_nm']==[ref.numerator,ref.denominator]
    assert r['ocean_equivalent_change_ng']==drain
    return r


def science():
    rng=random.Random(121);rows=[check(fixture(rng)) for _ in range(200)]
    kg=10**12; s=dict.fromkeys(STORES,0);s['land_ice']=kg;s['floating_ice']=kg
    z={k:0 for k,_,_ in PAIRS}; area=10**6; q=kg*334
    melt=check((s,dict(z,land=q,floating=q),0,area,0,NS)); assert melt['ideal_depth_change_nm']==[0,1]
    drain=check((melt['exchange']['after_ng'],z,kg,area,NS,2*NS));assert drain['ideal_depth_change_nm']==[10**6,1]
    freeze=check((drain['exchange']['after_ng'],dict(z,floating=-q),0,area,2*NS,3*NS));assert freeze['ideal_depth_change_nm']==[0,1]
    s=dict.fromkeys(STORES,0);s['snow']=4;s['permafrost_ice']=10
    limited=check((s,dict(z,snow=5000,permafrost=669),0,area,0,NS));assert limited['exchange']['after_ng']['snow_liquid']==4 and limited['heat']['permafrost']['unused_nj']==1
    return dict(seeded=rows,equal_mass=[melt,drain,freeze],limited=limited)


def cost():
    rng=random.Random(121);cases=[fixture(rng) for _ in range(1000)];pairs=[]
    for i in range(5):
        row={};out={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();out[mode]=[step(*a,gcd_depth=mode) for a in cases];row[str(mode)]=time.perf_counter_ns()-t
        assert out[True]==out[False];pairs.append(row)
    ratios=[r['True']/r['False'] for r in pairs]
    return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(x<1 for x in ratios))

if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
