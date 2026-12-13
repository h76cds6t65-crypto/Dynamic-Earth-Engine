import json, random, time, statistics, tracemalloc, sys
from dataclasses import replace
from fractions import Fraction as F
from src.mixed_remap_candidate import State, Stock
from src.e017_batch_remap import remap

SIDE=501
AREA=F(SIDE**2,10**6)

def genesis(rows,cols):
    return tuple(State(f'r{r}c{c}',AREA,19,'E017',Stock(w,F(1,3) if w else F(0)),
        Stock(0 if not w else i%7),Stock(i+1,F(1,7)),F(w,100),F(-w,200))
        for i,(r,c) in enumerate((r,c) for r in range(rows) for c in range(cols))
        for w in (0 if i%5==0 else 1 if i%5==1 else 10**12+i,))

def total(states):
    a=[sum(getattr(s,k) for s in states) for k in ('area','px','py')]
    for k in ('water','suspended','solid'):
        for j in ('ng','debt','exact'):
            a.append(sum(getattr(getattr(s,k),j) for s in states))
    return tuple(a)

def science():
    rng=random.Random(266017);initial=genesis(3,4);domain=[(r,c) for r in range(3) for c in range(4)]
    trans=checks=changes=0;peak=0;rejects=0
    for _ in range(40):
        active=initial
        for mask in [{p for p in domain if rng.randrange(2)} for _ in range(5)]+[set()]:
            new,receipts=remap(3,4,SIDE,active,mask,indexed=True)
            assert (new,receipts)==remap(3,4,SIDE,reversed(active),mask)
            assert total(new)==total(initial);checks+=12
            for p,(r,c) in zip(initial,domain):
                group=tuple(s for s in new if s.key.split('/')[0]==p.key)
                assert len(group)==(4 if (r,c) in mask else 1)
                assert tuple(s.key for s in group)==(tuple(p.key+f'/t{i}' for i in range(4)) if (r,c) in mask else (p.key,))
                assert total(group)==total((p,));checks+=12
                assert all(s.water.exact>=0 and s.suspended.exact>=0 and s.solid.exact>=0 for s in group)
            assert all(r['total_delta_J']==0 for _,r in receipts)
            trans+=1;changes+=len(receipts);peak=max(peak,len(new));active=new
        assert active==initial
    fine,_=remap(3,4,SIDE,initial,{(2,3)},indexed=True)
    bad=list(fine);bad[-1]=replace(bad[-1],px=bad[-1].px+1)
    for active,mask in ((initial[:-1],set()),(initial+(initial[0],),set()),
        (initial[:-1]+(replace(initial[-1],tick=20),),set()),(initial,{(3,0)}),
        (tuple(bad),{(0,0)})):
        before=tuple(active)
        try: remap(3,4,SIDE,active,mask,indexed=True)
        except ValueError: rejects+=1
        else: raise AssertionError('invalid accepted')
        assert tuple(active)==before
    return dict(transitions=trans,owner_transitions=changes,exact_scalar_checks=checks,peak_active_cells=peak,rejections=rejects,histories=40)

def benchmark():
    s=genesis(8,8);mask={(r,c) for r in range(8) for c in range(8) if (r+c)%2==0}
    def run(idx):return remap(8,8,SIDE,s,mask,indexed=idx)
    pairs=[]
    for i in range(5):
        t={};o={}
        for idx in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();o[idx]=run(idx);t[idx]=time.perf_counter_ns()-start
        assert o[False]==o[True];pairs.append([t[False],t[True]])
    peaks=[]
    for idx in (False,True):
        tracemalloc.start();run(idx);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks)

if __name__=='__main__':print(json.dumps(benchmark() if '--bench' in sys.argv else science(),sort_keys=True))
