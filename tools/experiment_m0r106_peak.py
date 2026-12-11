import hashlib,json,statistics,sys,time,platform
from pathlib import Path
from fractions import Fraction
from src.peak_retention import PIN,leaf,fold,merge,Index,record,encode,restore,need
from tools.experiment_m0r105_observation import run as run105
PINS={'M0R30-source':'62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0','M0R103-transect':'6b4b4c9d2e303b0820b180cb708ae88631f9556eebcd8063fb7b66494adc4617','M0R105-observation':PIN}
def load():
    results={}
    for name,sha in PINS.items():
        raw=Path('evidence',name+'.json').read_bytes();need(hashlib.sha256(raw).hexdigest()==sha,'artifact digest '+name);results[name]=json.loads(raw)
    return results['M0R105-observation']
def oracle(ts):
    start,end=ts[0]['start_ns'],ts[-1]['end_ns']; rows=[(t['before_version'],t['after_version'],r) for t in ts for r in t['native']]; masses=[sum(r[k][i] for _,_,r in rows) for k in ('water_ng','sediment_ng') for i in (0,1)]
    def ratio(n,d):
        f=Fraction(n,d);return [f.numerator,f.denominator]
    def maxrate(k):
        if not rows:return None
        ranked=[(Fraction(r[k][0]-r[k][1],1000*(r['end_ns']-r['start_ns'])),[a,b,r['start_ns'],r['end_ns']]) for a,b,r in rows]; m=max(x[0] for x in ranked)
        return dict(rate_kg_s=ratio(m.numerator,m.denominator),supports=[s for v,s in ranked if v==m])
    ev=[]
    for t in ts:
        if t['command']=='sea_level':
            q=t['external_reconciliation'];ev.append([t['before_version'],t['after_version'],t['start_ns'],q['level_mm'],q['water_in_ng'],q['water_out_ng'],q['sediment_out_ng']])
    return dict(source=PIN,first=ts[0]['before_version'],last=ts[-1]['after_version'],start=start,end=end,masses=masses,count=len(rows),water=maxrate('water_ng'),sediment=maxrate('sediment_ng'),events=ev,mean_water=ratio(masses[0]-masses[1],1000*(end-start)) if end>start else None,mean_sediment=ratio(masses[2]-masses[3],1000*(end-start)) if end>start else None)
def run():
    data=load();need(json.loads(json.dumps(run105()))==data,'M105 replay mismatch');ts=data['transitions'];ls=[leaf(t) for t in ts];ix=Index(ls);n=len(ls);rows=[];partitions=0;restarts=0
    for a in range(n):
        for b in range(a+1,n+1):
            x=fold(ls[a:b]);need(record(x)==oracle(ts[a:b]) and x==ix.query(a,b),'range mismatch');rows.append(record(x))
            for k in range(a+1,b):
                need(merge(fold(ls[a:k]),fold(ls[k:b]))==x,'partition mismatch');partitions+=1
    for k in range(1,n):
        x=fold(ls[:k]);raw=encode(x);y=restore(raw,hashlib.sha256(raw).hexdigest(),PIN,k,x.end);need(y==x and merge(y,fold(ls[k:]))==ix.query(0,n),'restart mismatch');restarts+=1
    # Event at a shared tick is assigned to the following bin, initial event included.
    def aligned(step):
        edges=list(range(0,3000000001,step)); versions=[0]+[next(t['before_version'] for t in ts if t['start_ns']==e) for e in edges[1:-1]]+[n];out=[ix.query(a,b) for a,b in zip(versions,versions[1:])];need(fold(out)==ix.query(0,n),'aligned composition');need([(x.start,x.end) for x in out]==list(zip(edges,edges[1:])),'alignment');return [record(x) for x in out]
    groups={str(s):aligned(s) for s in [250000000,1000000000,3000000000]};full=record(ix.query(0,n));need(full['masses']==data['total']['water_ng']+data['total']['sediment_ng'],'M105 total');need(full['water']['rate_kg_s']==data['flow_peak']['water_kg_s'] and [x[2:] for x in full['water']['supports']]==data['flow_peak']['windows_ns'],'M105 peak')
    return dict(scope='whole committed command spans, archived synthetic internal transect; interval mean native peak, not instantaneous, no exposure or damage inference',pins=PINS,parent_replay_equal=True,ranges=len(rows),partitions=partitions,restarts=restarts,full=full,aligned=groups,all_ranges=rows)
def benchmark():
    ls=[leaf(t) for t in load()['transitions']];n=len(ls);pairs=[];build=[];ranges=[(a,b) for a in range(n) for b in range(a+1,n+1)]
    for i in range(5):
        t=time.perf_counter_ns();ix=Index(ls);build.append(time.perf_counter_ns()-t)
        need(all(fold(ls[a:b])==ix.query(a,b) for a,b in ranges),'unequal query');r={}
        for mode in (['fold','tree'] if i%2==0 else ['tree','fold']):
            t=time.perf_counter_ns()
            for _ in range(100):
                for a,b in ranges:
                    x=fold(ls[a:b]) if mode=='fold' else ix.query(a,b)
            r[mode]=time.perf_counter_ns()-t
        pairs.append(r)
    ratios=[p['tree']/p['fold'] for p in pairs];med=statistics.median(ratios);faster=sum(x<1 for x in ratios)
    return dict(scope='prepared leaves, query summaries only, 100x105 queries per arm; excludes serialization, validation, input loading and physics; tree build separately',python=sys.version,platform=platform.platform(),nodes=len(ix.nodes),build_ns=build,pairs_ns=pairs,median_ratio=med,faster=faster,adopt=med<=.9 and faster>=4)
if __name__=='__main__':print(json.dumps(benchmark() if '--benchmark' in sys.argv else run(),sort_keys=True,indent=2))
