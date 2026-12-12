import json,random,statistics,time,sys
from src.semantic_registry_candidate import Field,compile_plan

S=('water','ng','fixture-water','world','frame','cell','clock')
def fixture(n,rng):
    fields=tuple(Field(str(i),'stock','HYD',str(i),S) for i in range(n))
    jobs=tuple(dict(id=str(i),owner='HYD',version=0,mode='interval',time=(0,1),reads=(),writes=((str(i),S),),after=tuple(str(d) for d in range(i) if rng.random()<.08)) for i in range(n))
    return fields,jobs,0,0,1

def oracle(jobs):
    done=[];pending={j['id']:set(j['after']) for j in jobs}
    while pending:
        wave=sorted(k for k,v in pending.items() if not v-set(done));assert wave
        for k in wave:del pending[k]
        done+=wave
    return tuple(done)

def science():
    rng=random.Random(149);rows=[]
    for i in range(200):
        a=fixture(rng.randrange(1,33),rng);got=compile_plan(*a);assert got==compile_plan(*a,indexed=False)==oracle(a[1]);rows.append(dict(jobs=a[1],order=got))
    tiny=[];edges=[(a,b) for b in range(4) for a in range(b)]
    for mask in range(64):
        a=list(fixture(4,rng));a[1]=tuple(dict(j,after=tuple(str(x) for i,(x,y) in enumerate(edges) if y==int(j['id']) and mask&(1<<i))) for j in a[1]);got=compile_plan(*a);assert got==compile_plan(*a,indexed=False)==oracle(a[1]);tiny.append(got)
    return dict(cases=len(rows),jobs=sum(len(r['jobs']) for r in rows),tiny_graphs=len(tiny),tiny_orders=tiny,rows=rows)

def cost():
    a=fixture(180,random.Random(150));ref=compile_plan(*a,indexed=False);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(10):assert compile_plan(*a,indexed=mode)==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(x<1 for x in ratios),adopt=statistics.median(ratios)<=.95 and sum(x<1 for x in ratios)>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
