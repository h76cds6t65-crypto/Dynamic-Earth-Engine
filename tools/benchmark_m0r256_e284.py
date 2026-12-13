import json,time,statistics,tracemalloc,tempfile
from pathlib import Path
from fractions import Fraction as F
from contextlib import closing
from src import m0_v19 as n
from src.e284_native_frame import bind,compile_route

def main():
    with tempfile.TemporaryDirectory() as td,closing(n.World(Path(td)/'w.db')) as w:
        b=bind(w);g=b.graph;s=b.stamp
        # Balanced forward and inverse pairs; exact rational values, no memo of query results.
        inputs=[((F(i,100),i%7,-i%11),(i%5,F(i,3),0)) for i in range(300)]
        queries=[('desk','root',p,v) for p,v in inputs]+[('root','desk',*g.transform('desk','root',p,v,s)) for p,v in inputs]
        def run(opt):
            if opt:
                a={k:compile_route(g,*k,s) for k in [('desk','root'),('root','desk')]}
                return [a[x,y].apply(p,v,s) for x,y,p,v in queries]
            return [g.transform(x,y,p,v,s) for x,y,p,v in queries]
        reference=run(False);assert run(True)==reference
        pairs=[]
        for i in range(5):
            times={}
            for opt in (False,True) if i%2==0 else (True,False):
                t=time.perf_counter_ns();r=run(opt);times[opt]=time.perf_counter_ns()-t;assert r==reference
            pairs.append([times[False],times[True]])
        peaks=[]
        for opt in (False,True):
            tracemalloc.start();r=run(opt);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert r==reference;peaks.append(peak)
        print(json.dumps(dict(requests=len(queries),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks,exact=True,scope='candidate two-route compilation including setup; not installed'),indent=2))
if __name__=='__main__':main()
