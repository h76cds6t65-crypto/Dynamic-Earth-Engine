import gc, math, random, statistics, sys, time, tracemalloc
from dataclasses import replace
from src.m0 import canonical,digest
from src.versioned_spherical_support_candidate import declare,expected,report,Declaration
from src.rotated_support_candidate import source_pin
from tools.experiment_m0r206_membership import point,oracle,queries,case,Z,Y,cases


def fixture():
    return list(cases())+[case((-90000,-88000,179000,3000),Y,math.pi/4,900),case((88000,90000,-180000,360000),Z,.3,901)]


def controls():
    a=case((0,2000,0,2000),Z,0.,1); b=case((0,2000,0,2000),Z,0.,2)
    d,e=declare(a[0],a),declare(b[0],b); p=((1.,0.,0.),); r=(d,expected(d),p); s=(e,expected(e),p)
    stock=dict(a[2]);stock[next(iter(stock))]=99
    changed=declare(a[0],a[:2]+(stock,source_pin(a[0],a[1],stock))+a[4:]);rotated=declare(a[0],a[:6]+(.2,)+a[7:])
    u=declare(a[0]); wrong_b=dict(b[0],tick_ns=a[0]['tick_ns']); wrong=declare(wrong_b)
    bad=[((d,expected(e),p),),((e,expected(d),p),),(s,r),(r,(changed,expected(changed),p)),(r,(rotated,expected(rotated),p)),(r,(u,expected(u),p)),(r,(wrong,expected(wrong),p)),((replace(d,payload=d.payload+' '),expected(d),p),),((replace(d,pin='x'),expected(d),p),),((d,expected(d),((0.,0.,0.),)),),((u,expected(u),((0.,0.,0.),)),),((d,expected(d),list(p)),),((d,expected(d),p*16385),),(r,)*65,((d,(a[0]['world'],True,a[0]['tick_ns'],d.pin),p),),((d,expected(d),((float('nan'),0.,1.),)),)]
    # Same-version declared vs unknown and altered rotation cannot reuse old preparation.
    for batch in bad:
        for mode in (False,True):
            try: report(batch,batched=mode)
            except ValueError: pass
            else: raise AssertionError('accepted invalid request')
    return len(bad)*2


def science():
    counts=dict(cases=0,queries=0,unknown_support=0,outside=0,hit_points=0,unknown_stock=0,known_zero=0,known_positive=0,multi=0,polar=0,edge=0)
    outputs=[]
    for a in fixture():
        coords=queries(a);d=declare(a[0],a);p=tuple(point(lat,lon,a[5],a[6]*2) for lat,lon in coords)
        mid=len(p)//2;entries=((d,expected(d),p[:mid]),(Declaration(d.payload,d.pin),expected(d),p[mid:]))
        before=digest([d.payload,d.pin]);result=report(entries);assert result==report(entries,batched=True)
        assert before==digest([d.payload,d.pin]);frames=result['frames']; got=frames[0]['points']+frames[1]['points']
        for (lat,lon),(status,h) in zip(coords,got,strict=True):
            ref=oracle(a[1],lat,lon);assert status==('declared_hits' if ref else 'outside_declared_support')
            want=tuple((i,c,k,'unknown_stock' if c not in a[2] else 'known_zero' if a[2][c]==0 else 'known_positive') for i,c,k in ref);assert h==want
            counts['queries']+=1;counts['outside']+=not h;counts['hit_points']+=bool(h);counts['multi']+=len(h)>1
            for _,_,k,s in h:counts[s]+=1
            counts['polar']+=any(x[2]=='polar_band' for x in h);counts['edge']+=any(x[2]=='edge_band' for x in h)
        counts['cases']+=1; outputs.append(result)
    # Fresh world versions with changed geometry, stock, and explicit unknown coverage.
    histories=[];history_queries=0;stock_changes=0
    for i in range(12):
        a=case((-2000,2000,179000,3000),Z,.2,i*4); b=case((-2000,2000,-1000,3000),Z,.2,i*4+1); c=case(b[1],Z,.2,i*4+2); u=case(c[1],Z,.2,i*4+3)
        # The same point in version B/C goes from a known positive/zero to unknown.
        coord=(1000,1000);cell=oracle(b[1],*coord)[0][1];bs=dict(b[2]);bs[cell]=i%2*9;cs=dict(bs);del cs[cell]
        b=b[:2]+(bs,source_pin(b[0],b[1],bs))+b[4:];c=c[:2]+(cs,source_pin(c[0],c[1],cs))+c[4:]
        ds=[declare(a[0],a),declare(b[0],b),declare(c[0],c),declare(u[0])]
        coords=((0,180000),(1000,-179500),coord,(1000,0));p=tuple(point(lat,lon,Z,.4) for lat,lon in coords)
        entries=tuple((d,expected(d),p) for d in ds);res=report(entries);assert res==report(entries,batched=True)
        for args,frame in zip((a,b,c),res['frames'][:3],strict=True):
            for (lat,lon),(status,h) in zip(coords,frame['points'],strict=True):
                ref=oracle(args[1],lat,lon)
                assert status==('declared_hits' if ref else 'outside_declared_support')
                assert h==tuple((i,c,k,'unknown_stock' if c not in args[2] else 'known_zero' if args[2][c]==0 else 'known_positive') for i,c,k in ref)
                history_queries+=1
        assert res['frames'][-1]['points']==(('unknown_support',None),)*len(p)
        assert res['frames'][0]['points']!=res['frames'][1]['points']
        assert res['frames'][1]['points'][2][1][0][3]==('known_positive' if i%2 else 'known_zero')
        assert res['frames'][2]['points'][2][1][0][3]=='unknown_stock'
        stock_changes+=1;counts['unknown_support']+=len(p);histories.append(res)
    counts['history_queries']=history_queries;counts['known_to_unknown']=stock_changes
    return dict(counts=counts,version_histories=histories,rejections=controls(),outputs=outputs)


def cost():
    a=case((-20000,20000,160000,40000),(.6,0.,.8),.47);d=declare(a[0],a);rng=random.Random(214)
    entries=tuple((d,expected(d),tuple(point(rng.randint(-25000,25000),rng.randint(155000,205000),a[5],a[6]*2) for _ in range(80))) for _ in range(12))
    ref=report(entries);pairs=[];peaks={}
    for i in range(5):
        row={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            gc.collect();t=time.perf_counter_ns();got=report(entries,batched=mode);row[str(mode)]=time.perf_counter_ns()-t;assert got==ref
        pairs.append(row)
    for mode in (False,True):
        gc.collect();tracemalloc.start();got=report(entries,batched=mode);peaks[str(mode)]=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert got==ref
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);w=sum(r<1 for r in ratios)
    return dict(requests=12,points=960,pairs_ns=pairs,median_ratio=m,wins=w,peak_bytes=peaks,adopt=m<=.95 and w>=4 and peaks['True']<=1.05*peaks['False'],output_sha256=digest(ref))

if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
