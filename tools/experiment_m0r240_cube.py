import argparse,json,time,tracemalloc,statistics,hashlib
from collections import Counter,defaultdict,deque
from src import cube_topology_candidate as c

def science():
    out=[]
    for n in (1,2,3,4,7,16,32):
        cs=list(c.cells(n));tab=c.direct(n);assert tab==c.oracle(n); rows=dict(zip(cs,tab))
        verts=Counter(v for q in cs for v in c.vertices(n,q));edges=set(); cross=0
        for q,row in rows.items():
            assert c.locate(n,c.center(n,q))==q
            for s,(p,t) in enumerate(row):
                assert rows[p][t]==(q,s)
                a,b=c.edge_pairs(n,q)[s];assert c.edge_pairs(n,p)[t]==(b,a)
                edges.add(tuple(sorted((a,b))));cross+=q[0]!=p[0]
        assert len(verts)==6*n*n+2 and len(edges)==12*n*n and len(cs)==6*n*n
        assert Counter(verts.values())==Counter({3:8,4:len(verts)-8})
        assert len(verts)-len(edges)+len(cs)==2 and cross==24*n
        seen={cs[0]}; queue=deque(seen)
        while queue:
            for p,t in rows[queue.popleft()]:
                if p not in seen:seen.add(p);queue.append(p)
        assert len(seen)==len(cs)
        # Independent cross-level check, including exact vertex ray identity.
        fine=dict(zip(c.cells(2*n),c.direct(2*n)));counts=Counter()
        for q,row in fine.items():
            f,i,j=q;parent=(f,i//2,j//2)
            for s,(p,t) in enumerate(row):
                gp=(p[0],p[1]//2,p[2]//2)
                if gp!=parent:
                    assert rows[parent][s]==(gp,t);counts[parent,s]+=1
        assert len(counts)==4*len(cs) and set(counts.values())=={2}
        for f in range(6):
            for i in range(n+1):
                for j in range(n+1):assert c.ray_key(c.point(n,f,i,j))==c.ray_key(c.point(2*n,f,2*i,2*j))
        out.append(dict(n=n,cells=len(cs),vertices=len(verts),edges=len(edges),euler=2,directed_checks=4*len(cs),cross_face=cross,child_directed_checks=4*len(fine),parent_edges=len(counts),center_roundtrips=len(cs),vertex_level_checks=6*(n+1)**2,table_sha256=hashlib.sha256(repr(tab).encode()).hexdigest()))
    return out

def cost():
    n=32; assert c.oracle(n)==c.direct(n); pairs=[]
    for i in range(5):
        durations={}; outputs={}
        for name,fn in ([('oracle',c.oracle),('direct',c.direct)] if i%2==0 else [('direct',c.direct),('oracle',c.oracle)]):
            t=time.perf_counter_ns(); outputs[name]=fn(n);durations[name]=time.perf_counter_ns()-t
        assert outputs['oracle']==outputs['direct'];pairs.append(durations)
    peaks={}
    for name,fn in [('oracle',c.oracle),('direct',c.direct)]:
        tracemalloc.start(); out=fn(n);peaks[name]=tracemalloc.get_traced_memory()[1];tracemalloc.stop();del out
    ratios=[p['direct']/p['oracle'] for p in pairs];return dict(n=n,pairs=pairs,median_ratio=statistics.median(ratios),wins=sum(x<1 for x in ratios),peaks=peaks)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cost',action='store_true');a=p.parse_args();print(json.dumps(cost() if a.cost else science(),sort_keys=True))
