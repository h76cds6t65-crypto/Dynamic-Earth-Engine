"""Run active schema19 coordinator, read-only diagnostics, persistence and warm comparison."""
import json,tempfile,time,statistics,platform
from pathlib import Path
from src import m0_v19 as runtime, micro_world_map as m, core_recovery_audit as audit, world_projection
from src.m0 import digest,canonical


def run(root):
    root=Path(root); db=root/'world.db'; w=runtime.World(db,profile='natural'); identity=w.identity
    base=w.verify(); bh=digest(base); observations=[]; snapshots=[]; views=[]; receipts=[]
    def observe(label):
        s=w.verify(); before=audit.fingerprints(w); h=digest(s)
        v=m.project(s,identity,h,baseline=base,baseline_hash=bh); svg=m.render(v)
        assert m.render(m.project(s,identity,h,baseline=base,baseline_hash=bh))==svg
        n=s['natural']; ref=world_projection.reference(s); assert len(v['cells'])==len(ref['cells'])
        for a,b in zip(v['cells'],ref['cells']):
            k=a['id']; assert (a['id'],a['elevation_mm'],a['ocean'],a['use'],int(a['water_ng']))==(b['id'],b['elevation_mm'],b['ocean'],b['use'],b['water_ng'])
            assert int(a['bed_solid_ng'])==n['bed_solid_ng'][k] and int(a['suspended_ng'])==n['suspended_ng'][k]
            assert a['depth_mm']==[str(n['water_ng'][k]),str(n['config']['area_mm2']*10**6)]
            assert a['concentration_kg_m3']==([str(n['suspended_ng'][k]*1000),str(n['water_ng'][k])] if n['water_ng'][k] else None)
            assert a['elevation_delta_mm']==n['elevation_mm'][k]-base['natural']['elevation_mm'][k]
        assert before==audit.fingerprints(w) and digest(s)==h
        assert v['ledger']['water_residual_ng']==v['ledger']['solid_residual_ng']=='0'
        observations.append(dict(label=label,tick=s['tick'],version=s['version'],hash=h,map_hash=digest(v),svg_hash=digest(svg),water_residual_ng=0,solid_residual_ng=0,ocean_cells=len(n['sea']),wet_land_cells=sum(k not in n['sea'] and q>0 for k,q in n['water_ng'].items()),changed_elevation_cells=sum(a['elevation_delta_mm']!=0 for a in v['cells']),sediment_out_ng=str(n['sediment_out_ng'])))
        snapshots.append(s);views.append(v)
        return v,svg
    try:
        initial,initial_svg=observe('genesis')
        for i,(op,args) in enumerate([('sea_level',{'level_mm':2500}),('step',{'to':250000000}),('sea_level',{'level_mm':0}),('step',{'to':500000000})]):
            s=w.snapshot();p=runtime.command(f'map-{i}',s['version'],op,profile='natural',**args);r=w.execute('coordinator',p,s['generation']);assert w.execute('coordinator',p,s['generation'])==r;receipts.append(r); final,final_svg=observe(f'{i+1}-{op}')
        cp=w.checkpoint(); fp=audit.fingerprints(w)
    finally:w.close()
    w=runtime.World(db,profile='natural')
    try:
        s=w.verify();assert audit.fingerprints(w)==fp;assert m.project(s,identity,digest(s),baseline=base,baseline_hash=bh)==final;assert m.render(final)==final_svg;assert audit.fingerprints(w)==fp
    finally:w.close()
    def task(reuse):
        if reuse:return m.render(m.project(s,identity,digest(s),baseline=base,baseline_hash=bh))
        vs=[m.project(s,identity,digest(s),baseline=base,baseline_hash=bh) for _ in m.LAYERS];return m.render(vs[0],repeated=vs)
    timings={'reuse':[],'repeated':[]}
    for i in range(5):
        for mode in (('reuse','repeated') if i%2==0 else ('repeated','reuse')):
            start=time.perf_counter_ns();result=task(mode=='reuse');elapsed=time.perf_counter_ns()-start;assert result==final_svg;timings[mode].append(elapsed/1e6)
    evidence=dict(observations=observations,checkpoint=cp,fingerprints=fp,reopen_exact=True,read_only=True,benchmark_ms=timings,median_ms={k:statistics.median(v) for k,v in timings.items()},environment=dict(python=platform.python_version(),platform=platform.platform()))
    return evidence,initial,initial_svg,final,final_svg,dict(snapshots=snapshots,receipts=receipts)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        evidence,a,asvg,b,bsvg,raw=run(root)
    out=Path('evidence'); (out/'M0R29-initial.svg').write_text(asvg);(out/'M0R29-final.svg').write_text(bsvg)
    base=raw['snapshots'][0]; flood=raw['snapshots'][1]; v=m.project(flood,runtime.identity('natural'),digest(flood),baseline=base,baseline_hash=digest(base)); (out/'M0R29-flood.svg').write_text(m.render(v))
    for name,obj in [('M0R29-initial-map.json',a),('M0R29-final-map.json',b),('M0R29-source.json',raw),('M0R29-experiment.json',evidence)]: (out/name).write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    print(json.dumps(evidence,sort_keys=True,indent=2))
