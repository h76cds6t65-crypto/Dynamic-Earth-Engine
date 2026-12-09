"""Same-water ablation with nested mass diagnostics."""
import json,time,statistics
from src import coastal_refinement as c,spatial as s,natural as n,sediment_replay as r
from src.m0 import digest
MODES={'full':(True,True,False),'erosion_only':(True,False,False),'passive_seed':(False,False,True),'settling_seed':(False,True,True)}
def water(f,limit=None):
    size=5*f;side=1000//f;g=c.cached_geometry(size,size,side);dt=g[-1]//4
    e={f'r{i}c{j}':n.ELEVATIONS[i//f][j//f] for i in range(size) for j in range(size)}
    sea=s.ocean_mask(e,0,g);w=s.initial_water(dict(factor=f,elevation=e,rows=size,cols=size),g,sea)
    x=dict(water_ng=w,suspended_ng=dict.fromkeys(e,0),sea=sea,sea_in_ng=0,sea_out_ng=0,sediment_out_ng=0,elevation_mm=e)
    s.reconcile(x,5000,g);s.reconcile(x,0,g);w=x['water_ng'];sea=x['sea'];initial=w.copy();rain=10*dt*side**2//10**6;rt=it=ot=0;raw=[]
    for _ in range(n.NS//dt if limit is None else limit):
        before={k:v+(rain if k not in sea else 0) for k,v in w.items()};rt+=rain*(len(e)-len(sea))
        w,ins,outs,moves,_=c.relax(e,before,sea,dt,size,size,side);it+=ins;ot+=outs
        assert sum(w.values())==sum(initial.values())+rt+it-ot
        raw.append((before,w,moves,sea,g[2],side,dt))
    return initial,dict.fromkeys(e,500*g[-2]*8//5),raw,dict(rain_ng=rt,sea_in_ng=it,sea_out_ng=ot,water_residual_ng=sum(w.values())-sum(initial.values())-rt-it+ot)
def add(target,source):
    for k,v in source.items():target[k]=target.get(k,0)+v
def run(f,initial,bed,raw,mode,*,legacy=False,cached=True):
    erosion,settling,seed=MODES[mode];sea=set(raw[0][3]);stock={k:v//100 if seed and k not in sea else 0 for k,v in initial.items()};start=sum(bed.values())+sum(stock.values());seed_mass=sum(stock.values());keys=tuple(sorted(bed));fields={k:{} for k in ('erosion','deposition','water_faces','sediment_faces')};export=0;hashes=[]
    for before,after,moves,sea,faces,side,dt in raw:
        parents=dict((r.cached_index if cached else r.parent_index)(keys,f))
        if legacy:
            assert mode=='full';nb,ns,rec=c.transport(bed,stock,before,after,moves,sea,side_mm=side,dt_ns=dt,faces=faces)
        else:nb,ns,rec=r.transport(bed,stock,before,after,moves,sea,side_mm=side,dt_ns=dt,faces=faces,erosion=erosion,settling=settling)
        export+=rec['sediment_out_ng'];bed,stock=nb,ns;assert sum(bed.values())+sum(stock.values())+export==start
        for k,field in [('erosion','eroded_ng'),('deposition','deposited_ng')]:add(fields[k],r.aggregate(rec[field],parents))
        for name,ms in [('water',moves),('sediment',rec['sediment_transfers'])]:add(fields[name+'_faces'],r.faces(ms,parents))
        hashes.append(digest((bed,stock,rec)))
    fields['suspension']=r.aggregate(stock,parents)
    return dict(factor=f,mode=mode,steps=len(raw),seed_ng=seed_mass,export_ng=export,gross_erosion_ng=sum(fields['erosion'].values()),gross_deposition_ng=sum(fields['deposition'].values()),suspension_ng=sum(stock.values()),residual_ng=sum(bed.values())+sum(stock.values())+export-start,fields=fields,receipt_hash=digest(hashes))
def main():
    runs=[];waters=[];pairs=[]
    for f in (2,4,8):
        initial,bed,raw,ledger=water(f);waters.append(dict(factor=f,**ledger,receipt_hash=digest(raw)))
        for mode in MODES:runs.append(run(f,initial,bed,raw,mode))
        assert runs[-4]==run(f,initial,bed,raw,'full',legacy=True)
    comparisons=[]
    for mode in MODES:
        v=[a for a in runs if a['mode']==mode]
        for a,b in zip(v,v[1:]):comparisons.append(dict(mode=mode,coarse=a['factor'],fine=b['factor'],export_relative=abs(a['export_ng']-b['export_ng'])/b['export_ng'] if b['export_ng'] else None,field_l1={k:r.relative_l1(a['fields'][k],b['fields'][k]) for k in a['fields']}))
    initial,bed,raw,_=water(2,8)
    for i in range(5):
        pair={};results={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter();results[cached]=[run(2,initial,bed,raw,m,cached=cached) for m in MODES];pair[str(cached)]=time.perf_counter()-t
        assert results[True]==results[False];pair['digest']=digest(results[True]);pairs.append(pair)
    print(json.dumps(dict(runs=runs,water=waters,comparisons=comparisons,legacy_exact=True,benchmark=dict(pairs=pairs,medians={k:statistics.median(p[k] for p in pairs) for k in ('False','True')})),indent=2))
if __name__=='__main__':main()
