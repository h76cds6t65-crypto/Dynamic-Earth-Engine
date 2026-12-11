import hashlib,json,random,statistics,sys,time
from pathlib import Path
from src.exposure_time_candidate import summarize
PINS={'M0R104-wet':'db4060ad2ed8a6ba275f9bd10a2e7e1fe88f1220312529f41df924fda03254ce','M0R105-observation':'3fbec4784e2c388c60befd90d495b3abfe28f0d4e7fbd69288bb9b99dac4282a','M0R106-peak':'75239329badfe142c721eaa2f6aec0d841656e71f705b9d68313d477f3aa4e9e','M0R114-evolution':'b3eed314319144fcf9c3f4786008cdf048ab00a7790d597ff72a7cee96e86fbf'}
def fixture(rng,n=4,length=30):
    ids=tuple(str(i) for i in range(n));rows=[];cut=1000
    for k in ids:
        a=0
        while a<length:
            b=min(length,a+rng.randrange(1,5));lo,hi=sorted(rng.choices([0,1,cut-1,cut,2*cut],k=2))
            if rng.randrange(4):rows.append((k,a,b,lo,hi,'fixture'))
            a=b
    rng.shuffle(rows);return ids,1,1,rng.choice([0,1,10,100]),'fixture',0,length,rows

def oracle(args):
    ids,area,density,threshold,binding,start,end,rows=args;cut=max(1,area*density*1000*threshold);out={}
    for k in ids:
        a=['missing']*(end-start)
        for key,s,e,l,h,_ in rows:
            if key==k:
                for i in range(s-start,e-start):
                    assert a[i]=='missing';a[i]='wet' if l>=cut else 'dry' if h<cut else 'ambiguous'
        def run(allowed):
            lengths=[0]
            for x in a:lengths.append(lengths[-1]+1 if x in allowed else 0)
            return max(lengths),lengths[-1]
        p,q=run({'wet'});r,s=run({'wet','missing','ambiguous'})
        out[k]=dict(ns={x:a.count(x) for x in ('wet','dry','ambiguous','missing')},cumulative=[a.count('wet'),len(a)-a.count('dry')],longest=[p,r],ending=[q,s])
    return dict(binding=binding,start_ns=start,end_ns=end,threshold_mm=threshold,cut_ng=cut,cells=out)

def history():
    d={}
    for k,h in PINS.items():
        raw=Path('evidence',k+'.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==h;d[k]=json.loads(raw)
    a=d['M0R104-wet'];b=d['M0R105-observation'];fs=d['M0R114-evolution']['streams']['natural']['frames'];p=[]
    assert len(a['records'])==len(b['snapshots'])==len(fs)==15
    ids=tuple(sorted(fs[0]['cells']));area=fs[0]['map']['grid']['area_mm2'];density=b['water_density_kg_m3'];binding=PINS['M0R114-evolution']
    for r,s,f in zip(a['records'],b['snapshots'],fs):
        m=f['map'];assert m['identity']==fs[0]['map']['identity'] and m['grid']==fs[0]['map']['grid'] and tuple(sorted(f['cells']))==ids
        assert r['version']==s['version']==m['version'] and r['tick_ns']==s['tick_ns']==int(m['tick_ns']) and r['source_hash']==s['state_sha256']==m['source_hash']
        sea=sorted(k for k,q in f['cells'].items() if q['natural']['ocean']); wet={}
        for i,t in enumerate(a['thresholds_mm']):
            cut=max(1,area*density*1000*t);cells=sorted(k for k,q in f['cells'].items() if int(q['natural']['water_ng'])>=cut)
            assert cells==sorted(r['thresholds'][i]['all_wet']['cells'])==sorted(s['thresholds'][i]['cells']['all_wet'])
            assert sea==sorted(r['thresholds'][i]['current_sea']['cells'])==sorted(s['thresholds'][i]['cells']['current_sea']);wet[str(t)]=cells
        p.append(dict(version=r['version'],tick_ns=r['tick_ns'],state_sha256=r['source_hash'],wet=wet,sea=sea))
    # No whole-window depth bounds in parent native flow receipts. Do NOT convert samples to intervals.
    report=summarize(ids,area,density,1,binding,p[0]['tick_ns'],p[-1]['tick_ns'],[])
    return dict(points=p,interval_report=report,same_tick=sum(x['tick_ns']==y['tick_ns'] for x,y in zip(p,p[1:])),scope='point evidence only; positive-duration exposure not observed')

def science():
    rng=random.Random(120);results=[]
    for _ in range(200):
        args=fixture(rng);r=summarize(*args);assert r==oracle(args)==summarize(*args,indexed=False);results.append(r)
    args=(('farm',),1,1,1,'fixture',0,12,[('farm',0,3,1000,1200,'fixture'),('farm',5,7,0,1000,'fixture'),('farm',7,8,0,999,'fixture'),('farm',8,12,1000,1000,'fixture')]);example=summarize(*args);assert example==oracle(args)
    return dict(seeded=results,example=example,history=history())

def cost():
    args=fixture(random.Random(120),100,60);pairs=[]
    for i in range(5):
        row={};out={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();out[mode]=[summarize(*args,indexed=mode) for _ in range(20)];row[str(mode)]=time.perf_counter_ns()-t
        assert out[True]==out[False];pairs.append(row)
    ratios=[r['True']/r['False'] for r in pairs];return dict(rows=len(args[-1]),pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
