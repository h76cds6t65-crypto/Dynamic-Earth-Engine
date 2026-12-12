import json,math,random,statistics,sys,time
from src.spherical_support_candidate import project

B=dict(world='synthetic',frame='synthetic-body-fixed',datum='nominal-sphere-6371000m',version=1,tick_ns=0)

def oracle(rect):
    s,n,w,d=rect;out={}
    for r in range(90):
        a,b=max(s,r*2000-90000),min(n,r*2000-88000)
        if a>=b:continue
        for c in range(180):
            x=c*2000-180000
            width=sum(max(0,min(w+d,x+2000+k)-max(w,x+k)) for k in (0,360000))
            if width:out[r*180+c]=6371000**2*math.radians(width/1000)*(math.sin(math.radians(b/1000))-math.sin(math.radians(a/1000)))
    return out

def science():
    rng=random.Random(135);stocks={i:rng.randrange(1000000) for i in range(16200) if i%3};stocks[0]=0
    cases=[(-1000,1000,179500,1000),(89000,90000,-180000,360000),(-90000,-89000,179000,2000),(-90000,90000,-180000,360000),(100,200,100,200)]
    for _ in range(100):
        s=rng.randrange(-90000,89999);cases.append((s,min(90000,s+rng.randrange(1,10001)),rng.randrange(-180000,180000),rng.randrange(1,10001)))
    out=[];err=closure=0.0;allocation_error=0
    for rect in cases:
        v=project(B,rect,stocks,indexed=False);assert v==project(B,rect,stocks,indexed=True);ref=oracle(rect)
        assert [r['cell'] for r in v['rows']]==list(ref)
        for r in v['rows']:
            a=ref[r['cell']];err=max(err,abs(r['area_m2']-a)/a)
            if r['source_ng'] is None:assert r['allocated_ng'] is None and r['remainder_ng'] is None
            else:
                assert r['allocated_ng']+r['remainder_ng']==r['source_ng'] and 0<=r['allocated_ng']<=r['source_ng']
                y=r['cell']//180*2000-90000;full=6371000**2*math.radians(2)*(math.sin(math.radians((y+2000)/1000))-math.sin(math.radians(y/1000)))
                expected=math.floor(r['source_ng']*min(1,a/full));allocation_error=max(allocation_error,abs(r['allocated_ng']-expected))
                if r['area_m2']==r['cell_area_m2']:assert r['allocated_ng']==r['source_ng']
        closure=max(closure,abs(v['known_area_m2']+v['unknown_area_m2']-v['query_area_m2'])/v['query_area_m2'])
        out.append(v)
    assert max(err,closure)<=1e-10 and allocation_error<=1,(err,closure,allocation_error)
    return dict(cases=out,max_area_relative_error=err,max_coverage_relative_residual=closure,max_allocation_reference_difference_ng=allocation_error)

def cost():
    rect=(89000,90000,179000,4000);stocks={i:i for i in range(16000,16200)};assert project(B,rect,stocks,indexed=False)==project(B,rect,stocks,indexed=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(20):project(B,rect,stocks,indexed=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
