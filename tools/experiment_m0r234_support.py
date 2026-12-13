import json,random,tracemalloc
from math import fsum,isclose
from statistics import median
from time import perf_counter
from src.ellipsoid_area_candidate import area
from src.support_rollup_candidate import initial,edit


def oracle(key,values):
    r,c=key
    known=[];unknown=[];products=[]
    for i,v in enumerate(values):
        y=-90000000+r*10000000+(i//5)*2000000
        x=-180000000+c*10000000+(i%5)*2000000
        a=area(y,y+2000000,x,2000000)
        if v is None:unknown.append(a)
        else:known.append(a);products.append(a*v)
    k=fsum(known);u=fsum(unknown);p=fsum(products)
    return k,u,p,p/k if k else None


def fixtures(full=False):
    rng=random.Random(234)
    keys=[(r,c) for r in (range(18) if full else (0,1,8,9,16,17)) for c in (range(36) if full else (0,1,17,18,34,35))]
    rows=[(k,tuple(rng.choice((None,0,-100,100,1234)) for _ in range(25))) for k in keys]
    rows[0]=(keys[0],(None,)*25);rows[1]=(keys[1],(0,)*25)
    rows[2]=(keys[2],(100,-100)+(0,)*23)
    cur={k:list(v) for k,v in rows};plans=[]
    for t in range(12):
        changes=[]
        if t==0:changes=[(keys[2],0,-100),(keys[2],1,100)]
        elif t==1:changes=[(keys[0],0,0),(keys[-1],24,777 if cur[keys[-1]][24]!=777 else 778)]
        else:
            for k in rng.sample(keys,3):
                i=rng.randrange(25);v=555 if cur[k][i]!=555 else None;changes.append((k,i,v))
        for k,i,v in changes:cur[k][i]=v
        plans.append(tuple(changes))
    return tuple(rows),tuple(plans)


def science():
    rows,plans=fixtures();base=fast=initial(rows);oracle_checks=invalidations=reused=zero=unknown=0;versions={k:0 for k,_ in rows};expected_values=dict(rows)
    assert base.rows[0][3][3] is None and base.rows[1][3][3]==0
    for n,changes in enumerate(plans):
        prior=fast;changed={k for k,_,_ in changes}
        for k,i,v in changes:
            vals=list(expected_values[k]);vals[i]=v;expected_values[k]=tuple(vals)
        for k in changed:versions[k]+=1
        base=edit(base,n,changes);fast=edit(fast,n,changes,incremental=True)
        assert base==fast and fast.revision==n+1
        for old,row in zip(prior.rows,fast.rows):
            k,version,values,summary=row
            assert values==expected_values[k] and version==versions[k]
            ref=oracle(k,values)
            for i,(a,b) in enumerate(zip(summary,ref)):
                assert (a is b if a is None or b is None else isclose(a,b,rel_tol=1e-12,abs_tol=1e-9 if i==3 else 1e-6))
            assert isclose(summary[0]+summary[1],area((-90+10*k[0])*1000000,(-80+10*k[0])*1000000,(-180+10*k[1])*1000000,10000000),rel_tol=1e-12)
            oracle_checks+=1;zero+=summary[3]==0;unknown+=summary[3] is None
            if k in changed:assert row[1]==old[1]+1;invalidations+=1
            else:assert row is old;reused+=1
        if n==0:assert fast.rows[2][3]==prior.rows[2][3] and fast.rows[2][1]!=prior.rows[2][1]
    k,v=fast.rows[0][0],fast.rows[0][2][0]
    bad=[(0,((k,0,1),)),(12,(((2,2),0,1),)),(12,((k,0,1),(k,0,2))),(12,((k,25,1),)),(12,((k,0,True),)),(12,((k,0,v),)),(12,())]
    for rev,changes in bad:
        for mode in (False,True):
            try:edit(fast,rev,changes,incremental=mode)
            except ValueError:pass
            else:raise AssertionError('invalid accepted')
    return dict(parents=len(rows),transitions=len(plans),oracle_checks=oracle_checks,invalidations=invalidations,reused=reused,known_zero=zero,all_unknown=unknown,rejections=2*len(bad),same_summary_changed_version=True)


def cost():
    rows,plans=fixtures(True);start=initial(rows)
    def work(mode):
        h=start;out=[]
        for i,p in enumerate(plans):h=edit(h,i,p,incremental=mode);out.append(h)
        return tuple(out)
    assert work(False)==work(True)
    pairs=[]
    for i in range(5):
        t={}
        for m in (False,True) if i%2==0 else (True,False):
            s=perf_counter();work(m);t[m]=perf_counter()-s
        pairs.append([t[False],t[True]])
    peaks=[]
    for m in (False,True):
        tracemalloc.start();work(m);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[b/a for a,b in pairs];med=median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs=pairs,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.95 and wins>=4)

if __name__=='__main__':
    import sys
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,allow_nan=False))
