import json,random,statistics,time,sys
from src.m0 import digest
from src.subsurface_view_candidate import binding
from src.resource_overlay_candidate import project
from tools.experiment_m0r125_subsurface import fixture,historical


def make(rng,n=None):
    f,p,_,_=fixture(rng,n,n);rows=[]
    for c in f['cells']:
        if rng.randrange(4)==0:continue
        total=rng.randrange(100);rec=rng.randrange(total+1);survey=rng.choice([None,0,rng.randrange(rec+1)])
        rows.append(dict(cell=c,band_mm=[-1000,0],rock='synthetic-rock',soil='synthetic-soil',stock=dict(total=total,recoverable=rec,surveyed=survey),right=rng.choice(['granted','denied','unknown'])))
    e=dict(binding=binding(f),frame_pin=p,rows=rows);return f,p,e,digest(e),list(f['cells'])


def science():
    rng=random.Random(145);rows=[]
    for name,f,p in historical():
        a=(f,p,None,None,list(f['cells']));r=project(*a);assert r==project(*a,indexed=False)
        assert all(x['surveyed_ng'] is None and x['band_mm'] is None for x in r['rows']);rows.append(dict(kind=name,result=r))
    for _ in range(200):
        a=make(rng);r=project(*a);assert r==project(*a,indexed=False)
        for x in r['rows']:
            q=next((q for q in a[2]['rows'] if q['cell']==x['cell']),None);v=None if q is None else q['stock']['surveyed'];assert x['surveyed_ng']==(None if v is None else 100*v)
            assert x['right']==('unknown' if q is None else q['right'])
            assert x['availability']==('unknown' if v is None else 'surveyed_zero' if v==0 else 'surveyed_positive')
        rows.append(dict(kind='fixture',inputs=a,result=r))
    counts={k:sum(x['availability']==k for r in rows for x in r['result']['rows']) for k in ('unknown','surveyed_zero','surveyed_positive')}
    return dict(cases=len(rows),counts=counts,rows=rows)


def cost():
    a=make(random.Random(146),40);ref=project(*a,indexed=False);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert project(*a,indexed=mode)==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
