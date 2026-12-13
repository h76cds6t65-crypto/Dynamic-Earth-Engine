"""M208 matched creation + full replay + delivery, bounded synthetic workload."""
import gc, json, platform, statistics, tempfile, time, tracemalloc
from src.m0 import canonical, Rejected
from src.regional_delivery_candidate import render
from src.streaming_capture_candidate import capture_streaming
from tools.experiment_m0r193_scale import unchanged, sha
from tools.experiment_m0r172_geometry import fixture, independent_native, wf, bf, dump
from tools.experiment_m0r164_biomass import independent_totals
from src.physical_durable_candidate import World, command, clock
from src.committed_map_candidate import capture
from src.synthetic_geometry_candidate import declare
from src.multi_domain_geometry_candidate import layout
from src.m0 import digest
from pathlib import Path
from contextlib import closing
from tools.experiment_m0r182_multidomain import oracle as stock_oracle

ARMS=('standard','joined','wire')
CASES=((4,2),(4,8),(8,8))

def setup(root,i,n):
    c,s,df,g=fixture(i);decl=declare(c,s,g);path=Path(root)/f'new{i}.db';cur=s;states=[s]
    with closing(World(path,c,s)) as w:
        identity=w.identity;w.checkpoint()
        for j in range(n+1):
            kind='water' if j<n else 'biomass'
            f=wf(c,cur,df,q=100 if i>=2 and j==0 else 0,x=50 if i==2 and j==0 else 0,a=50 if i==2 and j==0 else 0,b=-20 if i==2 and j==0 else 0) if kind=='water' else bf(c,cur,df)
            if kind=='biomass' and i%2:f['growth']={k:dict(request=0,capacity=10) for k in f['growth']}
            r=json.loads(w.execute(command(w,cur,j,str(j),kind,f)))['native'];independent_native(c,cur,f,r);cur=r['state'];states.append(cur)
            assert independent_totals(cur['state'])==independent_totals(s['state'])
            if j in (n//2-1,n):w.checkpoint()
        rows=dump(w);head=digest(cur)
    before=path.read_bytes();cap=capture(path,c,s,head)
    return c,s,g,decl,path,rows,identity,head,cap,states,before

def group(data,size,n):
    mem=[];sources={}
    for i,d in enumerate(data):
        x,y,w,h=d[2]['rect'];ident=d[6]
        mem.append(dict(identity=ident,domain=json.loads(d[3].payload)['domain'],declaration_pin=d[3].pin,capture_pin=d[8].pin,head=d[7],offset_nm=[i%8*w-x,i//8*h-y,i*1000]));sources[ident]=d[3],d[8]
    l=layout('m182-m218-scale',mem);rect=[-1,-1,min(8,len(data))*w+3,((len(data)+7)//8)*h+3];req=[]
    for seq in (0,n//2,n+1):
        tick=clock(data[0][9][seq])[1];assert all(clock(d[9][seq])[1]==tick for d in data)
        req.append((tick,dict.fromkeys(sources,seq),rect.copy(),size,size))
    return mem,(l,l.pin,sources,tuple(req))

def signature(result):
    out,ev=result;return dict(output=list(map(sha,out)),history=[[sha(a),sha(b)] for a,b in ev])

def run(n, length, arm, *, verify=True):
    if arm not in ARMS or (n,length) not in CASES: raise ValueError('bounded workload')
    with tempfile.TemporaryDirectory() as root:
        start=time.perf_counter_ns()
        data=[setup(root,i,length) for i in range(n)]
        t1=time.perf_counter_ns()
        mem,(layout,pin,old,seq)=group(data,64,length)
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
        return (output,tuple((canonical(d[5]),d[8].payload) for d in data)),dict(setup=t1-start,replay_and_layout=t2-t1,render=t3-t2,verify=t4-t3)

def science():
    out=[]
    for n,length in CASES:
        ref,_=run(n,length,'standard',verify=True)
        for arm in ARMS[1:]: assert run(n,length,arm,verify=True)[0]==ref
        out.append(dict(domains=n,water_per_domain=length,commits=(length+1)*n,stages=(6*length+8)*n,views=9,signature=signature(ref)))
    return out

def cost(cases=CASES, *, trace=True):
    results=[]
    for n,length in cases:
        ref=run(n,length,'standard')[0]
        pairs=[]; peaks={}
        for i in range(5):
            row={}
            for arm in (ARMS if i%2==0 else ARMS[::-1]):
                gc.collect(); start=time.perf_counter_ns(); out,parts=run(n,length,arm); elapsed=time.perf_counter_ns()-start
                assert out==ref; row[arm]=dict(total=elapsed,**parts); del out
            pairs.append(row)
        for arm in (ARMS if trace else ()):
            gc.collect(); tracemalloc.start(); out,_=run(n,length,arm); peaks[arm]=tracemalloc.get_traced_memory()[1];tracemalloc.stop(); assert out==ref; del out
        comparisons={}
        for a,b in [('standard','joined'),('standard','wire'),('joined','wire')]:
            ratios=[p[b]['total']/p[a]['total'] for p in pairs]; med=statistics.median(ratios); wins=sum(r<1 for r in ratios)
            comparisons[a+'_'+b]=dict(ratio=med,wins=wins,screen=med<=.95 and wins>=4 and trace and peaks[b]<=1.05*peaks[a])
        results.append(dict(domains=n,water_per_domain=length,pairs_ns=pairs,peak_bytes=peaks,comparisons=comparisons,signature=signature(ref)))
    return dict(results=results,python=platform.python_version(),platform=platform.platform())


if __name__=="__main__":
    import sys
    if not __debug__:raise SystemExit("assertions required")
    print(canonical(cost(((int(sys.argv[2]),int(sys.argv[3])),),trace="time-only" not in sys.argv) if len(sys.argv)>3 and sys.argv[1]=="cost" else cost() if "cost" in sys.argv else science()))
