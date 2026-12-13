"""Original E088 fixture through existing schema19 and allocator; local criterion only."""
import json, tempfile, pathlib, random, statistics, time, tracemalloc, sys
from fractions import Fraction
from src import m0_v19 as r, owner_contract as owner, coupling as c, road_villages as v, core_recovery_audit as audit
from src.m0 import Rejected, digest
from tools.experiment_m0r02 import boundary, submissions
T=250_000_000
STOCK=100_000_000
DEMAND={'internal':70_000_000,'external':60_000_000}

def oracle(d,cap):
    total=sum(d.values()); cap=min(total,cap)
    if not total:return dict.fromkeys(d,0)
    q={k:Fraction(cap*d[k],total) for k in d}; a={k:int(x) for k,x in q.items()}
    for k in sorted(d,key=lambda k:(-(q[k]-a[k]),k))[:cap-sum(a.values())]:a[k]+=1
    return a

def fast_two(d,cap):
    # Optional diagnostic only, two nonnegative integer claims, lexicographic tie.
    a,b=d; x,y=d[a],d[b]; total=x+y; cap=min(total,cap)
    if not total:return {a:0,b:0}
    q,rem=divmod(cap*x,total); p=cap-q
    if rem and (rem*2>total or (rem*2==total and a<b)):q+=1;p-=1
    return {a:q,b:p}

def claims(shares):
    i,e=shares['internal'],shares['external']
    first=c.proposal('internal','HYD',[c.read('water','A',STOCK),c.read('water','B',30000)],[c.write('water','A'),c.write('water','B')],c.flow('water','HYD','g',r.FRAME,'A','B',4*i))
    second=c.proposal('external','HYD',[c.read('water','A',STOCK-i)],[c.write('water','A')],c.flow('water','HYD','g',r.FRAME,'A','',4*e,'output'),after=['internal'])
    return submissions(first,second,start=T,end=2*T,version=1)

def run_world(path,reverse=False):
    w=r.World(path)
    try:
        deposit=STOCK-70000
        owner.execute(w,'seed-100t',0,0,T,submissions(boundary('seed','input','A',70000,4*deposit)),1)
        assert w.verify()['stock']['water']=={'A':STOCK,'B':30000}
        before=audit.snapshot(w)
        try:owner.execute(w,'overcommit',1,T,2*T,claims(DEMAND),1)
        except Rejected as exc:rejection=str(exc)
        else:raise AssertionError('overcommit accepted')
        assert 'exceeds unreserved inventory' in rejection and before==audit.snapshot(w)
        shares=v.allocate(DEMAND,STOCK); assert shares==oracle(DEMAND,STOCK)
        ps=claims(shares); ps=ps[::-1] if reverse else ps
        receipt=owner.execute(w,'allocate',1,T,2*T,ps,1)
        s=w.verify(); expected={'A':0,'B':30000+shares['internal']}
        assert s['stock']['water']==expected and s['boundary']['water']=={'in':deposit,'out':shares['external']}
        assert all(0<=shares[k]<=DEMAND[k] for k in shares) and sum(shares.values())==STOCK
        residual=sum(expected.values())+s['boundary']['water']['out']-s['boundary']['water']['in']-100000
        assert residual==0
        effects={e['proposal_id']:e for e in receipt['effects'] if 'proposal_id' in e}
        assert effects['internal']['delta']=={'A':-shares['internal'],'B':shares['internal']} and effects['external']['delta']=={'A':-shares['external']}
        w.checkpoint(); snapshot=audit.snapshot(w); assert owner.execute(w,'allocate',1,T,2*T,ps,1)==receipt and audit.snapshot(w)==snapshot
        fingerprint=audit.fingerprints(w)
    finally:w.close()
    w=r.World(path)
    try:assert audit.snapshot(w)==snapshot and audit.fingerprints(w)==fingerprint
    finally:w.close()
    return dict(stock_g=STOCK,demand_g=DEMAND,allocation_g=shares,unserved_g={k:DEMAND[k]-shares[k] for k in shares},after_g=expected,boundary_g=s['boundary']['water'],residual_g=residual,rejection=rejection,receipt=receipt,full_state_fingerprints=fingerprint,retry_equal=True,reopen_equal=True)

def fixtures():
    rng=random.Random(247)
    cases=[(DEMAND,STOCK),({'a':0,'b':0},0),({'b':1,'a':1},1),({'a':1,'b':1},4),({'a':0,'b':3},2)]
    for i in range(1000):
        x,y=rng.randrange(150_000_001),rng.randrange(150_000_001)
        d={'a':x,'b':y} if i%2 else {'b':y,'a':x}; cases.append((d,rng.randrange(200_000_001)))
    return cases

def science():
    with tempfile.TemporaryDirectory() as root:
        a=run_world(pathlib.Path(root)/'a.db'); b=run_world(pathlib.Path(root)/'b.db',True)
    assert a==b
    for d,cap in fixtures():
        x=v.allocate(d,cap); assert x==oracle(d,cap)==fast_two(d,cap)
        assert sum(x.values())==min(cap,sum(d.values())) and all(0<=x[k]<=d[k] for k in x)
    return dict(id='E088',original_condition='100 噸庫存對 130 噸需求，分配總量不超庫存',local_result='PASS',formal='NOT_RUN',scope='abstract native HYD ledger; no independent acceptance owner or host, ecology kinetics not tested',worlds=2,accepted_commits=4,overcommit_rejections=2,retries=2,reopens=2,allocation_reference_cases=len(fixtures()),fixture=a)

def cost():
    cases=fixtures(); baseline=lambda:[v.allocate(d,c) for d,c in cases]; candidate=lambda:[fast_two(d,c) for d,c in cases]
    assert baseline()==candidate(); pairs=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            fn=candidate if mode else baseline; t=time.perf_counter_ns();out=fn();row[str(mode)]=time.perf_counter_ns()-t;assert out==baseline()
        pairs.append(row)
    peaks=[]
    for fn in (baseline,candidate):
        tracemalloc.start();out=fn();peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert out==baseline()
    ratios=[p['True']/p['False'] for p in pairs]; med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.90 and wins>=4 and peaks[1]<=1.10*peaks[0],scope='optional two-claim arithmetic only; no native change')

if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,indent=2,ensure_ascii=False))
