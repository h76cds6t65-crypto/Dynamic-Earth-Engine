import json,random,sys,time,statistics
from fractions import Fraction as F
from src.ice_enthalpy_candidate import invert,advance,OWNERS
from src.cryosphere_candidate import step,STORES,PAIRS
from src.m0 import Rejected

def fixtures():
    rng=random.Random(190)
    explicit=[(10,h,'land') for h in (-420,-1,0,1,3339,3340,4180)]
    return explicit+[(m,rng.randint(-42*m,418*m),rng.choice(OWNERS)) for m in [rng.randint(1,10**8) for _ in range(200)]]

def oracle(row):
    # Independently reconstruct physical SI quantities from reported phase masses and offset.
    m=F(row['mass_ng'],10**12); ice=F(*row['ice_ng'])/10**12; liquid=F(*row['liquid_ng'])/10**12
    t=F(*row['offset_K']); H=F(row['enthalpy_nj'],10**9)
    assert ice>=0 and liquid>=0 and ice+liquid==m
    assert -20<=t<=20
    assert not(t<0 and liquid) and not(t>0 and ice)
    assert ice*2100*t+liquid*(334000+4200*t)==H
    assert (row['phase']=='ice')==(t<0) and (row['phase']=='liquid')==(t>0)

def science():
    rows=[]; rng=random.Random(1901)
    for m,h,owner in fixtures():
        a=invert(m,h,owner); assert a==invert(m,h,owner,fast=False);oracle(a)
        end=rng.randint(-42*m,418*m); mid=(h+end)//2
        direct=advance(m,h,end-h,owner); first=advance(m,h,mid-h,owner); second=advance(m,mid,end-mid,owner)
        assert direct['after']==second['after']; assert advance(m,end,h-end,owner)['after']==a
        for z in (direct,first,second):assert z['residual_nj']==0;oracle(z['after'])
        rows.append(dict(initial=a,mid=first['after'],final=direct['after']))
    native=[]; base=dict.fromkeys(STORES,0); heats={k:0 for k,_,_ in PAIRS}
    for k,i,l in PAIRS:
        for n in range(20):
            m=rng.randint(1,10000); liq=rng.randint(0,m); q=rng.randint(-334*m*2,334*m*2)
            s=dict(base,**{i:m-liq,l:liq}); r=step(s,dict(heats,**{k:q}),0,1,0,10**9)
            used=r['heat'][k]['used_nj']; unused=q-used
            expected=min(m-liq,q//334) if q>=0 else -min(liq,(-q)//334)
            assert used==expected*334 and r['heat'][k]['unused_nj']==unused
            a=invert(m,334*liq+used,k); oracle(a)
            assert F(*a['liquid_ng'])==r['exchange']['after_ng'][l]
            assert r['heat_residual_nj']==0 and r['ocean_equivalent_change_ng']==0
            native.append(dict(owner=k,mass=m,initial_liquid=liq,heat=q,used=used,unused=unused,after=a))
    s=dict(base,land_ice=10,floating_ice=10)
    melt=step(s,dict(heats,land=3340,floating=3340),0,2,0,10**9)
    drain=step(melt['exchange']['after_ng'],heats,10,2,10**9,2*10**9)
    assert melt['ideal_depth_change_nm']==[0,1] and drain['ideal_depth_change_nm']==[5,1]
    bad=[(0,0,'land',0),(True,0,'land',0),(1,True,'land',0),(1,-43,'land',0),(1,419,'land',0),(1,0,'ocean',0),(1,0,'land',1),(1,0,'land',False)]
    for m,h,k,salt in bad:
        try:invert(m,h,k,salt_ng=salt)
        except Rejected:continue
        raise AssertionError('accepted invalid')
    return dict(rows=rows,native=native,ideal=[melt,drain],rejected=len(bad))

def cost():
    args=fixtures(); pairs=[]
    def batch(fast):return [invert(*a,fast=fast) for a in args]
    assert batch(True)==batch(False)
    for i in range(5):
        p={}
        for fast in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(100):batch(fast)
            p[str(fast)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratio=statistics.median(p['True']/p['False'] for p in pairs); wins=sum(p['True']<p['False'] for p in pairs)
    return dict(pairs_ns=pairs,median_ratio=ratio,faster_pairs=wins,adopted=ratio<=.90 and wins>=4,calls_per_side=100,queries_per_call=len(args))
if __name__=='__main__':print(json.dumps(cost() if len(sys.argv)>1 else science(),sort_keys=True,separators=(',',':')))
