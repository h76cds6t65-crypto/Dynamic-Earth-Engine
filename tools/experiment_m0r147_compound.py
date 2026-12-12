import hashlib,json,random,statistics,sys,time
from pathlib import Path
from src.compound_timeline_candidate import summarize

B=('fixture','local','datum','cell','v1')
C={'water':('mm',3),'heat':('synthetic-unit',5)}
PINS={'M0R104-wet':'db4060ad2ed8a6ba275f9bd10a2e7e1fe88f1220312529f41df924fda03254ce','M0R105-observation':'3fbec4784e2c388c60befd90d495b3abfe28f0d4e7fbd69288bb9b99dac4282a','M0R106-peak':'75239329badfe142c721eaa2f6aec0d841656e71f705b9d68313d477f3aa4e9e','M0R114-evolution':'b3eed314319144fcf9c3f4786008cdf048ab00a7790d597ff72a7cee96e86fbf','M0R120-exposure':'ea00e9723da858976cae997e685c7688e65abf14c839b23bc6291bb7cb70f2e9','M0R127-lifecycle':'b1503adbac44684d8c506eb65ffb2e73e9e0d65f3703074a953c5fd487bc810d'}

def fixture(rng,n=30):
    rows=[]
    for k,(u,_) in C.items():
        a=0
        while a<n:
            z=min(n,a+rng.randrange(1,5));lo=rng.randrange(8);hi=lo+rng.randrange(4)
            if rng.randrange(4):rows.append((k,B,u,a,z,lo,hi))
            a=z
    rng.shuffle(rows);return B,0,n,C,rows

def check(a):
    b,s,e,c,rows=a;out=summarize(*a);assert out==summarize(*a,indexed=False)
    counts=[0,0]
    for t in range(s,e):
        labels={}
        for k,(u,cut) in c.items():
            r=[r for r in rows if r[0]==k and r[3]<=t<r[4]]
            labels[k]='missing' if not r else 'above' if r[0][5]>=cut else 'below' if r[0][6]<cut else 'ambiguous'
        assert next(x[2] for x in out['intervals'] if x[0]<=t<x[1])==labels
        counts[0]+=all(v=='above' for v in labels.values());counts[1]+=all(v!='below' for v in labels.values())
    assert tuple(counts)==out['joint_ns']
    for k in c:
        r=sorted((x[3],x[4],x[5],x[6]) for x in rows if x[0]==k)
        if not r:assert out['observed_bound_peaks'][k] is None;continue
        hi=max(x[3] for x in r);lo=max(x[2] for x in r)
        assert out['observed_bound_peaks'][k]==dict(lower=lo,upper=hi,upper_supports=[x[:2] for x in r if x[3]==hi])
    return out

def history():
    d={}
    for k,pin in PINS.items():
        raw=Path('evidence',k+'.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==pin;d[k]=json.loads(raw)
    w=d['M0R104-wet'];o=d['M0R105-observation'];p=d['M0R106-peak']['full'];h=d['M0R114-evolution'];x=d['M0R120-exposure']['history'];l=d['M0R127-lifecycle']['historical']
    assert len(w['records'])==len(o['snapshots'])==15 and len(p['events'])==2 and h['natural_peak']==p
    assert len(x['points'])==15 and len(l)==11 and x['same_tick']==2
    assert [(r['version'],r['tick_ns'],r['source_hash']) for r in w['records']]==[(r['version'],r['tick_ns'],r['state_sha256']) for r in o['snapshots']]==[(r['version'],r['tick_ns'],r['state_sha256']) for r in x['points']]
    assert all(r['ns']['missing']==3000000000 for r in x['interval_report']['cells'].values())
    return dict(pins=PINS,points=o['snapshots'],native_peaks=p,exposure=x,facility_frames=l,joint_ns=None,scope='Separate pinned supports; point snapshots and interval means do not certify compound exposure; civil world not joined')

def science():
    rng=random.Random(147);cases=[]
    for _ in range(200):
        a=fixture(rng);cases.append(dict(inputs=a,result=check(a)))
    a=(B,0,10,C,[('water',B,'mm',0,5,8,8),('water',B,'mm',5,10,0,0),('heat',B,'synthetic-unit',0,5,0,0),('heat',B,'synthetic-unit',5,10,9,9)])
    r=check(a);assert r['joint_ns']==(0,0);cases.append(dict(inputs=a,result=r))
    a=(B,0,10,C,[('water',B,'mm',0,6,3,3),('heat',B,'synthetic-unit',2,4,5,5),('heat',B,'synthetic-unit',4,6,4,6),('water',B,'mm',6,10,0,0)])
    r=check(a);assert r['joint_ns']==(2,6);cases.append(dict(inputs=a,result=r))
    return dict(cases=len(cases),segments=sum(len(r['result']['intervals']) for r in cases),rows=cases,history=history())

def cost():
    a=fixture(random.Random(148),600);ref=summarize(*a,indexed=False);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(10):assert summarize(*a,indexed=mode)==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),calls=10,adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
