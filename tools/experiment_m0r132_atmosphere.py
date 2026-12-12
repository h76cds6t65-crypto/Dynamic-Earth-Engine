import json,random,statistics,sys,time
from decimal import Decimal as D, localcontext
from src.atmosphere_column_candidate import column


def reference(a):
    p,t,r,g,z=a
    with localcontext() as c:
        c.prec=60
        p,t,r,g=map(D,(p,t,r,g)); z=list(map(D,z)); k=g/(r*t)
        q=[p*(-x*k).exp() for x in z]
        return [list(map(float,q)),[float(v/(r*t)) for v in q],[float((x-y)/g) for x,y in zip(q,q[1:])],float(q[-1]/g)]


def science():
    rng=random.Random(132); out=[]; maxima=[0.0]*4
    cases=[(101325,288,287.05,9.81,[0,1e-6,1,1000,5000,10000]),(0,288,287.05,9.81,[0,100,1000])]
    for _ in range(200):
        p=rng.uniform(1,1e7);t=rng.uniform(100,1000);r=rng.uniform(100,5000);g=rng.uniform(.1,30);top=min(100000,49*r*t/g)
        cases.append((p,t,r,g,[0]+sorted(rng.uniform(1e-6,top) for _ in range(12))))
    for a in cases:
        v=column(*a,cached=False);assert v==column(*a,cached=True)
        ref=reference(a)
        for i,(actual,expected) in enumerate(zip([v['pressure_pa'],v['density_kg_m3'],v['layer_mass_kg_m2'],[v['remaining_mass_kg_m2']]],[*ref[:3],[ref[3]]])):
            for x,y in zip(actual,expected):
                error=abs(x-y)/abs(y) if y else abs(x-y)
                maxima[i]=max(maxima[i],error);assert error<=1e-12,(i,x,y,error)
        assert abs(v['weight_residual_pa'])<=1e-12*a[0]
        assert all(x>=y>=0 for x,y in zip(v['pressure_pa'],v['pressure_pa'][1:]))
        out.append(v)
    return dict(columns=out,max_relative_error=maxima)


def cost():
    a=(101325,288,287.05,9.81,list(range(0,12900,100)));assert column(*a,cached=False)==column(*a,cached=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(200):column(*a,cached=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
