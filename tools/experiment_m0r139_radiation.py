import json, random, statistics, sys, time
from decimal import Decimal, localcontext
from src.radiation_candidate import Column


def oracle(c, incident):
    with localcontext() as ctx:
        ctx.prec = 60
        D = Decimal.from_float
        depths = tuple(map(D, c.depths))
        prefix = [Decimal(0)]
        for t in depths: prefix.append(prefix[-1]+t)
        e = D(float(incident))
        down = [e*(-t).exp() for t in prefix]
        reflected = down[-1]*D(c.albedo)
        up = [reflected*(t-prefix[-1]).exp() for t in prefix]
        return (tuple(float(a-b) for a,b in zip(down,down[1:])),
                tuple(float(b-a) for a,b in zip(up,up[1:])),
                float(down[-1]-reflected), float(up[0]))


def science():
    rng = random.Random(139)
    cases = [(Column((), .25),100), (Column((0,0),1),100), (Column((100,),1),100), (Column((1,2),.5),0)]
    cases += [(Column(tuple(rng.choice((0, 1e-12, 100, rng.random()*3)) for _ in range(rng.randrange(1,17))),rng.random()),rng.random()*1e12) for _ in range(200)]
    rows=[]
    for c,e in cases:
        got=c.solve(e); ref=oracle(c,e)
        flat=(*got[0],*got[1],got[2],got[3]); target=(*ref[0],*ref[1],ref[2],ref[3])
        error=max(abs(a-b) for a,b in zip(flat,target))/max(1,e)
        closure=abs(got[4])/max(1,e)
        assert min(flat)>=0 and max(error,closure)<=1e-12 and c.prepare().solve(e)==got
        rows.append(dict(depths=c.depths,albedo=c.albedo,incident=e,got=got,reference=ref,error=error,closure=closure))
    return dict(rows=rows,cases=len(rows),layers=sum(len(c.depths) for c,e in cases),max_error=max(r['error'] for r in rows),max_closure=max(r['closure'] for r in rows))


def cost():
    c=Column(tuple(i/64 for i in range(64)),.7); inputs=list(range(128)); expected=[c.solve(e) for e in inputs]; pairs=[]
    for i in range(5):
        pair={}
        for cache in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(20):
                p=c.prepare() if cache else c
                assert [p.solve(e) for e in inputs]==expected
            pair[str(cache)]=time.perf_counter_ns()-start
        pairs.append(pair)
    ratios=[p['True']/p['False'] for p in pairs]
    return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),calls_per_side=2560,adopt_repeated=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)


if __name__=='__main__':
    print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
