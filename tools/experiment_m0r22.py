"""Bounded exact mapping/ENU probe; raw measurements, not a full gate."""
import json, math, platform, statistics, time
from src.frame_mapping import ClockMapping, Segment, EarthLocal, Stamp, EPOCH
from tools.experiment_m0r07 import BASE,S


def experiment():
    mapping=ClockMapping('benchmark-v1',tuple(Segment(BASE+i*2000,BASE+i*2000+1000,i*4000,2,1) for i in range(256)))
    queries=[Stamp(EPOCH,BASE+((i*137)%256)*2000+(i*31)%1000) for i in range(4096)]
    def run(indexed):
        start=time.perf_counter_ns()
        out=[mapping.to_world(mapping.to_external(s,indexed=indexed),indexed=indexed) for s in queries]
        return (time.perf_counter_ns()-start)/1e6,out
    assert run(True)[1]==queries==run(False)[1]
    raw=[]
    for i in range(5):
        a,b=(run(False),run(True)) if i%2==0 else tuple(reversed((run(True),run(False))))
        assert a[1]==b[1]==queries
        raw.append({'linear_ms':a[0],'indexed_ms':b[0]})
    max_component=0.;max_distance=0.;max_orth=0.;count=0
    for lat,lon,h in ((0,0,0),(45,45,100),(89.999,179.999,0),(-89.999,-179.999,-100),(90,90,0),(-90,0,0),(0,180,100000)):
        g=EarthLocal(S,lat,lon,h)
        for i,r in enumerate(g.basis):
            for j,c in enumerate(g.basis):max_orth=max(max_orth,abs(math.fsum(x*y for x,y in zip(r,c))-int(i==j)))
        for v in ((.01,0,0),(0,.01,0),(0,0,.01),(123,-456,789),(99000,0,0),(100000,0,0)):
            p=g.to_ecef(v,S);back=g.to_enu(p,S);count+=1
            max_component=max(max_component,max(abs(x-y) for x,y in zip(back,v)))
            max_distance=max(max_distance,abs(math.dist(p,g.origin)-math.hypot(*v)))
    assert max_component<=1e-7 and max_distance<=1e-7 and max_orth<=1e-14
    return {'python':platform.python_version(),'platform':platform.platform(),'segments':256,'queries_per_pair':4096,'warm_pairs':raw,'median_ms':{k:statistics.median(x[k] for x in raw) for k in raw[0]},'local_roundtrips':count,'max_component_error_m':max_component,'max_distance_error_m':max_distance,'max_basis_orthogonality_error':max_orth,'scope':'same-host reference; mapping roundtrip only, no active runtime throughput or formal promotion'}
if __name__=='__main__': print(json.dumps(experiment(),indent=2))
