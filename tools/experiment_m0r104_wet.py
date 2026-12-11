import hashlib,json,sys,time,statistics
from fractions import Fraction
from pathlib import Path
from src import micro_world_map, interval_flux_map
from src.m0 import digest
from src.wet_footprint import Footprint, THRESHOLDS, summarize
SOURCE='62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0'
def run(path):
    raw=path.read_bytes(); assert hashlib.sha256(raw).hexdigest()==SOURCE
    s=json.loads(raw); b=s['base']; n=b['natural']; f=n['config']; identity=s['views'][0]['identity']
    ids=sorted(n['water_ng']); fp=Footprint(ids,f['area_mm2'],f['water_density_kg_m3'],n['water_ng'],n['sea'])
    land=set(ids)-set(n['sea']); assert set(fp.cells(fp.land))==land
    for cut,mask in zip(THRESHOLDS,fp.base):
        initial={k for k in land if (Fraction(n['water_ng'][k],fp.den)>0 if cut==0 else Fraction(n['water_ng'][k],fp.den)>=cut)}
        assert set(fp.cells(mask))==initial
    states=[b]; events=[]; vi=0; before=b
    for e in s['raw']:
        a=e['snapshot']; r=e['receipt']; assert digest(a)==r['state_hash'] and a['version']==r['version'] and a['tick']==r['tick']
        if e['command']['op']=='sea_level':
            assert a['tick']==before['tick']; events.append(dict(before_version=before['version'],after_version=a['version'],tick_ns=a['tick'],level_mm=a['natural']['sea_level_mm']))
        else:
            assert interval_flux_map.project(before,a,r,identity,before_hash=digest(before),after_hash=digest(a),receipt_hash=digest(r))==s['views'][vi];vi+=1
        states.append(a);before=a
    assert vi==12
    observations=[]; prepared=[]; records=[]
    for state in states:
        v=micro_world_map.project(state,identity,digest(state)); assert all(int(v['ledger'][k])==0 for k in ('water_residual_ng','solid_residual_ng'))
        n=state['natural']; assert n['config_hash']==b['natural']['config_hash']
        w,sea=n['water_ng'],n['sea']; assert {row['id'] for row in v['cells'] if row['ocean']}==set(sea); prepared.append((w,sea)); out=fp.observe(w,sea); assert out==fp.reference(w,sea)
        for g in out:
            assert not g['baseline_wet_still']&g['newly_wet'] and g['baseline_wet_still']|g['newly_wet']==g['baseline_land_wet']
            assert not g['wet_sea']&g['current_nonsea_wet'] and g['wet_sea']|g['current_nonsea_wet']==g['all_wet']
            assert all(0<=fp.area_mm2(m)<=fp.area_mm2(fp.all) for m in g.values())
        observations.append((state['version'],state['tick'],out)); records.append(dict(version=state['version'],tick_ns=state['tick'],source_hash=digest(state),thresholds=[{k:dict(area_mm2=fp.area_mm2(m),cells=fp.cells(m)) for k,m in g.items()} for g in out]))
    summary=summarize(observations,fp.area)
    for i,g in enumerate(summary):
        for key,x in g.items():
            x['union_cells']=fp.cells(x.pop('union_mask'))
            sets=[set(r['thresholds'][i][key]['cells']) for r in records]
            sizes=[len(z)*fp.area for z in sets]; peak=max(sizes)
            assert x['peak_area_mm2']==peak and x['union_area_mm2']==len(set.union(*sets))*fp.area
            assert set(x['union_cells'])==set.union(*sets)
            assert x['peak_versions_ticks']==[[r['version'],r['tick_ns']] for r,v in zip(records,sizes) if v==peak]
    result=dict(source_sha256=SOURCE,scope='synthetic committed snapshot cell footprints; not subcell or continuous maximum',thresholds_mm=list(THRESHOLDS),zero='strict positive; others inclusive',grid_area_mm2=fp.area_mm2(fp.all),baseline_land_area_mm2=fp.area_mm2(fp.land),baseline_sea_area_mm2=fp.area_mm2(fp.all^fp.land),records=records,summary=summary,sea_level_events=events,reference_checks=len(states)*len(THRESHOLDS),water_solid_residual_ng=0)
    return result,fp,prepared

def benchmark(fp,prepared):
    pairs=[]
    for i in range(5):
        sample={}
        for name,method in ([('reference',fp.reference),('candidate',fp.observe)] if i%2==0 else [('candidate',fp.observe),('reference',fp.reference)]):
            start=time.perf_counter_ns()
            for _ in range(20):
                for w,s in prepared: method(w,s)
            sample[name]=time.perf_counter_ns()-start
        pairs.append(sample)
    ratios=[p['candidate']/p['reference'] for p in pairs]
    return dict(scope='prepared rows only, 20 repeats x15 states per arm, excludes source validation and output; not end-to-end',python=sys.version,pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(x<1 for x in ratios),adopt=statistics.median(ratios)<=.9 and sum(x<1 for x in ratios)>=4)
if __name__=='__main__':
    result,fp,prepared=run(Path('evidence/M0R30-source.json'))
    if '--benchmark' in sys.argv: result=benchmark(fp,prepared)
    print(json.dumps(result,sort_keys=True,indent=2))
