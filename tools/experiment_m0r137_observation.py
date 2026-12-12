import json,random,statistics,sys,time
from src.m0 import digest
from src.observation_view_candidate import report

def fixture(rng,n=24):
    rows=[]
    for i in range(n):
        p=rng.randrange(-100,101);v=p+5+rng.randrange(-3,4)
        rows.append(dict(id=str(i),group='C' if i<n//2 else 'H',source='fixture-137',license='synthetic-fixture',split='calibration' if i<n//2 else 'holdout',cell=str(i),start=0,end=100,operator='interval-mean',value=None if i%7==0 else v,prediction=None if i%11==0 else p,bound=None if i%5==0 else 3,reason='absent' if i%7==0 else None))
    return dict(world='synthetic',datum='local-static-mm',unit='mm',records=rows)

def science():
    rng=random.Random(137);cases=[fixture(rng) for _ in range(200)]
    a=fixture(rng,4)
    for i,r in enumerate(a['records']):r.update(value=[0,4,0,7][i],prediction=[0,0,0,0][i],bound=3,reason=None)
    cases.append(a);out=[]
    for a in cases:
        v=report(a,digest(a),indexed=False);assert v==report(a,digest(a),indexed=True)
        cal=[r['value']-r['prediction'] for r in a['records'] if r['split']=='calibration' and r['value'] is not None and r['prediction'] is not None];d=len(cal);s=sum(cal)
        assert v['bias'][0]*d==s*v['bias'][1]
        nums=[];raw=[];checks=[]
        for row in v['rows']:
            r=row['record']
            if r['value'] is None or r['prediction'] is None:assert row['raw'] is None and row['corrected'] is None;continue
            x=r['value']-r['prediction'];assert row['raw']==[x,1]
            if r['split']=='calibration':assert row['corrected'] is None;continue
            y=x*d-s;nums.append(y);raw.append(x);n,q=row['corrected'];assert n*d==y*q
            if r['bound'] is not None:checks.append(abs(y)<=r['bound']*d);assert row['within_bound']==checks[-1]
        for k,values,den in [('raw',raw,1),('corrected',nums,d)]:
            assert v[k]['n']==len(values)
            for metric,top,bottom in [('mae',sum(map(abs,values)),len(values)*den),('mse',sum(x*x for x in values),len(values)*den**2)]:
                n,q=v[k][metric];assert n*bottom==top*q
        assert v['bound_checked']==len(checks) and v['within_bound']==sum(checks)
        out.append(v)
    return dict(cases=out)

def cost():
    a=fixture(random.Random(137),1500);pin=digest(a);assert report(a,pin,indexed=False)==report(a,pin,indexed=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(3):report(a,pin,indexed=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
