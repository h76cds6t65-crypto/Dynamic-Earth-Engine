import json,time,tracemalloc,statistics
from src import spatial
from src.e002_e003_spill_index import compile_index

def run():
    f=spatial.fixture(4);e=f['elevation'];g=spatial.geometry(f['rows'],f['cols'],f['side_mm']);levels=range(-1000,5001,50)
    def old():return [spatial.ocean_mask(e,l,g) for l in levels]
    def new():
        index=compile_index(e,g);return [index.mask(l) for l in levels]
    expected=old();assert new()==expected
    pairs=[]
    for i in range(5):
        t={}
        for name,fn in ((('old',old),('new',new)) if i%2==0 else (('new',new),('old',old))):
            start=time.perf_counter_ns();out=fn();t[name]=time.perf_counter_ns()-start;assert out==expected
        pairs.append(t)
    peaks=[]
    for fn in (old,new):
        tracemalloc.start();out=fn();peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert out==expected
    return dict(levels=len(levels),cells=len(e),pairs=pairs,median_ratio=statistics.median(p['new']/p['old'] for p in pairs),wins=sum(p['new']<p['old'] for p in pairs),peaks=peaks,exact=True)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
