"""Local warm paired cost diagnostic, not a formal performance gate."""
import json,platform,statistics,time
from src.mixed_exchange_candidate import run
from tools.experiment_m0r89_exchange import initial,MASKS

def benchmark():
    fixtures=[(m,initial(m,k)) for m in MASKS.values() for k in ('rest','pulse','dam','dry')]
    def sample(cached):
        start=time.perf_counter_ns(); out=[run(6,6,500,m,u,.12,cached=cached)[:4] for m,u in fixtures]
        return time.perf_counter_ns()-start,out
    assert sample(True)[1]==sample(False)[1]
    pairs=[]
    for k in range(5):
        if k%2: a,b=sample(True),sample(False)
        else: b,a=sample(False),sample(True)
        assert a[1]==b[1]
        pairs.append({'cached_ns':a[0],'rebuild_ns':b[0]})
    return {'scope':'local warm 16 fixtures including history generation; no I/O, no formal performance admission','python':platform.python_version(),'platform':platform.platform(),'processor':platform.processor() or 'unknown','clock':'perf_counter_ns','pairs':pairs,'median_cached_ns':statistics.median(x['cached_ns'] for x in pairs),'median_rebuild_ns':statistics.median(x['rebuild_ns'] for x in pairs),'all_outputs_equal':True,'peak_rss':'NOT_RUN'}
if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True,indent=2))
