"""M208 matched creation + full replay + delivery, bounded synthetic workload."""
import gc, json, platform, statistics, tempfile, time, tracemalloc
from src.m0 import canonical, Rejected
from src.regional_delivery_candidate import render
from src.streaming_capture_candidate import capture_streaming
from tools.experiment_m0r193_scale import setup, group, unchanged, sha
from tools.experiment_m0r182_multidomain import oracle as stock_oracle

ARMS=('standard','joined','wire')

def run(n, arm, *, verify=False):
    if arm not in ARMS or n not in (4,8): raise ValueError('bounded workload')
    with tempfile.TemporaryDirectory() as root:
        start=time.perf_counter_ns()
        data=[setup(root,i) for i in range(n)]
        t1=time.perf_counter_ns()
        mem,(layout,pin,old,seq)=group(data,64)
        req=tuple((t,ids,rect,64,64) for t,ids,viewport,_,_ in seq
                  for rect in (viewport,[5100000,2000000,52200000,5123456],[-10,-20,1,1]))
        sources={d[6]:(d[3],capture_streaming(d[4],d[0],d[1],d[7],canonical_wire=arm=='wire')) for d in data}
        t2=time.perf_counter_ns()
        assert sources==old
        output=render(layout,pin,sources,req,mode='standard' if arm=='standard' else 'joined')
        t3=time.perf_counter_ns()
        unchanged(data)
        if verify:
            views,timeline=map(json.loads,output)
            for r,v,z in zip(req,views,timeline['frames'],strict=True):
                stock_oracle(data,mem,r[:3],v)
                assert z['tick']==v['tick'] and z['viewport_nm']==v['rect']
                assert [x[3] for x in z['pins']]==[x['state_pin'] for x in v['pins']]
            for bad in ('bad',):
                try: render(layout,bad,sources,req,mode='standard' if arm=='standard' else 'joined')
                except Rejected: pass
                else: raise AssertionError('bad pin accepted')
        t4=time.perf_counter_ns()
        return output,dict(setup=t1-start,replay_and_layout=t2-t1,render=t3-t2,verify=t4-t3)

def science():
    out=[]
    for n in (4,8):
        ref,_=run(n,'standard',verify=True)
        for arm in ARMS[1:]: assert run(n,arm,verify=True)[0]==ref
        out.append(dict(domains=n,commits=2*n,stages=14*n,views=9,output_sha256=list(map(sha,ref)),output_bytes=list(map(len,ref))))
    return out

def cost():
    results=[]
    for n in (4,8):
        ref=run(n,'standard')[0]
        pairs=[]; peaks={}
        for i in range(5):
            row={}
            for arm in (ARMS if i%2==0 else ARMS[::-1]):
                gc.collect(); start=time.perf_counter_ns(); out,parts=run(n,arm); elapsed=time.perf_counter_ns()-start
                assert out==ref; row[arm]=dict(total=elapsed,**parts); del out
            pairs.append(row)
        for arm in ARMS:
            gc.collect(); tracemalloc.start(); out,_=run(n,arm); peaks[arm]=tracemalloc.get_traced_memory()[1];tracemalloc.stop(); assert out==ref; del out
        comparisons={}
        for a,b in [('standard','joined'),('standard','wire'),('joined','wire')]:
            ratios=[p[b]['total']/p[a]['total'] for p in pairs]; med=statistics.median(ratios); wins=sum(r<1 for r in ratios)
            comparisons[a+'_'+b]=dict(ratio=med,wins=wins,screen=med<=.95 and wins>=4 and peaks[b]<=1.05*peaks[a])
        results.append(dict(domains=n,pairs_ns=pairs,peak_bytes=peaks,comparisons=comparisons,output_sha256=list(map(sha,ref))))
    return dict(results=results,python=platform.python_version(),platform=platform.platform())

def profile():
    # Disjoint outer calls within the setup stage; instrumentation not benchmark.
    from collections import Counter
    from contextlib import ExitStack
    from unittest.mock import patch
    from tools import experiment_m0r172_geometry as setup_module
    from src.physical_durable_candidate import World
    rows=[]
    for n in (4,8):
        reference=run(n,'joined')[0]; times=Counter(); calls=Counter()
        def wrap(label,fn):
            def call(*args,**kw):
                t=time.perf_counter_ns()
                try: return fn(*args,**kw)
                finally: times[label]+=time.perf_counter_ns()-t; calls[label]+=1
            return call
        with ExitStack() as stack:
            for obj,name in [(World,'execute'),(World,'checkpoint'),(setup_module,'independent_native'),(setup_module,'capture')]:
                stack.enter_context(patch.object(obj,name,wrap(name,getattr(obj,name))))
            out,parts=run(n,'joined')
        assert out==reference
        assert calls['execute']==calls['checkpoint']==calls['independent_native']==2*n and calls['capture']==n
        remainder=parts['setup']-sum(times.values()); assert remainder>=0
        rows.append(dict(domains=n,calls=dict(calls),setup_ns=parts['setup'],outer_ns=dict(times),other_setup_ns=remainder))
    return rows

if __name__=='__main__':
    import sys
    print(canonical(profile() if 'profile' in sys.argv else cost() if 'cost' in sys.argv else science()))
