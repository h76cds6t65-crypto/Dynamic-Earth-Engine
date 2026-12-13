import argparse,gc,json,statistics,time,tracemalloc
from tools.audit_m0r238_selected import audit,load_records

def run(folder,cost=False):
    rows=load_records(folder); expected=audit(rows);assert expected==audit(rows,indexed=True)
    if not cost:return expected
    # Repeat the same actual log snapshot, with all validation and output maps.
    def workload(indexed):
        for _ in range(100):
            got=audit(rows,indexed=indexed)
        return got
    pairs=[]
    for i in range(5):
        r={}
        for mode in (False,True) if i%2==0 else (True,False):
            gc.collect();t=time.perf_counter_ns();out=workload(mode);r['indexed' if mode else 'reference']=time.perf_counter_ns()-t;assert out==expected
        pairs.append(r)
    peaks={}
    for mode in False,True:
        gc.collect();tracemalloc.start();out=workload(mode);peaks['indexed' if mode else 'reference']=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert out==expected
    ratios=[p['indexed']/p['reference'] for p in pairs];med=statistics.median(ratios);wins=sum(r<1 for r in ratios)
    return dict(pairs_ns=pairs,peak_bytes=peaks,median_ratio=med,wins=wins,screen=med<=.95 and wins>=4 and peaks['indexed']<=1.05*peaks['reference'],workload='100 repeated full audits of same 16 actual logs per call')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('--cost',action='store_true');a=p.parse_args();print(json.dumps(run(a.folder,a.cost),sort_keys=True))
